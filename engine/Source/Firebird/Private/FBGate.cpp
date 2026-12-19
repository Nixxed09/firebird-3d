#include "FBGate.h"
#include "FBAshgateWorld.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

AFBGate::AFBGate()
{
    bReplicates = true;
    bAlwaysRelevant = true;
    PrimaryActorTick.bCanEverTick = false;

    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    VisualRoot = CreateDefaultSubobject<USceneComponent>(TEXT("VisualRoot"));
    VisualRoot->SetupAttachment(RootComponent);

    Blocker = CreateDefaultSubobject<UBoxComponent>(TEXT("Blocker"));
    Blocker->SetupAttachment(RootComponent);
    Blocker->SetCollisionProfileName(TEXT("BlockAll"));
    Blocker->SetCanEverAffectNavigation(true);
}

void AFBGate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AFBGate, bShut);
}

void AFBGate::BeginPlay()
{
    Super::BeginPlay();
    BuildVisuals();
    ApplyState(false);
}

void AFBGate::BuildVisuals()
{
    if (bBuiltVisuals) return;
    bBuiltVisuals = true;

    const float HalfW = FMath::Max(60.f, GateWidth * 0.5f);
    const float H = FMath::Max(80.f, GateHeight);

    if (Blocker)
    {
        Blocker->SetBoxExtent(FVector(24.f, HalfW, H * 0.5f));
        Blocker->SetRelativeLocation(FVector(0.f, 0.f, H * 0.5f));
    }

    UStaticMesh* Cube = FB::Cube();
    if (!Cube || !VisualRoot) return;

    auto TownMat = [&](const TCHAR* AssetPath, const FLinearColor& FallbackCol, float Rough, float Metal) -> UMaterialInterface*
    {
        if (UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, AssetPath, nullptr, LOAD_NoWarn | LOAD_Quiet))
            return Loaded;
        return FB::MakeSurface(this, FallbackCol, 0.f, Rough, Metal);
    };
    UMaterialInterface* IronMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Iron.M_TW_Iron"), FLinearColor(0.11f, 0.11f, 0.12f), 0.48f, 0.85f);
    UMaterialInterface* WoodMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Wood.M_TW_Wood"), FLinearColor(0.32f, 0.19f, 0.10f), 0.84f, 0.f);
    UMaterialInterface* BrassMat = TownMat(TEXT("/Game/Firebird/Materials/Town/M_TW_Brass.M_TW_Brass"), FB::Brass, 0.36f, 0.82f);

    auto AddBeam = [&](const FName& Name, const FVector& SizeCm, const FVector& OffsetCm, UMaterialInterface* Mat)
    {
        UStaticMeshComponent* C = FB::AddPart(this, VisualRoot, Name, SizeCm, OffsetCm, Mat, Cube);
        if (C) C->SetCastShadow(true);
    };

    if (Style == FName(TEXT("barricade")))
    {
        // Slatted timber barricade with head-height peek gap (130..175 cm) so you see the city beyond
        AddBeam(TEXT("LowerPlanks"), FVector(34.f, GateWidth, 125.f), FVector(0.f, 0.f, 62.5f), WoodMat);
        AddBeam(TEXT("UpperBeam"), FVector(28.f, GateWidth, 55.f), FVector(0.f, 0.f, FMath::Min(H - 30.f, 205.f)), WoodMat);
        AddBeam(TEXT("PostL"), FVector(38.f, 26.f, H), FVector(0.f, -HalfW + 16.f, H * 0.5f), IronMat);
        AddBeam(TEXT("PostR"), FVector(38.f, 26.f, H), FVector(0.f, HalfW - 16.f, H * 0.5f), IronMat);
    }
    else
    {
        // Ornate 1870s wrought-iron portcullis bars + low timber sill + brass cross-rail (see-through!)
        AddBeam(TEXT("Sill"), FVector(36.f, GateWidth, 46.f), FVector(0.f, 0.f, 23.f), WoodMat);
        AddBeam(TEXT("MidRail"), FVector(24.f, GateWidth, 18.f), FVector(0.f, 0.f, H * 0.52f), BrassMat);
        AddBeam(TEXT("TopRail"), FVector(28.f, GateWidth, 24.f), FVector(0.f, 0.f, H - 12.f), IronMat);
        const int32 Bars = FMath::Clamp(FMath::RoundToInt(GateWidth / 72.f), 3, 18);
        for (int32 i = 0; i <= Bars; ++i)
        {
            const float Y = FMath::Lerp(-HalfW + 18.f, HalfW - 18.f, static_cast<float>(i) / static_cast<float>(Bars));
            AddBeam(*FString::Printf(TEXT("Bar_%d"), i), FVector(16.f, 14.f, H - 46.f), FVector(0.f, Y, 46.f + (H - 46.f) * 0.5f), IronMat);
        }
    }
}

void AFBGate::SetShut(bool bNewShut, bool bPlayFx)
{
    if (bShut == bNewShut && bBuiltVisuals) return;
    bShut = bNewShut;
    ApplyState(bPlayFx);
    if (HasAuthority()) ForceNetUpdate();
}

bool AFBGate::TakeBreachDamage(float Amount, const FVector& HitAt, AActor* By)
{
    if (!HasAuthority() || !bShut || !bBreachable || Amount <= 0.f) return false;
    BreachHp -= Amount;
    AFBFx::Burst(GetWorld(), HitAt, 7, FLinearColor(0.45f, 0.28f, 0.14f), 360.f, 0.35f, 3.2f, 760.f, 0.f);
    if (BreachHp > 0.f)
    {
        FB::Sound(this, TEXT("spark_hit_wall"), HitAt, 0.85f, 0.72f);
        return false;
    }
    // Smashed open! Record persistent player mark so this shortcut stays open for the match.
    SetShut(false, false);
    const FVector Mid = GetActorLocation() + FVector(0.f, 0.f, GateHeight * 0.5f);
    AFBFx::Burst(GetWorld(), Mid, 18, FLinearColor(0.42f, 0.26f, 0.12f), 580.f, 0.55f, 4.5f, 880.f, 0.f);
    AFBFx::Burst(GetWorld(), Mid, 8, FB::Amber, 380.f, 0.30f, 3.0f, 420.f, 12.f);
    FB::Sound(this, TEXT("hollow_break"), Mid, 1.0f, 0.72f);
    if (AFBAshgateWorld* W = AFBAshgateWorld::Get(GetWorld()))
        W->RecordBreachedGate(GateId);
    UE_LOG(LogFirebird, Display, TEXT("FB_MARK gate_breached id=%s"), *GateId.ToString());
    return true;
}

void AFBGate::OnRep_Shut()
{
    ApplyState(true);
}

void AFBGate::ApplyState(bool bPlayFx)
{
    if (VisualRoot) VisualRoot->SetVisibility(bShut, true);
    if (Blocker) Blocker->SetCollisionEnabled(bShut ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    if (bPlayFx && GetWorld())
    {
        const FVector Mid = GetActorLocation() + FVector(0.f, 0.f, GateHeight * 0.5f);
        FB::Sound(this, bShut ? TEXT("caster_close") : TEXT("caster_open"), Mid, 0.9f, bShut ? 0.55f : 0.64f);
        AFBFx::Burst(GetWorld(), Mid, 8, FB::Limestone, 320.f, 0.4f, 3.5f, 420.f, 0.f);
    }
}
