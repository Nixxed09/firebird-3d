#include "FBConvoy.h"
#include "FBWorldDrama.h"
#include "FBArt.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHudStyle.h"
#include "FBWeaponPickup.h"
#include "FBWeapons.h"
#include "Firebird.h"
#include "FirebirdCharacter.h"
#include "FirebirdHUD.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"

AFBSmugglerConvoy::AFBSmugglerConvoy()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    SetReplicateMovement(true);
    PrimaryActorTick.bCanEverTick = true;
    SetNetUpdateFrequency(20.f);

    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    RootComponent->SetMobility(EComponentMobility::Movable);

    ChassisRoot = CreateDefaultSubobject<USceneComponent>(TEXT("ChassisRoot"));
    ChassisRoot->SetupAttachment(RootComponent);
    ChassisRoot->SetMobility(EComponentMobility::Movable);

    VisualRoot = CreateDefaultSubobject<USceneComponent>(TEXT("VisualRoot"));
    VisualRoot->SetupAttachment(ChassisRoot);
    VisualRoot->SetMobility(EComponentMobility::Movable);

    HitHull = CreateDefaultSubobject<UBoxComponent>(TEXT("HitHull"));
    HitHull->SetupAttachment(ChassisRoot);
    HitHull->SetBoxExtent(FVector(142.f, 82.f, 92.f));
    HitHull->SetRelativeLocation(FVector(0.f, 0.f, 118.f));
    HitHull->SetCollisionObjectType(ECC_WorldDynamic);
    HitHull->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    HitHull->SetCollisionResponseToAllChannels(ECR_Ignore);
    HitHull->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
    HitHull->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
    HitHull->SetCanEverAffectNavigation(false);
}

void AFBSmugglerConvoy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBSmugglerConvoy, ConvoyKind);
    DOREPLIFETIME(AFBSmugglerConvoy, Faction);
    DOREPLIFETIME(AFBSmugglerConvoy, FactionName);
    DOREPLIFETIME(AFBSmugglerConvoy, QuarterKey);
    DOREPLIFETIME(AFBSmugglerConvoy, RouteName);
    DOREPLIFETIME(AFBSmugglerConvoy, CargoLabel);
    DOREPLIFETIME(AFBSmugglerConvoy, BannerColor);
    DOREPLIFETIME(AFBSmugglerConvoy, Hp);
    DOREPLIFETIME(AFBSmugglerConvoy, MaxHp);
    DOREPLIFETIME(AFBSmugglerConvoy, bTruce);
    DOREPLIFETIME(AFBSmugglerConvoy, bMarshalBounty);
    DOREPLIFETIME(AFBSmugglerConvoy, bIntercepted);
    DOREPLIFETIME(AFBSmugglerConvoy, bCompleted);
    DOREPLIFETIME(AFBSmugglerConvoy, DistanceTraveled);
    DOREPLIFETIME(AFBSmugglerConvoy, RouteLength);
}

void AFBSmugglerConvoy::BeginPlay()
{
    Super::BeginPlay();
    LastPos = GetActorLocation();
    BuildVisuals();
    UpdateLanternState();
}

void AFBSmugglerConvoy::EndPlay(const EEndPlayReason::Type Reason)
{
    if (HasAuthority())
    {
        for (TWeakObjectPtr<AHollow>& E : Escorts)
            if (E.IsValid() && E->IsAlive()) E->bHoldFire = false;
    }
    Super::EndPlay(Reason);
}

void AFBSmugglerConvoy::Configure(EFBConvoyKind InKind, EFBFaction InFaction, const FString& InFactionName,
                                  const FString& InQuarterKey, const FString& InRouteName, const FString& InCargoLabel,
                                  const FLinearColor& InBannerColor, const TArray<FVector>& InRoute, float InSpeed,
                                  bool bSpawnEscorts)
{
    ConvoyKind = InKind;
    Faction = InFaction;
    FactionName = InFactionName;
    QuarterKey = InQuarterKey;
    RouteName = InRouteName;
    CargoLabel = InCargoLabel;
    BannerColor = InBannerColor;
    Route = InRoute;
    RollSpeed = FMath::Max(110.f, InSpeed);
    MaxHp = Hp = (ConvoyKind == EFBConvoyKind::CartelConvoy) ? 240.f : 175.f;
    WaypointIndex = 1;
    DistanceTraveled = 0.f;
    RouteLength = 1.f;

    if (Route.Num() >= 2)
    {
        RouteLength = 0.f;
        for (int32 i = 1; i < Route.Num(); ++i)
            RouteLength += FVector::Dist2D(Route[i - 1], Route[i]);
        RouteLength = FMath::Max(1.f, RouteLength);

        FVector Start = Route[0];
        float GroundZ = Start.Z;
        if (SampleGround(Start, GroundZ)) Start.Z = GroundZ;
        SmoothedZ = Start.Z;
        bHasGroundZ = true;
        const FRotator StartRot = (Route[1] - Route[0]).GetSafeNormal2D().Rotation();
        SetActorLocationAndRotation(Start, StartRot);
        LastPos = Start;
    }

    bBuiltVisuals = false;
    BuildVisuals();
    UpdateLanternState();

    if (HasAuthority() && bSpawnEscorts)
        SpawnEscorts();

    ForceNetUpdate();
}

