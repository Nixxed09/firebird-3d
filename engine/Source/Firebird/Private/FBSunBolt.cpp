#include "FBSunBolt.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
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
    Mesh->SetWorldScale3D(FVector(.42f, .13f, .13f));
    RootComponent = Mesh;
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
    Light->SetupAttachment(Mesh);
    Light->SetUsingAbsoluteScale(true);
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(45.f);
    Light->SetAttenuationRadius(700.f);
    Light->SetCastShadows(false);
    Light->SetVolumetricScatteringIntensity(.4f);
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
    Mesh->SetStaticMesh(FB::Sphere());
    Mesh->SetMaterial(0, FB::MakeGlow(this, C, 14.f));
    Light->SetLightColor(C);
    SetActorRotation(FVector(Velocity).Rotation());
}

void AFBSunBolt::Multi_Burst_Implementation(FVector_NetQuantize At)
{
    bDone = true;
    SetActorHiddenInGame(true);
    const FFBWeaponDef& D = FBWeapons::Get(Gun.Kind);
    AFBFx::Spawn(GetWorld(), At, FRotator::ZeroRotator, FVector(D.BlastRadius * .32f), D.Tracer, 16.f, .14f, 240.f, 1400.f, FVector::ZeroVector, 0.f, true);
    AFBFx::Resonance(GetWorld(), At, D.Tracer, D.BlastRadius * .8f, .38f);
    AFBFx::Resonance(GetWorld(), At, D.Tracer, D.BlastRadius * .55f, .3f, FRotator(80, 30, 0));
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
    if (Age > .05f && (TrailT -= Dt) <= 0.f)   // not in the shooter's face
    {
        TrailT = .022f;
        AFBFx::Spawn(GetWorld(), From + FMath::VRand() * 4.f, FRotator::ZeroRotator, FVector(9.f), FBWeapons::Get(Gun.Kind).Tracer, 9.f, .3f, 0.f, 0.f, FMath::VRand() * 30.f + FVector(0, 0, 30), 0.f, true);
    }
}
