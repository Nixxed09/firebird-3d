#include "FBRealmSkyActor.h"
#include "Firebird.h"
#include "Engine/World.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/PointLight.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/DateTime.h"
#include <cmath>

namespace
{
    constexpr double FB_SKY_D2R = 3.14159265358979323846 / 180.0;

    // 2026-06-21 00:00:00 UTC
    double BaseSolsticeUtc()
    {
        FDateTime Dt;
        FDateTime::ParseIso8601(TEXT("2026-06-21T00:00:00Z"), Dt);
        return static_cast<double>(Dt.ToUnixTimestamp());
    }

    FAutoConsoleCommandWithWorldAndArgs CmdSetSky(
        TEXT("fb.sky"),
        TEXT("Set live True-Earth dome & local hour: fb.sky <realm|ogygia|muspell|niflheim|cimmerian|elysium> <0..24>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World) return;
            AFBRealmSkyActor* Actor = AFBRealmSkyActor::Get(World);
            if (!Actor) Actor = World->SpawnActor<AFBRealmSkyActor>();
            if (!Actor) return;
            const FName Dome = Args.Num() >= 1 ? FName(*Args[0].ToLower()) : FName(TEXT("realm"));
            const double Hour = Args.Num() >= 2 ? FCString::Atod(*Args[1]) : 13.0;
            Actor->SetDomeAndLocalHour(Dome, Hour);
        }));

    FAutoConsoleCommandWithWorldAndArgs CmdSkyRate(
        TEXT("fb.skyrate"),
        TEXT("Set live True-Earth sky clock speed in simulated seconds per real second (e.g. fb.skyrate 600)"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World) return;
            if (AFBRealmSkyActor* Actor = AFBRealmSkyActor::Get(World))
            {
                Actor->TimeScale = Args.Num() >= 1 ? FCString::Atof(*Args[0]) : 0.f;
                UE_LOG(LogFirebird, Display, TEXT("FB_REALMSKY rate=%.1f s/s"), Actor->TimeScale);
            }
        }));

    FAutoConsoleCommand CmdTestSky(
        TEXT("fb.testsky"),
        TEXT("Run all 440 True-Earth RealmSky golden verification vectors."),
        FConsoleCommandDelegate::CreateLambda([]()
        {
            AFBRealmSkyActor::RunGoldenSelfTest();
        }));
}

AFBRealmSkyActor::AFBRealmSkyActor()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = 0.05f;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AFBRealmSkyActor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBRealmSkyActor, DomeId);
    DOREPLIFETIME(AFBRealmSkyActor, ObsLat);
    DOREPLIFETIME(AFBRealmSkyActor, ObsLon);
    DOREPLIFETIME(AFBRealmSkyActor, UnixTime);
    DOREPLIFETIME(AFBRealmSkyActor, TimeScale);
}

AFBRealmSkyActor* AFBRealmSkyActor::Get(UWorld* World)
{
    if (World) for (TActorIterator<AFBRealmSkyActor> It(World); It; ++It) return *It;
    return nullptr;
}