void AFBSmugglerConvoy::OnRep_VisualConfig()
{
    bBuiltVisuals = false;
    BuildVisuals();
    UpdateLanternState();
}

void AFBSmugglerConvoy::OnRep_State()
{
    UpdateLanternState();
    if (bIntercepted && HitHull)
        HitHull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

bool AFBSmugglerConvoy::SampleGround(const FVector& Pos, float& OutZ) const
{
    if (!GetWorld()) return false;
    FHitResult Hit;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(ConvoyGround), false, this);
    const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
    const FVector Top(Pos.X, Pos.Y, Pos.Z + 260.f);
    const FVector Bot(Pos.X, Pos.Y, Pos.Z - 360.f);
    if (GetWorld()->LineTraceSingleByObjectType(Hit, Top, Bot, Solid, Q) && Hit.ImpactNormal.Z > 0.55f)
    {
        OutZ = Hit.ImpactPoint.Z;
        return true;
    }
    return false;
}

void AFBSmugglerConvoy::BuildVisuals()
{
    if (bBuiltVisuals || !VisualRoot) return;
    bBuiltVisuals = true;

    // Clear any prior dynamic child parts when re-building on config change
    TArray<USceneComponent*> OldChildren;
    VisualRoot->GetChildrenComponents(true, OldChildren);
    for (USceneComponent* C : OldChildren)
        if (C) C->DestroyComponent();
    WheelPivots.Reset();
    ForeLantern = nullptr;
    RearLantern = nullptr;

    UStaticMesh* Cube = FB::Cube();
    UStaticMesh* Cyl = FB::Cylinder();
    if (!Cube || !Cyl) return;

    auto TownMat = [&](const TCHAR* AssetPath, const FLinearColor& FallbackCol, float Rough, float Metal) -> UMaterialInterface*
    {
        if (UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, AssetPath, nullptr, LOAD_NoWarn | LOAD_Quiet))
            return Loaded;
        return FB::MakeSurface(this, FallbackCol, 0.f, Rough, Metal);
    };

    UMaterialInterface* WoodMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Wood.M_TW_Wood"), FLinearColor(0.30f, 0.18f, 0.10f), 0.82f, 0.f);
    UMaterialInterface* DarkWoodMat = FB::MakeSurface(this, FLinearColor(0.16f, 0.10f, 0.06f), 0.f, 0.85f, 0.f);
    UMaterialInterface* IronMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Iron.M_TW_Iron"), FLinearColor(0.10f, 0.10f, 0.12f), 0.45f, 0.85f);
    UMaterialInterface* BrassMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Brass.M_TW_Brass"), FB::Brass, 0.34f, 0.86f);
    UMaterialInterface* ClothMat = FB::MakeSurface(this, BannerColor, 0.f, 0.88f, 0.f);
    UMaterialInterface* CanvasMat = FB::MakeSurface(this, FMath::Lerp(BannerColor, FLinearColor(0.76f, 0.68f, 0.54f), 0.52f), 0.f, 0.90f, 0.f);
    UMaterialInterface* GoldChestMat = FB::MakeSurface(this, FLinearColor(0.78f, 0.58f, 0.18f), 0.f, 0.30f, 0.92f);

    auto Part = [&](const FName& Name, const FVector& SizeCm, const FVector& OffsetCm, UMaterialInterface* Mat, UStaticMesh* Mesh = nullptr, const FRotator& Rot = FRotator::ZeroRotator) -> UStaticMeshComponent*
    {
        UStaticMeshComponent* C = FB::AddPart(this, VisualRoot, Name, SizeCm, OffsetCm, Mat, Mesh ? Mesh : Cube);
        if (C)
        {
            C->SetRelativeRotation(Rot);
            C->SetCastShadow(true);
        }
        return C;
    };

    const bool bCartel = (ConvoyKind == EFBConvoyKind::CartelConvoy);

    // ---- Heavy 1890s Wagon Frame & Axles --------------------------------------------------------
    Part(TEXT("Deck"), FVector(256.f, 138.f, 16.f), FVector(0.f, 0.f, 58.f), WoodMat);
    Part(TEXT("FrameL"), FVector(278.f, 14.f, 18.f), FVector(0.f, -66.f, 48.f), DarkWoodMat);
    Part(TEXT("FrameR"), FVector(278.f, 14.f, 18.f), FVector(0.f, 66.f, 48.f), DarkWoodMat);
    Part(TEXT("FrontBumper"), FVector(20.f, 152.f, 22.f), FVector(136.f, 0.f, 52.f), IronMat);
    Part(TEXT("RearBumper"), FVector(18.f, 150.f, 20.f), FVector(-134.f, 0.f, 52.f), IronMat);
    Part(TEXT("FrontShaftL"), FVector(78.f, 10.f, 10.f), FVector(168.f, -38.f, 52.f), DarkWoodMat);
    Part(TEXT("FrontShaftR"), FVector(78.f, 10.f, 10.f), FVector(168.f, 38.f, 52.f), DarkWoodMat);
    Part(TEXT("FrontCrossbar"), FVector(12.f, 94.f, 10.f), FVector(204.f, 0.f, 52.f), BrassMat);

    // Axles spanning Y = -78..+78
    Part(TEXT("FrontAxle"), FVector(12.f, 12.f, 164.f), FVector(84.f, 0.f, 42.f), IronMat, Cyl, FRotator(0.f, 0.f, 90.f));
    Part(TEXT("RearAxle"), FVector(12.f, 12.f, 164.f), FVector(-84.f, 0.f, 42.f), IronMat, Cyl, FRotator(0.f, 0.f, 90.f));

    // ---- Four Spoked Rotating Wagon Wheels ------------------------------------------------------
    static const FVector WheelOffsets[4] = {
        FVector(84.f, -80.f, 42.f),
        FVector(84.f,  80.f, 42.f),
        FVector(-84.f, -80.f, 42.f),
        FVector(-84.f,  80.f, 42.f)
    };
    for (int32 i = 0; i < 4; ++i)
    {
        USceneComponent* Pivot = NewObject<USceneComponent>(this, *FString::Printf(TEXT("WheelPivot_%d"), i));
        Pivot->SetupAttachment(VisualRoot);
        Pivot->SetRelativeLocation(WheelOffsets[i]);
        Pivot->SetMobility(EComponentMobility::Movable);
        Pivot->RegisterComponent();
        WheelPivots.Add(Pivot);

        // Tire & brass hub
        auto AddW = [&](const FName& WName, const FVector& Sz, const FVector& Off, UMaterialInterface* Mat, UStaticMesh* M, const FRotator& R)
        {
            UStaticMeshComponent* C = FB::AddPart(this, Pivot, WName, Sz, Off, Mat, M);
            if (C) { C->SetRelativeRotation(R); C->SetCastShadow(true); }
        };
        AddW(*FString::Printf(TEXT("Hub_%d"), i), FVector(22.f, 22.f, 18.f), FVector::ZeroVector, BrassMat, Cyl, FRotator(0.f, 0.f, 90.f));
        // 8 iron-shod rim segments + 4 wooden cross spokes so wheel rotation reads crisply in motion!
        for (int32 s = 0; s < 4; ++s)
        {
            const float Angle = s * 45.f;
            AddW(*FString::Printf(TEXT("Spoke_%d_%d"), i, s), FVector(78.f, 8.f, 8.f), FVector::ZeroVector, WoodMat, Cube, FRotator(Angle, 0.f, 0.f));
        }
        for (int32 r = 0; r < 8; ++r)
        {
            const float Rad = FMath::DegreesToRadians(r * 45.f);
            const FVector RimPos(FMath::Cos(Rad) * 39.f, 0.f, FMath::Sin(Rad) * 39.f);
            AddW(*FString::Printf(TEXT("Rim_%d_%d"), i, r), FVector(10.f, 13.f, 34.f), RimPos, IronMat, Cube, FRotator(-r * 45.f, 0.f, 0.f));
        }
    }

    // ---- Body Style: Cartel Armored Bullion Wain vs Smuggler Covered Caravan --------------------
    if (bCartel)
    {
        // Riveted iron-and-walnut armored bullion body with brass corner bands & skylight cupola
        Part(TEXT("HullL"), FVector(228.f, 12.f, 96.f), FVector(-10.f, -64.f, 114.f), IronMat);
        Part(TEXT("HullR"), FVector(228.f, 12.f, 96.f), FVector(-10.f, 64.f, 114.f), IronMat);
        Part(TEXT("HullBack"), FVector(12.f, 136.f, 96.f), FVector(-120.f, 0.f, 114.f), IronMat);
        Part(TEXT("HullFront"), FVector(12.f, 136.f, 96.f), FVector(100.f, 0.f, 114.f), IronMat);
        Part(TEXT("ArmorRoof"), FVector(238.f, 146.f, 14.f), FVector(-10.f, 0.f, 166.f), IronMat);
        // Brass rib straps & gilded bullion crest on sides
        for (float Bx : { -104.f, -10.f, 84.f })
        {
            Part(*FString::Printf(TEXT("BrassBandL_%.0f"), Bx + 200.f), FVector(12.f, 16.f, 102.f), FVector(Bx, -65.f, 114.f), BrassMat);
            Part(*FString::Printf(TEXT("BrassBandR_%.0f"), Bx + 200.f), FVector(12.f, 16.f, 102.f), FVector(Bx, 65.f, 114.f), BrassMat);
        }
        // Dyed cartel faction side cloth trim + gilded bullion chest strapped on top
        Part(TEXT("CartelStripeL"), FVector(184.f, 4.f, 28.f), FVector(-10.f, -72.f, 120.f), ClothMat);
        Part(TEXT("CartelStripeR"), FVector(184.f, 4.f, 28.f), FVector(-10.f, 72.f, 120.f), ClothMat);
        Part(TEXT("BullionChest"), FVector(86.f, 58.f, 42.f), FVector(-18.f, 0.f, 194.f), GoldChestMat);
        Part(TEXT("ChestStrap1"), FVector(10.f, 62.f, 44.f), FVector(-44.f, 0.f, 194.f), IronMat);
        Part(TEXT("ChestStrap2"), FVector(10.f, 62.f, 44.f), FVector(8.f, 0.f, 194.f), IronMat);
        // Compact brass steam-boiler chimney at front-right corner
        Part(TEXT("BrassStack"), FVector(20.f, 20.f, 74.f), FVector(78.f, 44.f, 204.f), BrassMat, Cyl);
        Part(TEXT("StackCap"), FVector(28.f, 28.f, 10.f), FVector(78.f, 44.f, 242.f), IronMat, Cyl);
        // Driver's bench at front
        Part(TEXT("DriverBench"), FVector(34.f, 118.f, 18.f), FVector(116.f, 0.f, 88.f), WoodMat);
    }
    else
    {
        // Smuggler Caravan: slatted timber sides, stacked silk/tea/spice crates, arched woven canopy
        Part(TEXT("SideWallL"), FVector(236.f, 10.f, 44.f), FVector(-6.f, -64.f, 88.f), WoodMat);
        Part(TEXT("SideWallR"), FVector(236.f, 10.f, 44.f), FVector(-6.f, 64.f, 88.f), WoodMat);
        Part(TEXT("Tailgate"), FVector(10.f, 134.f, 44.f), FVector(-122.f, 0.f, 88.f), WoodMat);
        Part(TEXT("FrontBoard"), FVector(10.f, 134.f, 54.f), FVector(112.f, 0.f, 93.f), WoodMat);
        // Contraband cargo crates & brass coils visible inside the wagon bed
        Part(TEXT("CargoCrate1"), FVector(68.f, 52.f, 52.f), FVector(-58.f, -26.f, 92.f), DarkWoodMat);
        Part(TEXT("CargoCrate2"), FVector(62.f, 48.f, 46.f), FVector(-48.f, 28.f, 89.f), WoodMat);
        Part(TEXT("SilkBale"), FVector(74.f, 56.f, 44.f), FVector(28.f, -22.f, 88.f), ClothMat);
        Part(TEXT("CopperCoil"), FVector(38.f, 38.f, 54.f), FVector(36.f, 30.f, 93.f), BrassMat, Cyl);
        // Arched canvas wagon bows & dyed cloth canopy
        for (float Ax : { -104.f, -34.f, 34.f, 98.f })
        {
            Part(*FString::Printf(TEXT("BowL_%.0f"), Ax + 200.f), FVector(8.f, 8.f, 84.f), FVector(Ax, -64.f, 142.f), IronMat);
            Part(*FString::Printf(TEXT("BowR_%.0f"), Ax + 200.f), FVector(8.f, 8.f, 84.f), FVector(Ax, 64.f, 142.f), IronMat);
        }
        Part(TEXT("CanopyTop"), FVector(216.f, 118.f, 12.f), FVector(-4.f, 0.f, 186.f), CanvasMat);
        Part(TEXT("CanopySideL"), FVector(216.f, 10.f, 58.f), FVector(-4.f, -64.f, 160.f), CanvasMat, Cube, FRotator(0.f, 0.f, 14.f));
        Part(TEXT("CanopySideR"), FVector(216.f, 10.f, 58.f), FVector(-4.f, 64.f, 160.f), CanvasMat, Cube, FRotator(0.f, 0.f, -14.f));
        Part(TEXT("TrimBandL"), FVector(218.f, 4.f, 14.f), FVector(-4.f, -68.f, 134.f), ClothMat);
        Part(TEXT("TrimBandR"), FVector(218.f, 4.f, 14.f), FVector(-4.f, 68.f, 134.f), ClothMat);
    }

    // ---- Tall Brass Faction Pennant Mast (readable across the bridge!) --------------------------
    Part(TEXT("BannerPole"), FVector(7.f, 7.f, 178.f), FVector(-118.f, -64.f, 224.f), BrassMat, Cyl);
    Part(TEXT("BannerFinial"), FVector(16.f, 16.f, 16.f), FVector(-118.f, -64.f, 316.f), GoldChestMat, FB::Sphere());
    Part(TEXT("BannerFlag"), FVector(92.f, 4.f, 46.f), FVector(-162.f, -64.f, 286.f), ClothMat);
    Part(TEXT("BannerTrim"), FVector(92.f, 5.f, 7.f), FVector(-162.f, -64.f, 264.f), GoldChestMat);

    // ---- Authentic Hanging Warm Brass Coach Lanterns (real firelight, zero neon!) ---------------
    UStaticMesh* LanternMesh = FBArt::Mesh(TEXT("SM_FB_Lantern"));
    auto AddLantern = [&](const FName& Name, const FVector& Offset) -> UPointLightComponent*
    {
        if (LanternMesh)
        {
            UStaticMeshComponent* LMesh = FBArt::Attach(this, VisualRoot, TEXT("SM_FB_Lantern"), Offset, FRotator::ZeroRotator, FVector(0.65f));
            if (LMesh) LMesh->SetCastShadow(false);
        }
        else
        {
            Part(Name, FVector(16.f, 16.f, 24.f), Offset, BrassMat);
        }
        UPointLightComponent* PL = NewObject<UPointLightComponent>(this, *FString::Printf(TEXT("%s_Light"), *Name.ToString()));
        PL->SetupAttachment(VisualRoot);
        PL->SetRelativeLocation(Offset + FVector(0.f, 0.f, -6.f));
        PL->SetMobility(EComponentMobility::Movable);
        PL->SetAttenuationRadius(760.f);
        PL->SetIntensity(2800.f);
        PL->SetLightColor(FLinearColor(1.0f, 0.68f, 0.28f));
        PL->SetCastShadows(false);
        PL->RegisterComponent();
        return PL;
    };
    ForeLantern = AddLantern(TEXT("ForeLantern"), FVector(126.f, -54.f, 134.f));
    RearLantern = AddLantern(TEXT("RearLantern"), FVector(-128.f, 54.f, 134.f));
}

