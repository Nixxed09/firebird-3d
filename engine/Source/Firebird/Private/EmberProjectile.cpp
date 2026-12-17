#include "EmberProjectile.h"
#include "Firebird.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "FirebirdCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

AEmberProjectile::AEmberProjectile()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    SetReplicateMovement(false);
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetCastShadow(false);
    Mesh->SetMobility(EComponentMobility::Movable);
    Mesh->SetWorldScale3D(FVector(0.24f));
    RootComponent = Mesh;
    Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
    Light->SetupAttachment(Mesh);
    Light->SetUsingAbsoluteScale(true);
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(24.f);
    Light->SetAttenuationRadius(450.f);
    Light->SetLightColor(FLinearColor(1.f, .42f, .13f));
    Light->SetCastShadows(false);
    Light->SetVolumetricScatteringIntensity(0.1f);
}

void AEmberProjectile::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(AEmberProjectile, Velocity, COND_InitialOnly);
    DOREPLIFETIME_CONDITION(AEmberProjectile, bBullet, COND_InitialOnly);
}

AEmberProjectile* AEmberProjectile::Launch(UWorld* World, const FVector& From, const FVector& InVelocity, AActor* InThrower, float InDamage, bool bInBullet)
{
    FActorSpawnParameters P;
    P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    P.bDeferConstruction = true;
    AEmberProjectile* E = World->SpawnActor<AEmberProjectile>(AEmberProjectile::StaticClass(), From, InVelocity.Rotation(), P);
    if (!E) return nullptr;
    E->Velocity = InVelocity;
    E->Thrower = InThrower;
    E->Damage = InDamage;
    E->bBullet = bInBullet;
    E->FinishSpawning(FTransform(InVelocity.Rotation(), From));
    return E;
}

void AEmberProjectile::BeginPlay()
{
    Super::BeginPlay();
    Mesh->SetStaticMesh(FB::Sphere());
    if (bBullet)
    {
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .74f, .38f), 14.f));
        Mesh->SetWorldScale3D(FVector(.85f, .022f, .022f));
        FB::Sound(this, TEXT("caster_close"), GetActorLocation(), 1.1f, .62f);
        FB::Sound(this, TEXT("hollow_break"), GetActorLocation(), .55f, 1.7f);
        AFBFx::Burst(GetWorld(), GetActorLocation(), 8, FB::Amber, 420.f, .12f, 4.f, 0.f, 14.f);   // muzzle flash
        return;
    }
    Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .30f, .05f), 2.2f));
    Mesh->SetWorldScale3D(FVector(.11f));   // the burning rag itself; the fire around it is what you see
    if (UNiagaraSystem* S = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Small_Simple.NS_Fire_Small_Simple"), nullptr, LOAD_NoWarn | LOAD_Quiet))
        Fire = UNiagaraFunctionLibrary::SpawnSystemAttached(S, Mesh, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
    if (Fire)
    {
        // laid back along its path, so it streams behind like a thrown torch
        Fire->SetUsingAbsoluteScale(true); Fire->SetUsingAbsoluteRotation(true);
        Fire->SetWorldScale3D(FVector(.24f)); Fire->SetWorldRotation(FRotationMatrix::MakeFromZ((-Velocity.GetSafeNormal() + FVector(0, 0, .45f)).GetSafeNormal()).Rotator());
    }
    FB::Sound(this, TEXT("ember_throw"), GetActorLocation());
}

void AEmberProjectile::Multi_Impact_Implementation(FVector_NetQuantize At)
{
    if (bBullet) AFBFx::Burst(GetWorld(), At, 8, FLinearColor(.30f, .24f, .17f), 240.f, .4f, 4.f, 500.f, 0.f);   // dust
    else AFBFx::Burst(GetWorld(), At, 14, FB::Orange, 380.f, .5f, 3.5f, 800.f, 10.f);
    if (Fire) Fire->Deactivate();
    bDone = true;
    SetActorHiddenInGame(true);
}

void AEmberProjectile::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bDone) return;
    Age += DeltaSeconds;
    // the glow swells as it leaves the hand: at full strength on launch it lit the thrower red
    if (Light) Light->SetIntensity(bBullet ? 0.f : 14.f * FMath::Clamp(Age / .3f, .1f, 1.f));
    const FVector From = GetActorLocation(), To = From + Velocity * DeltaSeconds;
    if (HasAuthority())
    {
        FHitResult Hit;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Ember), false, this);
        if (Thrower) Q.AddIgnoredActor(Thrower);
        FCollisionObjectQueryParams Objects;
        Objects.AddObjectTypesToQuery(ECC_WorldStatic);
        Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
        Objects.AddObjectTypesToQuery(ECC_Pawn);
        // a small sphere sweep: grazing your shoulder counts, so dodging must be a real sidestep
        if (GetWorld()->SweepSingleByObjectType(Hit, From, To, FQuat::Identity, Objects, FCollisionShape::MakeSphere(14.f), Q))
        {
            if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(Hit.GetActor())) P->Hurt(Damage, From - Velocity.GetSafeNormal() * 300.f);
            Multi_Impact(Hit.ImpactPoint);
            bDone = true;
            SetLifeSpan(0.3f);   // long enough for the impact to reach every computer
            return;
        }
        if (Age > 4.f) { Destroy(); return; }
    }
    SetActorLocation(To);
    TrailT -= DeltaSeconds;
    if (TrailT <= 0.f)
    {
        TrailT = bBullet ? 1000.f : .05f;
        if (!bBullet) AFBFx::Burst(GetWorld(), From, 1, FB::Orange, 60.f, .45f, 2.2f, 200.f, 8.f);   // sparks shed on the way
    }
}