FString AFBRealmSkyActor::RunGoldenSelfTest()
{
    FFBRealmSky TestSky;
    FString Summary;
    int32 Checks = 0, Fails = 0;
    const bool bPass = TestSky.VerifyGoldenVectors(Summary, Checks, Fails);
    UE_LOG(LogFirebird, Display, TEXT("FB_REALMSKY_TEST %s %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Summary);
    return Summary;
}

void AFBRealmSkyActor::BeginPlay()
{
    Super::BeginPlay();

    if (FParse::Param(FCommandLine::Get(), TEXT("FBTestRealmSky")))
    {
        RunGoldenSelfTest();
    }

    if (!Sky.LoadWorld())
    {
        UE_LOG(LogFirebird, Error, TEXT("AFBRealmSkyActor: failed to load RealmSky data from %s"), *FFBRealmSky::DefaultDataDir());
        return;
    }

    // Command-line overrides for automated testing and captures (-FBDome=ogygia -FBHour=23)
    FString CliDome;
    if (FParse::Value(FCommandLine::Get(), TEXT("FBDome="), CliDome) && !CliDome.IsEmpty())
        DomeId = FName(*CliDome.ToLower());

    double CliHour = -1.0;
    if (FParse::Value(FCommandLine::Get(), TEXT("FBHour="), CliHour) && CliHour >= 0.0)
        UnixTime = BaseSolsticeUtc() + (CliHour * 3600.0) - (ObsLon * 240.0);
    else if (const UWorld* W = GetWorld())
    {
        const FString MapName = W->GetMapName();
        if (MapName.Contains(TEXT("Night")) || MapName.Contains(TEXT("Fire")))
            UnixTime = BaseSolsticeUtc() + (23.0 * 3600.0) - (ObsLon * 240.0);
        else if (MapName.Contains(TEXT("Dawn")))
            UnixTime = BaseSolsticeUtc() + (6.2 * 3600.0) - (ObsLon * 240.0);
        else if (MapName.Contains(TEXT("Dusk")))
            UnixTime = BaseSolsticeUtc() + (19.6 * 3600.0) - (ObsLon * 240.0);
    }

    EnsureSceneLights();
    BuildProjectionComponents();
    ApplySky();
}

void AFBRealmSkyActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!Sky.IsLoaded() || FMath::IsNearlyZero(TimeScale)) return;
    UnixTime += static_cast<double>(DeltaSeconds) * static_cast<double>(TimeScale);
    LiveAccum += DeltaSeconds;
    if (LiveAccum >= 0.1f)
    {
        LiveAccum = 0.f;
        ApplySky();
    }
}

void AFBRealmSkyActor::OnRep_Clock()
{
    if (Sky.IsLoaded()) ApplySky();
}

void AFBRealmSkyActor::SetDomeAndLocalHour(FName InDomeId, double LocalHour)
{
    const double Clamped = FMath::Fmod(FMath::Fmod(LocalHour, 24.0) + 24.0, 24.0);
    const double NewUnix = BaseSolsticeUtc() + (Clamped * 3600.0) - (ObsLon * 240.0);
    SetClock(InDomeId, NewUnix, TimeScale);
}

void AFBRealmSkyActor::SetClock(FName InDomeId, double InUnixTime, float InTimeScale)
{
    DomeId = InDomeId;
    UnixTime = InUnixTime;
    TimeScale = InTimeScale;
    if (Sky.IsLoaded()) ApplySky();
}

void AFBRealmSkyActor::EnsureSceneLights()
{
    UWorld* W = GetWorld();
    if (!W) return;

    for (TActorIterator<ADirectionalLight> It(W); It; ++It) { SunLight = *It; break; }
    for (TActorIterator<ASkyLight> It(W); It; ++It) { SkyLight = *It; break; }
    for (TActorIterator<ASkyAtmosphere> It(W); It; ++It) { SkyAtmo = *It; break; }
    for (TActorIterator<AExponentialHeightFog> It(W); It; ++It) { HeightFog = *It; break; }
    for (TActorIterator<APostProcessVolume> It(W); It; ++It) { PostProcess = *It; break; }

    FActorSpawnParameters Sp;
    Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

    if (!SunLight) SunLight = W->SpawnActor<ADirectionalLight>(FVector(0, 0, 2000), FRotator(-40, 20, 0), Sp);
    if (!SkyAtmo) SkyAtmo = W->SpawnActor<ASkyAtmosphere>(FVector::ZeroVector, FRotator::ZeroRotator, Sp);
    if (!SkyLight) SkyLight = W->SpawnActor<ASkyLight>(FVector(0, 0, 1500), FRotator::ZeroRotator, Sp);
    if (!HeightFog) HeightFog = W->SpawnActor<AExponentialHeightFog>(FVector(0, 0, 100), FRotator::ZeroRotator, Sp);
    if (!PostProcess)
    {
        PostProcess = W->SpawnActor<APostProcessVolume>(FVector::ZeroVector, FRotator::ZeroRotator, Sp);
        if (PostProcess) PostProcess->bUnbound = true;
    }

    if (SunLight && SunLight->GetLightComponent())
    {
        SunLight->GetLightComponent()->SetMobility(EComponentMobility::Movable);
        if (UDirectionalLightComponent* DLC = Cast<UDirectionalLightComponent>(SunLight->GetLightComponent()))
        {
            DLC->SetAtmosphereSunLight(true);
            DLC->VolumetricScatteringIntensity = 1.4f;
        }
    }
    if (SkyLight && SkyLight->GetLightComponent())
    {
        SkyLight->GetLightComponent()->SetMobility(EComponentMobility::Movable);
        SkyLight->GetLightComponent()->bRealTimeCapture = true;
    }
}