void AFBSmugglerConvoy::UpdateLanternState()
{
    const FLinearColor Col = bIntercepted ? FLinearColor(0.85f, 0.26f, 0.08f)
        : bTruce ? FLinearColor(1.0f, 0.84f, 0.40f)
        : FLinearColor(1.0f, 0.64f, 0.24f);
    const float Power = bIntercepted ? 1200.f : bTruce ? 3800.f : 2800.f;
    if (ForeLantern) { ForeLantern->SetLightColor(Col); ForeLantern->SetIntensity(Power); }
    if (RearLantern) { RearLantern->SetLightColor(Col); RearLantern->SetIntensity(Power * 0.85f); }
}

void AFBSmugglerConvoy::SpawnEscorts()
{
    if (!HasAuthority() || !GetWorld()) return;
    const FVector Base = GetActorLocation();
    const FVector Right = GetActorRightVector();
    const FVector Fwd = GetActorForwardVector();
    const FVector Offsets[2] = { -Fwd * 180.f + Right * 115.f, -Fwd * 195.f - Right * 115.f };

    for (int32 i = 0; i < 2; ++i)
    {
        FVector Pos = Base + Offsets[i];
        float Gz = Pos.Z;
        if (SampleGround(Pos, Gz)) Pos.Z = Gz + 96.f;
        else Pos.Z += 96.f;

        FActorSpawnParameters Args;
        Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
        AHollow* Guard = GetWorld()->SpawnActor<AHollow>(AHollow::StaticClass(), Pos, GetActorRotation(), Args);
        if (!Guard) continue;
        if (i == 1) Guard->Arm(EFBKit::Rifle);
        Guard->SetFaction(Faction);
        Guard->Skill = 1;
        Guard->Aggression = 0.85f;
        Guard->Alert();
        Escorts.Add(Guard);
    }
}

