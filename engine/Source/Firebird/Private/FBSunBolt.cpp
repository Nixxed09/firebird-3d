#include "FBSunBolt.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

AFBSunBolt::AFBSunBolt()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    bAlwaysRelevant = true;
    SetReplicateMovement(false);
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetCastShadow(false);
    Mesh->SetMobility(EComponentMobility::Movable);
    RootComponent = Mesh;
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
    Light->SetupAttachment(Mesh);
    Light->SetUsingAbsoluteScale(true);
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(14.f);
    Light->SetAttenuationRadius(700.f);
    Light->SetCastShadows(false);
    Light->SetVolumetricScatteringIntensity(0.f);
}

void AFBSunBolt::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(AFBSunBolt, Velocity, COND_InitialOnly);
    DOREPLIFETIME_CONDITION(AFBSunBolt, Gun, COND_InitialOnly);
}

AFBSunBolt* AFBSunBolt::Launch(AFirebirdCharacter* By, const FVector& From, const FVector& Dir, const FFBHeld& Gun)
{
    const FTransform At(Dir.Rotation(), From);
    AFBSunBolt* B = By->GetWorld()->SpawnActorDeferred<AFBSunBolt>(StaticClass(), At, By, By, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!B) return nullptr;
    B->Shooter = By;
    B->Gun = Gun;
    B->Velocity = Dir * FBWeapons::Get(Gun.Kind).BoltSpeed;
    B->FinishSpawning(At);
    return B;
}

void AFBSunBolt::BeginPlay()
{
    Super::BeginPlay();
    const FLinearColor C = FBWeapons::Get(Gun.Kind).Tracer;
    Light->SetLightColor(C);
    SetActorRotation(FVector(Velocity).Rotation());
    if (GetNetMode() == NM_DedicatedServer) return;
    // The unscaled root follows the original sphere sweep. All fittings
    // are visual only, with the nose at the sweep centre and exhaust aft.
    auto* Brass = FB::MakeSurface(this, FB::Brass, .16f, .32f, .85f);
    auto* Iron = FB::MakeSurface(this, FLinearColor(.06f,.045f,.03f), .03f, .45f, .65f);
    auto* Fire = FB::MakeGlow(this, C, 7.f);
    auto Part = [&](FName Name, FVector Size, FVector At, UMaterialInterface* Mat,
                    UStaticMesh* Shape, FRotator Rot = FRotator::ZeroRotator)
    {
        auto* Piece = FB::AddPart(this, Mesh, Name, Size, At, Mat, Shape);
        Piece->SetCastShadow(false);
        Piece->SetRelativeRotation(Rot);
    };
    Part(TEXT("Casing"), {12,12,30}, {-23,0,0}, Brass, FB::Cylinder(), FRotator(90,0,0));
    Part(TEXT("Nose"), {22,12,12}, {-10,0,0}, Iron, FB::Sphere());
    Part(TEXT("Fuse"), {13,13,3}, {-10,0,0}, Fire, FB::Cylinder(), FRotator(90,0,0));
    Part(TEXT("Nozzle"), {14,14,6}, {-37,0,0}, Iron, FB::Cylinder(), FRotator(90,0,0));
    Part(TEXT("Plume"), {32,9,9}, {-53,0,0}, Fire, FB::Sphere());
    for (int32 I = 0; I < 4; ++I)
    {
        const FRotator Roll(0,0,I*90.f);
        Part(FName(*FString::Printf(TEXT("Vane%d"), I)), {15,2,10},
            Roll.RotateVector(FVector(-33,0,9)), Iron, FB::Cube(), Roll);
    }
    Light->SetRelativeLocation(FVector(-43,0,0));
}

void AFBSunBolt::Multi_Burst_Implementation(FVector_NetQuantize At)
{
    bDone = true;
    SetActorHiddenInGame(true);
    const FFBWeaponDef& D = FBWeapons::Get(Gun.Kind);
    AFBFx::Spawn(GetWorld(), At, FRotator::ZeroRotator, FVector(D.BlastRadius * .32f), D.Tracer, 16.f, .14f, 240.f, 1400.f, FVector::ZeroVector, 0.f, true);
    AFBFx::Burst(GetWorld(), At, 16, D.Tracer, 780.f, .5f, 6.f, 500.f, 12.f);
    AFBFx::Burst(GetWorld(), At, 8, FB::Limestone, 520.f, .7f, 5.f, 980.f, 0.f);
    FB::Sound(this, TEXT("hollow_break"), At, 1.f, .55f);
    FB::Sound(this, TEXT("spark_fire"), At, .8f, .45f);
}

void AFBSunBolt::Tick(float Dt)
{
    Super::Tick(Dt);
    if (bDone) return;
    Age += Dt;
    const FVector V = Velocity;
    const FVector From = GetActorLocation();
    FVector To = From + V * Dt;
    if (HasAuthority())
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(SunBolt), false, this);
        const auto* Hall = AFBHall::Get(GetWorld());
        const bool bDuel = Hall && Hall->DuelLive();
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            if (!bDuel || *It == Shooter.Get() || It->bDead) Q.AddIgnoredActor(*It);   // it passes through your own team
        FCollisionObjectQueryParams Solid;
        Solid.AddObjectTypesToQuery(ECC_WorldStatic);
        Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
        FHitResult Hit, Body;
        bool bHit = GetWorld()->SweepSingleByObjectType(Hit, From, To, FQuat::Identity, Solid, FCollisionShape::MakeSphere(5.f), Q);
        if (bHit) To = Hit.Location;
        if (AHollow::TraceBodies(GetWorld(), From, To, 12.f, Body)) { bHit = true; To = Body.ImpactPoint; }
        if (bDuel && GetWorld()->SweepSingleByObjectType(Body, From, To, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(12.f), Q)
            && Cast<AFirebirdCharacter>(Body.GetActor())) { bHit = true; To = Body.ImpactPoint; }
        if (bHit || Age > 5.f)
        {
            // a hand's width back along the flight, so the burst is not inside what it hit
            const FVector At = To - V.GetSafeNormal() * 18.f;
            Multi_Burst(At);
            bDone = true;
            if (Shooter.IsValid()) Shooter->BlastAt(At, FBWeapons::Get(Gun.Kind), Gun.Rarity);
            SetLifeSpan(.5f);   // long enough for the burst to reach every computer
            return;
        }
    }
    SetActorLocation(To);
    if (GetNetMode() != NM_DedicatedServer && Age > .05f && (TrailT -= Dt) <= 0.f)
    {
        TrailT = .022f;
        const FVector Tail = To - V.GetSafeNormal() * 65.f;
        AFBFx::Spawn(GetWorld(), Tail, V.Rotation(), FVector(74,5,5), FBWeapons::Get(Gun.Kind).Tracer, 4.f, .13f, 0.f, 0.f, FVector(0,0,18), 0.f, true);
    }
}