void AFBRealmSkyActor::BuildProjectionComponents()
{
    UStaticMesh* Sphere = FB::Sphere();
    if (!Sphere) return;

    auto SetupVis = [&](UPrimitiveComponent* Comp)
    {
        Comp->SetupAttachment(RootComponent);
        Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Comp->SetCastShadow(false);
        Comp->SetCanEverAffectNavigation(false);
        Comp->bAffectDynamicIndirectLighting = false;
        Comp->RegisterComponent();
    };

    if (!StarMesh)
    {
        StarMesh = NewObject<UInstancedStaticMeshComponent>(this, TEXT("VaultStars"));
        StarMesh->SetStaticMesh(Sphere);
        StarMesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(0.95f, 0.94f, 0.88f), 6.0f));
        SetupVis(StarMesh);
    }
    if (!WandererMesh)
    {
        WandererMesh = NewObject<UInstancedStaticMeshComponent>(this, TEXT("VaultWanderers"));
        WandererMesh->SetStaticMesh(Sphere);
        WandererMesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.0f, 0.78f, 0.42f), 9.0f));
        SetupVis(WandererMesh);
    }
    if (!MoonDisc)
    {
        MoonDisc = NewObject<UStaticMeshComponent>(this, TEXT("VaultMoon"));
        MoonDisc->SetStaticMesh(Sphere);
        MoonDisc->SetMaterial(0, FB::MakeGlow(this, FLinearColor(0.86f, 0.90f, 1.0f), 8.0f));
        SetupVis(MoonDisc);
    }
    if (!SunDisc)
    {
        SunDisc = NewObject<UStaticMeshComponent>(this, TEXT("VaultSun"));
        SunDisc->SetStaticMesh(Sphere);
        SunDisc->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.0f, 0.88f, 0.62f), 14.0f));
        SetupVis(SunDisc);
    }
}

// Ashgate coordinates: +X = East (toward Palace), +Y = North, +Z = Up.
// Azimuth 0 = North (+Y), 90 = East (+X), 180 = South (-Y), 270 = West (-X).
FVector AFBRealmSkyActor::AltAzToWorldDir(double AltDeg, double AzDeg)
{
    const double Alt = AltDeg * FB_SKY_D2R;
    const double Az = AzDeg * FB_SKY_D2R;
    const double CA = std::cos(Alt);
    return FVector(CA * std::sin(Az), CA * std::cos(Az), std::sin(Alt)).GetSafeNormal();
}

FRotator AFBRealmSkyActor::AltAzToLightRotation(double AltDeg, double AzDeg)
{
    // Light shines FROM the sky body TOWARD the ground (-Dir).
    const FVector FromSky = -AltAzToWorldDir(AltDeg, AzDeg);
    return FromSky.Rotation();
}