void AFBSmugglerConvoy::SetSafePassageTruce(bool bEnabled)
{
    if (!HasAuthority()) return;
    bTruce = bEnabled;
    for (TWeakObjectPtr<AHollow>& E : Escorts)
        if (E.IsValid() && E->IsAlive()) E->bHoldFire = bEnabled;
    UpdateLanternState();
    ForceNetUpdate();
}

void AFBSmugglerConvoy::SetMarshalBounty(bool bEnabled)
{
    if (!HasAuthority()) return;
    bMarshalBounty = bEnabled;
    ForceNetUpdate();
}

void AFBSmugglerConvoy::Tick(float Dt)
{
    Super::Tick(Dt);

    if (bIntercepted)
    {
        WreckAge += Dt;
        // Gently tilt the cracked wagon hull & puff smoldering smoke while wrecked
        if (ChassisRoot)
        {
            const float Tilt = FMath::Min(1.f, WreckAge * 3.5f);
            ChassisRoot->SetRelativeRotation(FRotator(Tilt * -6.f, 0.f, Tilt * 11.f));
        }
        DustTimer -= Dt;
        if (DustTimer <= 0.f && WreckAge < 4.5f)
        {
            DustTimer = 0.45f;
            AFBFx::Spawn(GetWorld(), GetActorLocation() + FVector(0.f, 0.f, 145.f), FRotator::ZeroRotator,
                FVector(16.f), FLinearColor(0.28f, 0.24f, 0.20f), 0.1f, 1.1f, 0.f, 0.f, FVector(0.f, 0.f, 95.f), -15.f, true);
        }
        if (HasAuthority() && WreckAge > 6.5f) Destroy();
        return;
    }

    if (HasAuthority() && !bCompleted && Route.Num() >= 2)
    {
        if (WaypointIndex >= Route.Num())
        {
            bCompleted = true;
            FBWorldDrama::RecordConvoyOutcome(FactionName, QuarterKey, false, false, bTruce);
            // If player honored Safe Passage truce, award the final crossing bonus!
            if (bTruce)
            {
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                {
                    if (It->bDead) continue;
                    It->Sparks = FMath::Min(It->MaxSparks, It->Sparks + 25);
                    if (APlayerController* PC = Cast<APlayerController>(It->GetController()))
                        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                            Hud->Say(FString::Printf(TEXT("%s: Convoy cleared %s — truce honored (+25 Sparks)."), *FactionName.ToUpper(), *RouteName), 4.5f, FBUI::Gold);
                }
            }
            else
            {
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                {
                    if (APlayerController* PC = Cast<APlayerController>(It->GetController()))
                        if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
                            Hud->Say(FString::Printf(TEXT("ASHGATE WIRE: %s convoy slipped across %s!"), *FactionName, *RouteName), 4.f, FBUI::BrassBright);
                }
            }
            for (TWeakObjectPtr<AHollow>& E : Escorts)
                if (E.IsValid() && E->IsAlive() && bTruce) E->Destroy();
            Destroy();
            return;
        }

        const FVector Cur = GetActorLocation();
        const FVector Target = Route[WaypointIndex];
        FVector Delta2D = Target - Cur;
        Delta2D.Z = 0.f;
        const float DistToWp = Delta2D.Size();
        const float StepDist = RollSpeed * Dt;

        FVector NextPos = Cur;
        if (DistToWp <= StepDist + 24.f)
        {
            NextPos.X = Target.X;
            NextPos.Y = Target.Y;
            DistanceTraveled += DistToWp;
            ++WaypointIndex;
        }
        else
        {
            const FVector Dir = Delta2D / DistToWp;
            NextPos += Dir * StepDist;
            DistanceTraveled += StepDist;
        }

        // Hug bridge arches and street elevations smoothly via center + fore/aft ground traces
        float CenterZ = NextPos.Z;
        if (SampleGround(NextPos, CenterZ))
        {
            SmoothedZ = bHasGroundZ ? FMath::FInterpTo(SmoothedZ, CenterZ, Dt, 10.f) : CenterZ;
            bHasGroundZ = true;
        }
        NextPos.Z = SmoothedZ;

        const FVector TravelDir = (Target - Cur).GetSafeNormal2D();
        float TargetYaw = GetActorRotation().Yaw;
        if (!TravelDir.IsNearlyZero())
            TargetYaw = FMath::RInterpTo(FRotator(0.f, TargetYaw, 0.f), TravelDir.Rotation(), Dt, 4.2f).Yaw;

        float TargetPitch = 0.f;
        const FVector Fwd = FRotator(0.f, TargetYaw, 0.f).Vector();
        float ForeZ = SmoothedZ, AftZ = SmoothedZ;
        if (SampleGround(NextPos + Fwd * 95.f, ForeZ) && SampleGround(NextPos - Fwd * 95.f, AftZ))
            TargetPitch = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(ForeZ - AftZ, 190.f)), -22.f, 22.f);
        SmoothedPitch = FMath::FInterpTo(SmoothedPitch, TargetPitch, Dt, 7.f);

        SetActorLocationAndRotation(NextPos, FRotator(SmoothedPitch, TargetYaw, 0.f));
    }

    // Visual wheel spin, gentle cobblestone rock, and wheel dust on both host and clients
    const FVector NowPos = GetActorLocation();
    const float Moved = FVector::Dist2D(NowPos, LastPos);
    LastPos = NowPos;
    if (Moved > 0.1f)
    {
        const float WheelDeg = FMath::RadiansToDegrees(Moved / 42.f);
        for (USceneComponent* W : WheelPivots)
            if (W) W->AddLocalRotation(FRotator(-WheelDeg, 0.f, 0.f));

        RollPhase += Dt * 6.5f;
        if (ChassisRoot)
            ChassisRoot->SetRelativeRotation(FRotator(0.f, 0.f, FMath::Sin(RollPhase) * 1.15f));

        DustTimer -= Dt;
        if (DustTimer <= 0.f)
        {
            DustTimer = 0.28f;
            const FVector RearDust = NowPos - GetActorForwardVector() * 110.f + FVector(0.f, FMath::FRandRange(-55.f, 55.f), 14.f);
            AFBFx::Spawn(GetWorld(), RearDust, FRotator::ZeroRotator, FVector(9.f),
                FLinearColor(0.46f, 0.40f, 0.32f), 0.04f, 0.55f, 0.f, 0.f, FVector(0.f, 0.f, 28.f), -10.f, true);
        }
    }
}

