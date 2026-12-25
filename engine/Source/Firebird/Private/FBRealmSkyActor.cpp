#include "FBRealmSkyActor.h"
#include "FBAshgateWorld.h"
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
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include <cmath>

namespace
{
    constexpr double FB_SKY_D2R = 3.14159265358979323846 / 180.0;

    float SmoothStep01(float T)
    {
        const float C = FMath::Clamp(T, 0.f, 1.f);
        return C * C * (3.f - 2.f * C);
    }

    FLinearColor ReadColor3(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, const FLinearColor& Fallback)
    {
        if (!Obj.IsValid()) return Fallback;
        const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
        if (Obj->TryGetArrayField(Field, Arr) && Arr && Arr->Num() >= 3)
        {
            return FLinearColor(
                static_cast<float>((*Arr)[0]->AsNumber()),
                static_cast<float>((*Arr)[1]->AsNumber()),
                static_cast<float>((*Arr)[2]->AsNumber()),
                1.0f);
        }
        return Fallback;
    }

    FAutoConsoleCommandWithWorldAndArgs CmdSetSky(
        TEXT("fb.sky"),
        TEXT("Set live True-Earth dome & local hour: fb.sky <realm|ogygia|muspell|niflheim|cimmerian|elysium> <dawn|day|dusk|night|0..24>"),
        FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
        {
            if (!World) return;
            AFBRealmSkyActor* Actor = AFBRealmSkyActor::Get(World);
            if (!Actor) Actor = World->SpawnActor<AFBRealmSkyActor>();
            if (!Actor) return;
            const FName Dome = Args.Num() >= 1 ? FName(*Args[0].ToLower()) : FName(TEXT("realm"));
            double Hour = 13.0;
            if (Args.Num() >= 2)
            {
                const FString HStr = Args[1].TrimStartAndEnd().ToLower();
                if (HStr == TEXT("dawn") || HStr == TEXT("day") || HStr == TEXT("dusk") || HStr == TEXT("night") || HStr == TEXT("fire"))
                    Hour = AFBRealmSkyActor::CanonicalHourToLocalSolar(FName(*HStr));
                else
                    Hour = FCString::Atod(*HStr);
            }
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

double AFBRealmSkyActor::CanonicalHourToLocalSolar(FName HourName)
{
    const FString H = HourName.ToString().ToLower();
    if (H == TEXT("dawn")) return 5.2;
    if (H == TEXT("dusk")) return 18.6;
    if (H == TEXT("night") || H == TEXT("fire")) return 23.0;
    return 13.0;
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

void AFBRealmSkyActor::LoadLightingTable()
{
    Stops.Reset();
    DomeMods.Reset();
    bLightingTableLoaded = false;

    const FString Path = FPaths::Combine(FFBRealmSky::DefaultDataDir(), TEXT("sky-lighting.v1.json"));
    FString Raw;
    TSharedPtr<FJsonObject> Root;
    if (FFileHelper::LoadFileToString(Raw, *Path) &&
        FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) &&
        Root.IsValid())
    {
        FString AnchorIso;
        if (Root->TryGetStringField(TEXT("anchor_date_utc"), AnchorIso))
        {
            FDateTime Dt;
            if (FDateTime::ParseIso8601(*AnchorIso, Dt))
                AnchorUtc = static_cast<double>(Dt.ToUnixTimestamp());
        }

        double Num = 0.0;
        if (Root->TryGetNumberField(TEXT("lamps_on_below_sun_alt_deg"), Num)) LampsOnBelowSunAltDeg = static_cast<float>(Num);
        if (Root->TryGetNumberField(TEXT("sun_visible_min_alt_deg"), Num)) SunVisibleMinAltDeg = static_cast<float>(Num);
        if (Root->TryGetNumberField(TEXT("sun_shadow_min_alt_deg"), Num)) SunShadowMinAltDeg = static_cast<float>(Num);

        const TSharedPtr<FJsonObject>* MoonObj = nullptr;
        if (Root->TryGetObjectField(TEXT("moon_light"), MoonObj) && MoonObj && MoonObj->IsValid())
        {
            MoonColor = ReadColor3(*MoonObj, TEXT("color"), MoonColor);
            if ((*MoonObj)->TryGetNumberField(TEXT("intensity_norm"), Num)) MoonIntensityNorm = static_cast<float>(Num);
            if ((*MoonObj)->TryGetNumberField(TEXT("min_alt_deg"), Num)) MoonMinAltDeg = static_cast<float>(Num);
            if ((*MoonObj)->TryGetNumberField(TEXT("volumetric_scattering"), Num)) MoonVolumetric = static_cast<float>(Num);
        }

        const TSharedPtr<FJsonObject>* StarObj = nullptr;
        if (Root->TryGetObjectField(TEXT("starlight_fallback"), StarObj) && StarObj && StarObj->IsValid())
        {
            StarlightColor = ReadColor3(*StarObj, TEXT("color"), StarlightColor);
            if ((*StarObj)->TryGetNumberField(TEXT("intensity_norm"), Num)) StarlightIntensityNorm = static_cast<float>(Num);
            if ((*StarObj)->TryGetNumberField(TEXT("pitch_deg"), Num)) StarlightPitchDeg = static_cast<float>(Num);
            if ((*StarObj)->TryGetNumberField(TEXT("yaw_deg"), Num)) StarlightYawDeg = static_cast<float>(Num);
            if ((*StarObj)->TryGetNumberField(TEXT("volumetric_scattering"), Num)) StarlightVolumetric = static_cast<float>(Num);
        }

        const TSharedPtr<FJsonObject>* CandleObj = nullptr;
        if (Root->TryGetObjectField(TEXT("candlelight"), CandleObj) && CandleObj && CandleObj->IsValid())
        {
            CandleColor = ReadColor3(*CandleObj, TEXT("color"), CandleColor);
            if ((*CandleObj)->TryGetNumberField(TEXT("max_intensity"), Num)) CandleMaxIntensity = static_cast<float>(Num);
            if ((*CandleObj)->TryGetNumberField(TEXT("source_radius_cm"), Num)) CandleSourceRadiusCm = static_cast<float>(Num);
        }

        const TSharedPtr<FJsonObject>* GradeObj = nullptr;
        if (Root->TryGetObjectField(TEXT("film_grade"), GradeObj) && GradeObj && GradeObj->IsValid())
        {
            if ((*GradeObj)->TryGetNumberField(TEXT("saturation"), Num)) FilmSaturation = static_cast<float>(Num);
            if ((*GradeObj)->TryGetNumberField(TEXT("contrast"), Num)) FilmContrast = static_cast<float>(Num);
            if ((*GradeObj)->TryGetNumberField(TEXT("bloom_intensity"), Num)) FilmBloom = static_cast<float>(Num);
            if ((*GradeObj)->TryGetNumberField(TEXT("vignette_intensity"), Num)) FilmVignette = static_cast<float>(Num);
            if ((*GradeObj)->TryGetNumberField(TEXT("local_exposure_shadow_contrast"), Num)) FilmLocalShadow = static_cast<float>(Num);
            if ((*GradeObj)->TryGetNumberField(TEXT("local_exposure_highlight_contrast"), Num)) FilmLocalHighlight = static_cast<float>(Num);
        }

        const TSharedPtr<FJsonObject>* ScalesObj = nullptr;
        if (Root->TryGetObjectField(TEXT("engine_scales"), ScalesObj) && ScalesObj && ScalesObj->IsValid())
        {
            const TSharedPtr<FJsonObject>* UeObj = nullptr;
            if ((*ScalesObj)->TryGetObjectField(TEXT("ue5"), UeObj) && UeObj && UeObj->IsValid())
            {
                if ((*UeObj)->TryGetNumberField(TEXT("directional_max_lux"), Num)) UeDirectionalMaxLux = static_cast<float>(Num);
                if ((*UeObj)->TryGetNumberField(TEXT("sky_light_scale"), Num)) UeSkyLightScale = static_cast<float>(Num);
                if ((*UeObj)->TryGetNumberField(TEXT("fog_density_scale"), Num)) UeFogDensityScale = static_cast<float>(Num);
                if ((*UeObj)->TryGetNumberField(TEXT("exposure_bias_offset"), Num)) UeExposureOffset = static_cast<float>(Num);
                if ((*UeObj)->TryGetNumberField(TEXT("sky_bounce_max_intensity"), Num)) UeSkyBounceMaxIntensity = static_cast<float>(Num);
            }
        }

        const TArray<TSharedPtr<FJsonValue>>* StopArr = nullptr;
        if (Root->TryGetArrayField(TEXT("stops"), StopArr) && StopArr)
        {
            for (const auto& V : *StopArr)
            {
                const TSharedPtr<FJsonObject>* O = nullptr;
                if (!V.IsValid() || !V->TryGetObject(O) || !O || !O->IsValid()) continue;
                FFBSkyLightingStop S;
                (*O)->TryGetStringField(TEXT("id"), S.Id);
                if ((*O)->TryGetNumberField(TEXT("sun_alt_deg"), Num)) S.SunAltDeg = static_cast<float>(Num);
                if ((*O)->TryGetNumberField(TEXT("sun_intensity_norm"), Num)) S.SunIntensityNorm = static_cast<float>(Num);
                S.SunColor = ReadColor3(*O, TEXT("sun_color"), S.SunColor);
                if ((*O)->TryGetNumberField(TEXT("sun_volumetric"), Num)) S.SunVolumetric = static_cast<float>(Num);
                if ((*O)->TryGetNumberField(TEXT("sky_intensity"), Num)) S.SkyIntensity = static_cast<float>(Num);
                S.SkyLuminance = ReadColor3(*O, TEXT("sky_luminance"), S.SkyLuminance);
                S.Zenith = ReadColor3(*O, TEXT("zenith"), S.Zenith);
                S.Horizon = ReadColor3(*O, TEXT("horizon"), S.Horizon);
                if ((*O)->TryGetNumberField(TEXT("fog_density"), Num)) S.FogDensity = static_cast<float>(Num);
                S.FogColor = ReadColor3(*O, TEXT("fog_color"), S.FogColor);
                if ((*O)->TryGetNumberField(TEXT("volumetric_extinction"), Num)) S.VolumetricExtinction = static_cast<float>(Num);
                if ((*O)->TryGetNumberField(TEXT("exposure_bias"), Num)) S.ExposureBias = static_cast<float>(Num);
                S.GradeGain = ReadColor3(*O, TEXT("grade_gain"), S.GradeGain);
                if ((*O)->TryGetNumberField(TEXT("star_opacity"), Num)) S.StarOpacity = static_cast<float>(Num);
                Stops.Add(MoveTemp(S));
            }
            Stops.Sort([](const FFBSkyLightingStop& A, const FFBSkyLightingStop& B) { return A.SunAltDeg < B.SunAltDeg; });
        }

        const TSharedPtr<FJsonObject>* ModsObj = nullptr;
        if (Root->TryGetObjectField(TEXT("dome_modifiers"), ModsObj) && ModsObj && ModsObj->IsValid())
        {
            for (const auto& Pair : (*ModsObj)->Values)
            {
                const TSharedPtr<FJsonObject>* MObj = nullptr;
                if (!Pair.Value.IsValid() || !Pair.Value->TryGetObject(MObj) || !MObj || !MObj->IsValid()) continue;
                FFBSkyDomeMod Mod;
                if ((*MObj)->TryGetNumberField(TEXT("sun_scale"), Num)) Mod.SunScale = static_cast<float>(Num);
                if ((*MObj)->TryGetNumberField(TEXT("sky_scale"), Num)) Mod.SkyScale = static_cast<float>(Num);
                if ((*MObj)->TryGetNumberField(TEXT("fog_scale"), Num)) Mod.FogScale = static_cast<float>(Num);
                Mod.SunTint = ReadColor3(*MObj, TEXT("sun_tint"), Mod.SunTint);
                DomeMods.Add(FName(*FString(Pair.Key).ToLower()), Mod);
            }
        }

        bLightingTableLoaded = Stops.Num() >= 2;
        UE_LOG(LogFirebird, Display, TEXT("FB_SKY_LIGHTING loaded %d stops, %d domes from %s"), Stops.Num(), DomeMods.Num(), *Path);
    }

    // Safe fallback matching sky-lighting.v1.json if file is absent in minimal test maps
    if (!bLightingTableLoaded)
    {
        UE_LOG(LogFirebird, Warning, TEXT("FB_SKY_LIGHTING fallback defaults used (could not read %s)"), *Path);
        FFBSkyLightingStop Night;
        Night.Id = TEXT("deep_night"); Night.SunAltDeg = -4.f; Night.SunIntensityNorm = 0.f;
        Night.SunColor = FLinearColor(1.f, 0.54f, 0.34f); Night.SunVolumetric = 2.1f;
        Night.SkyIntensity = 0.16f; Night.SkyLuminance = FLinearColor(0.016f, 0.024f, 0.056f);
        Night.FogDensity = 0.0085f; Night.FogColor = FLinearColor(0.022f, 0.028f, 0.048f);
        Night.VolumetricExtinction = 1.35f; Night.ExposureBias = 0.62f;
        Night.GradeGain = FLinearColor(0.96f, 0.98f, 1.03f); Night.StarOpacity = 1.0f;

        FFBSkyLightingStop Golden;
        Golden.Id = TEXT("golden_hour"); Golden.SunAltDeg = 8.f; Golden.SunIntensityNorm = 0.66f;
        Golden.SunColor = FLinearColor(1.f, 0.81f, 0.62f); Golden.SunVolumetric = 2.5f;
        Golden.SkyIntensity = 0.58f; Golden.SkyLuminance = FLinearColor(0.74f, 0.66f, 0.68f);
        Golden.FogDensity = 0.0115f; Golden.FogColor = FLinearColor(0.24f, 0.19f, 0.15f);
        Golden.VolumetricExtinction = 1.45f; Golden.ExposureBias = 0.40f;
        Golden.GradeGain = FLinearColor(1.03f, 0.99f, 0.94f); Golden.StarOpacity = 0.16f;

        FFBSkyLightingStop Day;
        Day.Id = TEXT("high_day"); Day.SunAltDeg = 42.f; Day.SunIntensityNorm = 1.0f;
        Day.SunColor = FLinearColor(1.f, 0.94f, 0.86f); Day.SunVolumetric = 0.75f;
        Day.SkyIntensity = 1.00f; Day.SkyLuminance = FLinearColor(1.f, 1.f, 1.f);
        Day.FogDensity = 0.0035f; Day.FogColor = FLinearColor(0.28f, 0.26f, 0.23f);
        Day.VolumetricExtinction = 0.65f; Day.ExposureBias = 0.26f;
        Day.GradeGain = FLinearColor(1.01f, 1.00f, 0.97f); Day.StarOpacity = 0.0f;

        Stops = { Night, Golden, Day };
    }
}

FFBSkyLightingEval AFBRealmSkyActor::EvaluateLighting(const FFBRealmConditions& C) const
{
    FFBSkyLightingEval Out;
    if (Stops.IsEmpty()) return Out;

    const FFBSkyDomeMod* ModPtr = DomeMods.Find(C.DomeId);
    const FFBSkyDomeMod Mod = ModPtr ? *ModPtr : FFBSkyDomeMod();

    const bool bHasVisibleSun = C.bHasSun && C.Sun.bVisible && C.Sun.Alt >= SunVisibleMinAltDeg && Mod.SunScale > 0.01f;
    const float AltDeg = bHasVisibleSun ? static_cast<float>(C.Sun.Alt) : -12.f;
    Out.SunAltDeg = AltDeg;

    // Locate bracketing stops and Hermite-smoothstep interpolate across the continuous solar curve
    const FFBSkyLightingStop* A = &Stops[0];
    const FFBSkyLightingStop* B = &Stops.Last();
    float T = 0.f;
    if (AltDeg <= Stops[0].SunAltDeg)
    {
        A = B = &Stops[0];
        T = 0.f;
    }
    else if (AltDeg >= Stops.Last().SunAltDeg)
    {
        A = B = &Stops.Last();
        T = 0.f;
    }
    else
    {
        for (int32 i = 0; i < Stops.Num() - 1; ++i)
        {
            if (AltDeg >= Stops[i].SunAltDeg && AltDeg <= Stops[i + 1].SunAltDeg)
            {
                A = &Stops[i];
                B = &Stops[i + 1];
                const float Span = FMath::Max(0.001f, B->SunAltDeg - A->SunAltDeg);
                T = SmoothStep01((AltDeg - A->SunAltDeg) / Span);
                break;
            }
        }
    }

    const float SunNorm = FMath::Lerp(A->SunIntensityNorm, B->SunIntensityNorm, T);
    const FLinearColor SunCol = FMath::Lerp(A->SunColor, B->SunColor, T) * Mod.SunTint;
    const float SunVol = FMath::Lerp(A->SunVolumetric, B->SunVolumetric, T);

    Out.SkyIntensity = FMath::Lerp(A->SkyIntensity, B->SkyIntensity, T) * Mod.SkyScale * UeSkyLightScale;
    Out.SkyLuminance = FMath::Lerp(A->SkyLuminance, B->SkyLuminance, T);
    Out.FogDensity = FMath::Lerp(A->FogDensity, B->FogDensity, T) * Mod.FogScale * UeFogDensityScale;
    Out.FogColor = FMath::Lerp(A->FogColor, B->FogColor, T);
    Out.VolumetricExtinction = FMath::Lerp(A->VolumetricExtinction, B->VolumetricExtinction, T);
    Out.ExposureBias = FMath::Lerp(A->ExposureBias, B->ExposureBias, T) + UeExposureOffset;
    Out.GradeGain = FMath::Lerp(A->GradeGain, B->GradeGain, T);
    Out.StarOpacity = bHasVisibleSun ? FMath::Lerp(A->StarOpacity, B->StarOpacity, T) : 1.0f;

    Out.bSunActive = bHasVisibleSun && SunNorm > 0.04f;
    Out.bLampsLit = !Out.bSunActive || (AltDeg < LampsOnBelowSunAltDeg);

    if (Out.bSunActive)
    {
        Out.PrimaryRot = AltAzToLightRotation(FMath::Max(static_cast<double>(SunShadowMinAltDeg), C.Sun.Alt), C.Sun.Az);
        Out.PrimaryColor = SunCol;
        Out.PrimaryIntensity = SunNorm * UeDirectionalMaxLux * Mod.SunScale;
        Out.PrimaryVolumetric = SunVol;

        // Skylight aperture bounce scales smoothly from warm golden Dawn/Dusk to crisp ivory Day
        const FLinearColor ZenithCol = FMath::Lerp(A->Zenith, B->Zenith, T);
        Out.SkyBounceColor = FMath::Lerp(SunCol, FLinearColor(0.94f, 0.96f, 1.0f), 0.30f * FMath::Clamp(ZenithCol.B, 0.f, 1.f));
        Out.SkyBounceIntensity = FMath::Lerp(0.28f, 1.00f, SunNorm) * UeSkyBounceMaxIntensity * Mod.SunScale;
    }
    else if (C.Moon.bVisible && C.Moon.Alt > 1.0)
    {
        Out.bMoonActive = true;
        Out.PrimaryRot = AltAzToLightRotation(FMath::Max(static_cast<double>(MoonMinAltDeg), C.Moon.Alt), C.Moon.Az);
        Out.PrimaryColor = MoonColor;
        Out.PrimaryIntensity = MoonIntensityNorm * UeDirectionalMaxLux;
        Out.PrimaryVolumetric = MoonVolumetric;
        Out.SkyBounceColor = MoonColor;
        Out.SkyBounceIntensity = 0.28f * UeSkyBounceMaxIntensity;
    }
    else
    {
        Out.PrimaryRot = FRotator(StarlightPitchDeg, StarlightYawDeg, 0.f);
        Out.PrimaryColor = StarlightColor;
        Out.PrimaryIntensity = StarlightIntensityNorm * UeDirectionalMaxLux;
        Out.PrimaryVolumetric = StarlightVolumetric;
        Out.SkyBounceColor = StarlightColor;
        Out.SkyBounceIntensity = 0.10f * UeSkyBounceMaxIntensity;
    }

    return Out;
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
    LoadLightingTable();

    // Command-line overrides for automated testing and captures (-FBDome=ogygia -FBHour=dusk|23)
    FString CliDome;
    if (FParse::Value(FCommandLine::Get(), TEXT("FBDome="), CliDome) && !CliDome.IsEmpty())
        DomeId = FName(*CliDome.ToLower());

    FString CliHourStr;
    if (FParse::Value(FCommandLine::Get(), TEXT("FBHour="), CliHourStr) && !CliHourStr.IsEmpty())
    {
        const FString Low = CliHourStr.TrimStartAndEnd().ToLower();
        double Hr = 13.0;
        if (Low == TEXT("dawn") || Low == TEXT("day") || Low == TEXT("dusk") || Low == TEXT("night") || Low == TEXT("fire"))
            Hr = CanonicalHourToLocalSolar(FName(*Low));
        else
            Hr = FCString::Atod(*Low);
        UnixTime = AnchorUtc + (Hr * 3600.0) - (ObsLon * 240.0);
    }
    else if (const UWorld* W = GetWorld())
    {
        const FString MapName = W->GetMapName();
        if (MapName.Contains(TEXT("Night")) || MapName.Contains(TEXT("Fire")))
            UnixTime = AnchorUtc + (CanonicalHourToLocalSolar(FName(TEXT("night"))) * 3600.0) - (ObsLon * 240.0);
        else if (MapName.Contains(TEXT("Dawn")))
            UnixTime = AnchorUtc + (CanonicalHourToLocalSolar(FName(TEXT("dawn"))) * 3600.0) - (ObsLon * 240.0);
        else if (MapName.Contains(TEXT("Dusk")))
            UnixTime = AnchorUtc + (CanonicalHourToLocalSolar(FName(TEXT("dusk"))) * 3600.0) - (ObsLon * 240.0);
        else
            UnixTime = AnchorUtc + (CanonicalHourToLocalSolar(FName(TEXT("day"))) * 3600.0) - (ObsLon * 240.0);
    }

    EnsureSceneLights();
    BuildProjectionComponents();
    ApplySky();
}

void AFBRealmSkyActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    TickCandleFlicker(DeltaSeconds);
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
    const double NewUnix = AnchorUtc + (Clamped * 3600.0) - (ObsLon * 240.0);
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
    const FVector FromSky = -AltAzToWorldDir(AltDeg, AzDeg);
    return FromSky.Rotation();
}

void AFBRealmSkyActor::ApplySky()
{
    if (!Sky.IsLoaded()) return;
    if (Stops.IsEmpty()) LoadLightingTable();
    if (!Sky.UseDome(DomeId)) Sky.UseDome(FName(TEXT("realm")));

    const FFBRealmConditions C = Sky.Conditions(ObsLat, ObsLon, UnixTime);
    if (!C.bValid) return;
    LastConditions = C;

    const FFBSkyLightingEval E = EvaluateLighting(C);
    LastEval = E;

    if (SunLight && SunLight->GetLightComponent())
    {
        SunLight->SetActorRotation(E.PrimaryRot);
        SunLight->GetLightComponent()->SetLightColor(E.PrimaryColor);
        SunLight->GetLightComponent()->SetIntensity(E.PrimaryIntensity);
        if (UDirectionalLightComponent* DLC = Cast<UDirectionalLightComponent>(SunLight->GetLightComponent()))
        {
            DLC->SetAtmosphereSunLight(E.bSunActive);
            DLC->VolumetricScatteringIntensity = E.PrimaryVolumetric;
        }
    }

    if (SkyAtmo && SkyAtmo->GetComponent())
    {
        SkyAtmo->GetComponent()->SetSkyLuminanceFactor(E.SkyLuminance);
    }

    if (SkyLight && SkyLight->GetLightComponent())
    {
        SkyLight->GetLightComponent()->SetIntensity(E.SkyIntensity);
        SkyLight->GetLightComponent()->RecaptureSky();
    }

    if (HeightFog && HeightFog->GetComponent())
    {
        UExponentialHeightFogComponent* Fog = HeightFog->GetComponent();
        Fog->SetFogDensity(E.FogDensity);
        Fog->SetFogHeightFalloff(0.08f);
        Fog->SetFogInscatteringColor(E.FogColor);
        Fog->bEnableVolumetricFog = true;
        Fog->VolumetricFogExtinctionScale = E.VolumetricExtinction;
        Fog->VolumetricFogScatteringDistribution = 0.45f;
    }

    if (PostProcess)
    {
        FPostProcessSettings& St = PostProcess->Settings;
        St.bOverride_AutoExposureMethod = true;
        St.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
        St.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
        St.AutoExposureApplyPhysicalCameraExposure = false;
        St.bOverride_AutoExposureBias = true;
        St.AutoExposureBias = E.ExposureBias;
        St.bOverride_BloomIntensity = true;
        St.BloomIntensity = FilmBloom;
        St.bOverride_VignetteIntensity = true;
        St.VignetteIntensity = FilmVignette;
        // Single locked editorial monochrome film grade across the entire simulation
        St.bOverride_ColorSaturation = true;
        St.ColorSaturation = FVector4(FilmSaturation, FilmSaturation, FilmSaturation, 1.0f);
        St.bOverride_ColorContrast = true;
        St.ColorContrast = FVector4(FilmContrast, FilmContrast, FilmContrast, 1.0f);
        St.bOverride_ColorGain = true;
        St.ColorGain = FVector4(E.GradeGain.R, E.GradeGain.G, E.GradeGain.B, 1.0f);
        St.bOverride_LocalExposureShadowContrastScale = true;
        St.LocalExposureShadowContrastScale = FilmLocalShadow;
        St.bOverride_LocalExposureHighlightContrastScale = true;
        St.LocalExposureHighlightContrastScale = FilmLocalHighlight;
    }

    UpdateProjectionVault(C, E.StarOpacity);
    UpdateLanterns(E.bLampsLit);
    UpdateSkyBounceLights(E);

    UE_LOG(LogFirebird, Display,
        TEXT("FB_REALMSKY dome=%s hour=%d gov=%s(%s) sun=%s(alt=%.1f,az=%.1f) moon=%s(alt=%.1f) key=%.2f sky=%.2f exp=%.2f lamps=%d age=%s pole=%s"),
        *C.DomeId.ToString(), C.Hour.Hour, *C.Hour.Governor, *C.Hour.Nature,
        E.bSunActive ? TEXT("up") : TEXT("down"), C.Sun.Alt, C.Sun.Az,
        C.Moon.bVisible ? TEXT("up") : TEXT("down"), C.Moon.Alt,
        E.PrimaryIntensity, E.SkyIntensity, E.ExposureBias, E.bLampsLit ? 1 : 0,
        *C.Age, C.Pole.bValid ? *C.Pole.Name : TEXT("none"));
}

void AFBRealmSkyActor::UpdateProjectionVault(const FFBRealmConditions& C, float StarOpacity)
{
    const FVector Origin = GetActorLocation();

    if (SunDisc)
    {
        const bool bShowSun = C.bHasSun && C.Sun.bVisible && C.Sun.Alt > SunVisibleMinAltDeg;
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
    const AFBAshgateWorld* Ash = AFBAshgateWorld::Get(W);
    for (TActorIterator<APointLight> It(W); It; ++It)
    {
        if (It->ActorHasTag(LanternTag) && It->GetLightComponent())
        {
            UPointLightComponent* PLC = It->PointLightComponent;
            if (PLC)
            {
                // Enforce True-Earth 1900K Candlelight Law: zero modern LED bright whites anywhere in the simulation!
                PLC->SetLightColor(CandleColor);
                PLC->SetSourceRadius(CandleSourceRadiusCm);
                const float Clamped = FMath::Min(PLC->Intensity, CandleMaxIntensity);
                PLC->SetIntensity(Clamped);
                LanternBaseIntensity.FindOrAdd(PLC) = Clamped;
            }
            const bool bPlayerMarked = Ash && Ash->LitLanternNames.Contains(It->GetFName());
            It->GetLightComponent()->SetVisibility(bLit || bPlayerMarked);
        }
    }
}

void AFBRealmSkyActor::TickCandleFlicker(float DeltaSeconds)
{
    if (LanternBaseIntensity.IsEmpty()) return;
    FlickerTime += DeltaSeconds;
    for (auto It = LanternBaseIntensity.CreateIterator(); It; ++It)
    {
        UPointLightComponent* PLC = It.Key().Get();
        if (!PLC)
        {
            It.RemoveCurrent();
            continue;
        }
        if (!PLC->IsVisible()) continue;
        // Organic 1900K gaslight / candle breath (+/-5.5% gentle multi-harmonic wave, zero strobe)
        const FVector Loc = PLC->GetComponentLocation();
        const float Phase = (Loc.X * 0.013f) + (Loc.Y * 0.017f);
        const float Wave = 0.62f * FMath::Sin(FlickerTime * 3.1f + Phase)
                         + 0.38f * FMath::Sin(FlickerTime * 7.4f + Phase * 1.9f);
        PLC->SetIntensity(It.Value() * (1.0f + 0.055f * Wave));
    }
}

void AFBRealmSkyActor::UpdateSkyBounceLights(const FFBSkyLightingEval& E)
{
    UWorld* W = GetWorld();
    if (!W) return;
    static const FName SkyBounceTag(TEXT("FBSkyBounce"));
    for (TActorIterator<APointLight> It(W); It; ++It)
    {
        if (It->ActorHasTag(SkyBounceTag) && It->GetLightComponent())
        {
            It->GetLightComponent()->SetVisibility(E.SkyBounceIntensity > 0.5f);
            It->GetLightComponent()->SetIntensity(E.SkyBounceIntensity);
            It->GetLightComponent()->SetLightColor(E.SkyBounceColor);
        }
    }
}