void AFBRealmSkyActor::ApplySky()
{
    if (!Sky.IsLoaded()) return;
    if (!Sky.UseDome(DomeId)) Sky.UseDome(FName(TEXT("realm")));

    const FFBRealmConditions C = Sky.Conditions(ObsLat, ObsLon, UnixTime);
    if (!C.bValid) return;
    LastConditions = C;

    // True-Earth dome atmospheric perspective: below 6 deg apparent altitude the receding sun drops into true night (matches IsNight())
    const bool bSunUp = C.bHasSun && C.Sun.bVisible && C.Sun.Alt >= 6.0;
    const float SunAlt = bSunUp ? static_cast<float>(C.Sun.Alt - 6.0) : 0.f;
    const float DayT = FMath::Clamp(SunAlt / 30.f, 0.f, 1.f);        // 0 at horizon, 1 at high sun
    const float WarmT = FMath::Clamp(SunAlt / 14.f, 0.f, 1.f);       // golden sunrise/sunset transition
    const float StarOpacity = bSunUp ? FMath::Clamp((8.f - SunAlt) / 8.f, 0.f, 1.f) : 1.f;

    if (SunLight && SunLight->GetLightComponent())
    {
        if (UDirectionalLightComponent* DLC = Cast<UDirectionalLightComponent>(SunLight->GetLightComponent()))
            DLC->SetAtmosphereSunLight(bSunUp);
        if (bSunUp)
        {
            SunLight->SetActorRotation(AltAzToLightRotation(FMath::Max(4.0, C.Sun.Alt), C.Sun.Az));
            const FLinearColor Col = FMath::Lerp(FLinearColor(1.0f, 0.82f, 0.68f), FLinearColor(1.0f, 0.93f, 0.84f), WarmT);
            SunLight->GetLightComponent()->SetLightColor(Col);
            SunLight->GetLightComponent()->SetIntensity(FMath::Lerp(7.0f, 9.0f, DayT));
        }
        else if (C.Moon.bVisible && C.Moon.Alt > 2.0)
        {
            SunLight->SetActorRotation(AltAzToLightRotation(FMath::Max(18.0, C.Moon.Alt), C.Moon.Az));
            SunLight->GetLightComponent()->SetLightColor(FLinearColor(0.76f, 0.84f, 0.96f));
            SunLight->GetLightComponent()->SetIntensity(1.20f);
        }
        else
        {
            // Deep Cimmerian or moonless starlight fill so silhouettes remain legible without neon
            SunLight->SetActorRotation(FRotator(-48.f, 35.f, 0.f));
            SunLight->GetLightComponent()->SetLightColor(FLinearColor(0.38f, 0.50f, 0.85f));
            SunLight->GetLightComponent()->SetIntensity(0.28f);
        }
    }

    if (SkyAtmo && SkyAtmo->GetComponent())
    {
        const FLinearColor SkyTint = bSunUp
            ? FMath::Lerp(FLinearColor(0.95f, 0.88f, 0.96f), FLinearColor(1.0f, 1.0f, 1.0f), WarmT)
            : FLinearColor(0.012f, 0.018f, 0.048f);
        SkyAtmo->GetComponent()->SetSkyLuminanceFactor(SkyTint);
    }

    if (SkyLight && SkyLight->GetLightComponent())
    {
        SkyLight->GetLightComponent()->SetIntensity(bSunUp ? FMath::Lerp(4.8f, 4.6f, DayT) : 0.60f);
        SkyLight->GetLightComponent()->RecaptureSky();
    }

    if (HeightFog && HeightFog->GetComponent())
    {
        UExponentialHeightFogComponent* Fog = HeightFog->GetComponent();
        const float Density = bSunUp ? FMath::Lerp(0.015f, 0.005f, WarmT) : 0.008f;
        const FLinearColor FogCol = bSunUp
            ? FMath::Lerp(FLinearColor(0.26f, 0.19f, 0.16f), FLinearColor(0.28f, 0.25f, 0.20f), WarmT)
            : FLinearColor(0.012f, 0.015f, 0.030f);
        Fog->SetFogDensity(Density);
        Fog->SetFogHeightFalloff(0.08f);
        Fog->SetFogInscatteringColor(FogCol);
        Fog->bEnableVolumetricFog = true;
    }

    if (PostProcess)
    {
        FPostProcessSettings& St = PostProcess->Settings;
        St.bOverride_AutoExposureMethod = true;
        St.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
        St.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
        St.AutoExposureApplyPhysicalCameraExposure = false;
        St.bOverride_AutoExposureBias = true;
        St.AutoExposureBias = bSunUp ? FMath::Lerp(1.65f, 1.1f, DayT) : 1.50f;
        St.bOverride_BloomIntensity = true;
        St.BloomIntensity = 0.50f;
        St.bOverride_VignetteIntensity = true;
        St.VignetteIntensity = 0.32f;
    }

    UpdateProjectionVault(C, StarOpacity);
    UpdateLanterns(IsNight());

    UE_LOG(LogFirebird, Display, TEXT("FB_REALMSKY dome=%s hour=%d gov=%s(%s) sun=%s(alt=%.1f,az=%.1f) moon=%s(alt=%.1f) age=%s pole=%s"),
        *C.DomeId.ToString(), C.Hour.Hour, *C.Hour.Governor, *C.Hour.Nature,
        bSunUp ? TEXT("up") : TEXT("down"), C.Sun.Alt, C.Sun.Az,
        C.Moon.bVisible ? TEXT("up") : TEXT("down"), C.Moon.Alt,
        *C.Age, C.Pole.bValid ? *C.Pole.Name : TEXT("none"));
}