bool AFBSmugglerConvoy::TakeConvoyDamage(float Amount, const FVector& HitAt, AFirebirdCharacter* By)
{
    if (!HasAuthority() || bIntercepted || bCompleted || Amount <= 0.f) return false;

    const bool bWasTruce = bTruce;
    if (bWasTruce)
    {
        // Betrayed a Safe Passage deal! Escorts immediately open fire!
        bTruce = false;
        for (TWeakObjectPtr<AHollow>& E : Escorts)
            if (E.IsValid() && E->IsAlive()) { E->bHoldFire = false; E->Alert(); }
        UpdateLanternState();
    }

    Hp = FMath::Max(0.f, Hp - Amount);
    Multi_HitFx(HitAt);

    if (Hp > 0.f)
    {
        ForceNetUpdate();
        return false;
    }

    // Convoy cracked open!
    bIntercepted = true;
    WreckAge = 0.f;
    if (HitHull) HitHull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    UpdateLanternState();
    Multi_CrackFx(GetActorLocation() + FVector(0.f, 0.f, 110.f), bWasTruce);
    SpawnContrabandDrop();

    // Reward players with Sparks & Health (extra generous if Marshal's Bounty was active!)
    const int32 SparkGain = bMarshalBounty ? 50 : 30;
    const float HealGain = bMarshalBounty ? 35.f : 22.f;
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        if (It->bDead) continue;
        It->Sparks = FMath::Min(It->MaxSparks, It->Sparks + SparkGain);
        It->Health = FMath::Min(It->MaxHealth, It->Health + HealGain);
        if (APlayerController* PC = Cast<APlayerController>(It->GetController()))
        {
            if (AFirebirdHUD* Hud = Cast<AFirebirdHUD>(PC->GetHUD()))
            {
                const FString Msg = bWasTruce
                    ? FString::Printf(TEXT("BETRAYAL! %s CONVOY SMASHED — BLOOD GRUDGE SPIKED  •  CONTRABAND ON %s"), *FactionName.ToUpper(), *RouteName)
                    : FString::Printf(TEXT("CONVOY INTERCEPTED! %s LOOTED (+%d SPARKS) — CONTRABAND DROPPED ON %s"), *CargoLabel, SparkGain, *RouteName);
                Hud->Say(Msg, 5.5f, bWasTruce ? FBUI::Blood : FBUI::Gold);
            }
        }
    }

    FBWorldDrama::RecordConvoyOutcome(FactionName, QuarterKey, true, bWasTruce, false);
    ForceNetUpdate();
    return true;
}

void AFBSmugglerConvoy::SpawnContrabandDrop()
{
    if (!HasAuthority() || !GetWorld()) return;
    FVector DropAt = GetActorLocation() + FVector(0.f, 0.f, 22.f);
    float Gz = DropAt.Z;
    if (SampleGround(DropAt, Gz)) DropAt.Z = Gz + 8.f;

    FActorSpawnParameters Args;
    Args.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    if (AFBWeaponPickup* Pickup = GetWorld()->SpawnActor<AFBWeaponPickup>(AFBWeaponPickup::StaticClass(), DropAt, FRotator::ZeroRotator, Args))
    {
        static const uint8 Pool[] = {
            uint8(EFBWeapon::CoachGun),
            uint8(EFBWeapon::Repeater),
            uint8(EFBWeapon::CoilCarbine),
            uint8(EFBWeapon::LongRifle),
            uint8(EFBWeapon::SunLance)
        };
        const uint8 PickKind = Pool[FMath::RandRange(0, UE_ARRAY_COUNT(Pool) - 1)];
        const uint8 PickRarity = (ConvoyKind == EFBConvoyKind::CartelConvoy || bMarshalBounty) ? 3 : 2;
        Pickup->Fill(PickKind, PickRarity);
        UE_LOG(LogFirebird, Display, TEXT("FB_CONVOY contraband_drop kind=%s rarity=%d at=(%.0f,%.0f,%.0f)"),
            FBWeapons::Get(PickKind).Id, PickRarity, DropAt.X, DropAt.Y, DropAt.Z);
    }
}