void AFBRealmSkyActor::UpdateProjectionVault(const FFBRealmConditions& C, float StarOpacity)
{
    const FVector Origin = GetActorLocation();

    if (SunDisc)
    {
        const bool bShowSun = C.bHasSun && C.Sun.bVisible && C.Sun.Alt > 0.2;
        SunDisc->SetVisibility(bShowSun);
        if (bShowSun)
        {
            const FVector Dir = AltAzToWorldDir(C.Sun.Alt, C.Sun.Az);
            SunDisc->SetWorldLocation(Origin + Dir * (VaultRadiusCm * 0.96f));
            SunDisc->SetWorldScale3D(FVector(14.0f));
        }
    }

    if (MoonDisc)
    {
        const bool bShowMoon = C.Moon.bVisible && C.Moon.Alt > 0.5;
        MoonDisc->SetVisibility(bShowMoon);
        if (bShowMoon)
        {
            const FVector Dir = AltAzToWorldDir(C.Moon.Alt, C.Moon.Az);
            MoonDisc->SetWorldLocation(Origin + Dir * (VaultRadiusCm * 0.94f));
            MoonDisc->SetWorldScale3D(FVector(10.5f));
        }
    }

    if (StarMesh)
    {
        StarMesh->ClearInstances();
        const bool bShowStars = StarOpacity > 0.05f;
        StarMesh->SetVisibility(bShowStars);
        if (bShowStars)
        {
            for (const FFBRealmCatalogStar& S : Sky.GetCatalogStars())
            {
                const FFBRealmSight Seen = Sky.StarSeen(ObsLat, ObsLon, UnixTime, S.Ra, S.Dec, C.Year);
                if (!Seen.bVisible || Seen.Alt < 3.0) continue;
                const FVector Dir = AltAzToWorldDir(Seen.Alt, Seen.Az);
                const float MagScale = FMath::Clamp(2.8f - static_cast<float>(S.Mag) * 0.45f, 0.7f, 3.0f) * StarOpacity;
                StarMesh->AddInstance(FTransform(FRotator::ZeroRotator, Origin + Dir * VaultRadiusCm, FVector(MagScale)), true);
            }
        }
    }

    if (WandererMesh)
    {
        WandererMesh->ClearInstances();
        const bool bShowW = StarOpacity > 0.05f;
        WandererMesh->SetVisibility(bShowW);
        if (bShowW)
        {
            for (const FString& Body : Sky.GetWandererNames())
            {
                const FFBRealmSight Seen = Sky.WandererSeen(Body, ObsLat, ObsLon, UnixTime);
                if (!Seen.bVisible || Seen.Alt < 3.0) continue;
                const FVector Dir = AltAzToWorldDir(Seen.Alt, Seen.Az);
                WandererMesh->AddInstance(FTransform(FRotator::ZeroRotator, Origin + Dir * (VaultRadiusCm * 0.98f), FVector(3.4f * StarOpacity)), true);
            }
        }
    }
}

void AFBRealmSkyActor::UpdateLanterns(bool bLit)
{
    UWorld* W = GetWorld();
    if (!W) return;
    static const FName LanternTag(TEXT("FBLantern"));
    for (TActorIterator<APointLight> It(W); It; ++It)
    {
        if (It->ActorHasTag(LanternTag) && It->GetLightComponent())
        {
            It->GetLightComponent()->SetVisibility(bLit);
        }
    }
}