void AFBSmugglerConvoy::Multi_HitFx_Implementation(FVector_NetQuantize At)
{
    const FVector Pos = At;
    AFBFx::Burst(GetWorld(), Pos, 6, ConvoyKind == EFBConvoyKind::CartelConvoy ? FB::Amber : FLinearColor(0.46f, 0.28f, 0.14f), 380.f, 0.30f, 2.8f, 760.f, ConvoyKind == EFBConvoyKind::CartelConvoy ? 10.f : 0.f);
    FB::Sound(this, TEXT("spark_hit_wall"), Pos, 0.82f, ConvoyKind == EFBConvoyKind::CartelConvoy ? 1.35f : 0.78f);
}

void AFBSmugglerConvoy::Multi_CrackFx_Implementation(FVector_NetQuantize At, bool bBetrayed)
{
    const FVector Pos = At;
    AFBFx::Burst(GetWorld(), Pos, 22, FLinearColor(0.44f, 0.28f, 0.14f), 620.f, 0.62f, 4.8f, 880.f, 0.f);
    AFBFx::Burst(GetWorld(), Pos, 16, FB::Amber, 520.f, 0.55f, 4.0f, 480.f, 14.f);
    FB::Sound(this, TEXT("hollow_break"), Pos, 1.0f, 0.76f);
    FB::Sound2D(this, TEXT("release"), 0.85f, bBetrayed ? 0.78f : 1.12f);
}
