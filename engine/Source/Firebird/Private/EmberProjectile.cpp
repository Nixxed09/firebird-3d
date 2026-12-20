#include "EmberProjectile.h"
#include "Firebird.h"
#include "FBArt.h"
#include "FBFx.h"
#include "FBAudio.h"
#include "FirebirdCharacter.h"
#include "Hollow.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

// ============================================================
// AFBEmberPool — brief burning oil / aether pool on impact
// ============================================================
AFBEmberPool::AFBEmberPool()
{
    PrimaryActorTick.bCanEverTick = true;
    Disc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Disc"));
    Disc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Disc->SetCastShadow(false);
    Disc->SetMobility(EComponentMobility::Movable);
    RootComponent = Disc;

    Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
    Glow->SetupAttachment(Disc);
    Glow->SetRelativeLocation(FVector(0.f, 0.f, 26.f));
    Glow->SetUsingAbsoluteScale(true);
    Glow->SetIntensityUnits(ELightUnits::Candelas);
    Glow->SetIntensity(22.f);
    Glow->SetAttenuationRadius(420.f);
    Glow->SetCastShadows(false);
    Glow->SetVolumetricScatteringIntensity(0.2f);
}

AFBEmberPool* AFBEmberPool::SpawnPool(UWorld* World, const FVector& At, AActor* InOwner, bool bPlayerOwned, bool bAetherGreen, float Radius, float Duration)
{
    if (!World) return nullptr;
    // Snap down onto the cobbles/floor cleanly
    FVector GroundAt = At;
    FHitResult Floor;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(EmberPool), false);
    if (World->LineTraceSingleByChannel(Floor, At + FVector(0.f, 0.f, 36.f), At - FVector(0.f, 0.f, 180.f), ECC_WorldStatic, Q))
        GroundAt = Floor.ImpactPoint + FVector(0.f, 0.f, 2.f);

    FActorSpawnParameters P;
    P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    P.bDeferConstruction = true;
    AFBEmberPool* Pool = World->SpawnActor<AFBEmberPool>(AFBEmberPool::StaticClass(), GroundAt, FRotator::ZeroRotator, P);
    if (!Pool) return nullptr;
    Pool->PoolRadius = Radius;
    Pool->Life = Duration;
    Pool->bOwnedByPlayer = bPlayerOwned;
    Pool->bAetherTint = bAetherGreen;
    Pool->SourceActor = InOwner;
    Pool->FinishSpawning(FTransform(FRotator::ZeroRotator, GroundAt));
    return Pool;
}

void AFBEmberPool::BeginPlay()
{
    Super::BeginPlay();
    const FLinearColor Col = bAetherTint ? FLinearColor(.26f, .92f, .52f) : FLinearColor(1.f, .38f, .07f);
    Disc->SetStaticMesh(FB::Cylinder());
    Disc->SetMaterial(0, FB::MakeGlow(this, Col, 2.6f));
    Disc->SetWorldScale3D(FVector(PoolRadius / 50.f, PoolRadius / 50.f, 0.025f));
    Glow->SetLightColor(Col);
}

void AFBEmberPool::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    Age += DeltaSeconds;
    const float K = FMath::Clamp(1.f - Age / FMath::Max(0.1f, Life), 0.f, 1.f);
    const float Pulse = 1.f + .16f * FMath::Sin(Age * 14.f);
    Disc->SetWorldScale3D(FVector((PoolRadius / 50.f) * (0.35f + 0.65f * K), (PoolRadius / 50.f) * (0.35f + 0.65f * K), 0.02f));
    Glow->SetIntensity(22.f * K * Pulse);

    SparkT -= DeltaSeconds;
    if (SparkT <= 0.f)
    {
        SparkT = 0.14f;
        const FVector Off = FVector(FMath::FRandRange(-PoolRadius * .75f, PoolRadius * .75f), FMath::FRandRange(-PoolRadius * .75f, PoolRadius * .75f), 6.f);
        const FLinearColor Col = bAetherTint ? FLinearColor(.38f, .96f, .62f) : FB::Orange;
        AFBFx::Burst(GetWorld(), GetActorLocation() + Off, 2, Col, 95.f, .55f, 2.6f, -190.f, 7.f);
    }

    if (HasAuthority())
    {
        TickDmgT -= DeltaSeconds;
        if (TickDmgT <= 0.f)
        {
            TickDmgT = 0.45f;
            const FVector Center = GetActorLocation();
            if (bOwnedByPlayer)
            {
                AFirebirdCharacter* OwnerPlayer = Cast<AFirebirdCharacter>(SourceActor.Get());
                for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
                {
                    if (!It->IsAlive()) continue;
                    const FVector To = It->GetActorLocation() - Center;
                    if (To.Size2D() <= PoolRadius + 30.f && FMath::Abs(To.Z) < 110.f)
                        It->TakeHit(7.f, To.GetSafeNormal2D(), false, OwnerPlayer);
                }
            }
            else
            {
                for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                {
                    if (It->bDead) continue;
                    const FVector To = It->GetActorLocation() - Center;
                    if (To.Size2D() <= PoolRadius + 24.f && FMath::Abs(To.Z) < 105.f)
                        It->Hurt(6.f, Center);
                }
            }
        }
    }

    if (Age >= Life) Destroy();
}

// ============================================================
// AEmberProjectile — gravity arcs, bounces, shatter & blasts
// ============================================================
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
    DOREPLIFETIME_CONDITION(AEmberProjectile, Kind, COND_InitialOnly);
    DOREPLIFETIME_CONDITION(AEmberProjectile, bPlayerOwned, COND_InitialOnly);
}

float AEmberProjectile::GravityFor(EFBProjectileKind InKind)
{
    switch (InKind)
    {
    case EFBProjectileKind::Bullet:      return 0.f;
    case EFBProjectileKind::Brand:       return 420.f;   // gentle readable arc like a thrown oil brand
    case EFBProjectileKind::AetherFlask: return 740.f;   // crisp lobbed glass flask
    case EFBProjectileKind::ArcCharge:   return 880.f;   // heavy bouncing copper charge
    case EFBProjectileKind::IronCobble:  return 680.f;   // weighty giant heave
    case EFBProjectileKind::TinderBomb:  return 820.f;   // snappy player grenade arc
    default:                             return 420.f;
    }
}

FVector AEmberProjectile::BallisticVelocity(const FVector& From, const FVector& Target, float Speed, EFBProjectileKind InKind)
{
    const FVector Delta = Target - From;
    const float Dist = Delta.Size();
    if (Dist < 1.f) return FVector::ForwardVector * Speed;
    const float G = GravityFor(InKind);
    if (G <= 1.f) return (Delta / Dist) * Speed;
    // Compensate vertical lift by estimated flight time so the arc lands cleanly on Target
    const float FlightT = FMath::Clamp(Dist / FMath::Max(300.f, Speed), 0.12f, 2.2f);
    FVector Vel = Delta / FlightT;
    Vel.Z += 0.5f * G * FlightT;
    return Vel;
}

AEmberProjectile* AEmberProjectile::Launch(UWorld* World, const FVector& From, const FVector& InVelocity, AActor* InThrower, float InDamage, bool bInBullet)
{
    return LaunchKind(World, From, InVelocity, InThrower, InDamage, bInBullet ? EFBProjectileKind::Bullet : EFBProjectileKind::Brand, false);
}

AEmberProjectile* AEmberProjectile::LaunchKind(UWorld* World, const FVector& From, const FVector& InVelocity, AActor* InThrower, float InDamage, EFBProjectileKind InKind, bool bInPlayerOwned)
{
    if (!World) return nullptr;
    FActorSpawnParameters P;
    P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    P.bDeferConstruction = true;
    AEmberProjectile* E = World->SpawnActor<AEmberProjectile>(AEmberProjectile::StaticClass(), From, InVelocity.Rotation(), P);
    if (!E) return nullptr;
    E->Velocity = InVelocity;
    E->Thrower = InThrower;
    E->Damage = InDamage;
    E->Kind = InKind;
    E->bBullet = (InKind == EFBProjectileKind::Bullet);
    E->bPlayerOwned = bInPlayerOwned;
    E->FinishSpawning(FTransform(InVelocity.Rotation(), From));
    return E;
}

void AEmberProjectile::BeginPlay()
{
    Super::BeginPlay();
    Mesh->SetStaticMesh(FB::Sphere());

    switch (Kind)
    {
    case EFBProjectileKind::Bullet:
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .76f, .38f), 14.f));
        Mesh->SetWorldScale3D(FVector(.90f, .022f, .022f));
        if (Light) Light->SetIntensity(0.f);
        FB::Sound(this, TEXT("caster_close"), GetActorLocation(), 1.1f, .62f);
        FB::Sound(this, TEXT("hollow_break"), GetActorLocation(), .55f, 1.7f);
        AFBFx::Burst(GetWorld(), GetActorLocation(), 8, FB::Amber, 420.f, .12f, 4.f, 0.f, 14.f);
        return;

    case EFBProjectileKind::AetherFlask:
        Mesh->SetStaticMesh(FB::Cylinder());
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(.34f, .96f, .58f), 3.4f));
        Mesh->SetWorldScale3D(FVector(.14f, .14f, .24f));
        if (Light) Light->SetLightColor(FLinearColor(.32f, .95f, .56f));
        SpinRate = FRotator(460.f, 180.f, 290.f);
        FB::Sound(this, TEXT("ember_throw"), GetActorLocation(), .95f, 1.25f);
        return;

    case EFBProjectileKind::ArcCharge:
        Mesh->SetStaticMesh(FB::Cylinder());
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .72f, .20f), 3.8f));
        Mesh->SetWorldScale3D(FVector(.17f, .17f, .19f));
        if (Light) Light->SetLightColor(FLinearColor(1.f, .74f, .22f));
        SpinRate = FRotator(340.f, 520.f, 160.f);
        FB::Sound(this, TEXT("ember_throw"), GetActorLocation(), 1.f, .86f);
        return;

    case EFBProjectileKind::IronCobble:
        Mesh->SetStaticMesh(FB::Cube());
        Mesh->SetMaterial(0, FBArt::Surface(this, TEXT("M_FB_AshShell"), FLinearColor(.24f, .20f, .17f)));
        Mesh->SetWorldScale3D(FVector(.28f, .22f, .24f));
        if (Light) Light->SetIntensity(4.f);
        SpinRate = FRotator(280.f, 210.f, 320.f);
        FB::Sound(this, TEXT("dash"), GetActorLocation(), 1.1f, .48f);
        return;

    case EFBProjectileKind::TinderBomb:
        Mesh->SetStaticMesh(FB::Sphere());
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .52f, .12f), 4.2f));
        Mesh->SetWorldScale3D(FVector(.17f, .17f, .20f));
        if (Light) Light->SetLightColor(FLinearColor(1.f, .54f, .14f));
        SpinRate = FRotator(520.f, 240.f, 380.f);
        FB::Sound(this, TEXT("ember_throw"), GetActorLocation(), 1.05f, 1.12f);
        break;

    case EFBProjectileKind::Brand:
    default:
        Mesh->SetMaterial(0, FB::MakeGlow(this, FLinearColor(1.f, .30f, .05f), 2.4f));
        Mesh->SetWorldScale3D(FVector(.11f, .11f, .20f));
        SpinRate = FRotator(420.f, 120.f, 180.f);
        FB::Sound(this, TEXT("ember_throw"), GetActorLocation());
        break;
    }

    if (UNiagaraSystem* S = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Small_Simple.NS_Fire_Small_Simple"), nullptr, LOAD_NoWarn | LOAD_Quiet))
        Fire = UNiagaraFunctionLibrary::SpawnSystemAttached(S, Mesh, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
    if (Fire)
    {
        Fire->SetUsingAbsoluteScale(true);
        Fire->SetUsingAbsoluteRotation(true);
        Fire->SetWorldScale3D(FVector(Kind == EFBProjectileKind::TinderBomb ? .28f : .24f));
        Fire->SetWorldRotation(FRotationMatrix::MakeFromZ((-Velocity.GetSafeNormal() + FVector(0, 0, .45f)).GetSafeNormal()).Rotator());
    }
}

void AEmberProjectile::Multi_Bounce_Implementation(FVector_NetQuantize At, FVector_NetQuantizeNormal Normal, FVector NewVelocity)
{
    SetActorLocation(At + FVector(Normal) * 6.f);
    Velocity = NewVelocity;
    ++Bounces;
    SpinRate = FRotator(SpinRate.Pitch * -.7f, SpinRate.Yaw * 1.15f, SpinRate.Roll * -.8f);
    AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Brass, 0.8f);
    FB::Sound(this, TEXT("caster_close"), At, 0.85f, 1.2f + 0.25f * Bounces);
}

void AEmberProjectile::Multi_Impact_Implementation(FVector_NetQuantize At, FVector_NetQuantizeNormal Normal)
{
    switch (Kind)
    {
    case EFBProjectileKind::Bullet:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Stone, 0.9f);
        break;
    case EFBProjectileKind::AetherFlask:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Glass, 1.35f);
        FB::Sound(this, TEXT("crack"), At, 1.05f, 1.35f);
        AFBEmberPool::SpawnPool(GetWorld(), At, Thrower, bPlayerOwned, true, 165.f, 3.8f);
        break;
    case EFBProjectileKind::ArcCharge:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Brass, 1.6f);
        AFBFx::Resonance(GetWorld(), At + FVector(0.f, 0.f, 14.f), FB::Amber, 220.f, .45f);
        FB::Sound(this, TEXT("hollow_break"), At, 1.15f, 1.1f);
        break;
    case EFBProjectileKind::IronCobble:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Stone, 1.75f);
        FB::Sound(this, TEXT("land"), At, 1.25f, .52f);
        break;
    case EFBProjectileKind::TinderBomb:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Fire, 1.65f);
        AFBFx::Resonance(GetWorld(), At + FVector(0.f, 0.f, 18.f), FB::Orange, 260.f, .42f);
        FB::Sound(this, TEXT("hollow_break"), At, 1.25f, .78f);
        AFBEmberPool::SpawnPool(GetWorld(), At, Thrower, true, false, 160.f, 3.2f);
        break;
    case EFBProjectileKind::Brand:
    default:
        AFBFx::Impact(GetWorld(), At, Normal, EFBImpactSurface::Fire, 1.0f);
        break;
    }

    if (Fire) Fire->Deactivate();
    bDone = true;
    SetActorHiddenInGame(true);
}

void AEmberProjectile::Detonate(const FVector& At, const FVector& Normal, AActor* DirectHit)
{
    if (bDone) return;

    if (bPlayerOwned)
    {
        AFirebirdCharacter* OwnerPlayer = Cast<AFirebirdCharacter>(Thrower);
        const float BlastR = (Kind == EFBProjectileKind::TinderBomb) ? 260.f : 190.f;
        for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        {
            if (!It->IsAlive()) continue;
            const FVector Off = It->GetActorLocation() + FVector(0.f, 0.f, 30.f) - At;
            const float Dist = Off.Size();
            if (Dist > BlastR && *It != DirectHit) continue;
            const float Falloff = (*It == DirectHit) ? 1.f : FMath::Clamp(1.f - Dist / BlastR * 0.65f, 0.35f, 1.f);
            const FVector BlastDir = (Off.GetSafeNormal() + FVector(0.f, 0.f, 0.35f)).GetSafeNormal();
            // TinderBomb hits hard enough to launch KO'd enemies in ragdoll!
            It->TakeHit(Damage * Falloff, BlastDir, true, OwnerPlayer);
        }
        // Versus: the same bomb hurts rivals, through DuelHit like every gun, so it never touches a
        // co-op friend and respects spawn protection. Walls stop the blast; a direct hit lands in full.
        if (OwnerPlayer && OwnerPlayer->HasAuthority())
        {
            FCollisionQueryParams Q(SCENE_QUERY_STAT(TinderVersus), false, this);
            const FVector From = At + Normal * 12.f;
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (*It == OwnerPlayer || It->bDead) continue;
                const FVector Body = It->GetActorLocation() + FVector(0.f, 0.f, 30.f);
                const float Dist = FVector::Dist(Body, At);
                const bool bDirect = (*It == DirectHit);
                if (!bDirect && Dist > BlastR) continue;
                FHitResult Wall;
                if (!bDirect && GetWorld()->LineTraceSingleByObjectType(Wall, From, Body, FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;
                const float Falloff = bDirect ? 1.f : FMath::Clamp(1.f - Dist / BlastR * 0.65f, 0.35f, 1.f);
                if (OwnerPlayer->DuelHit(*It, FMath::Min(85.f, Damage * 1.25f * Falloff), Body))
                    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT tinder_hit by=P%d on=P%d dist=%.0f direct=%d dead=%d"),
                        OwnerPlayer->PlayerIndex + 1, It->PlayerIndex + 1, Dist, bDirect ? 1 : 0, It->bDead ? 1 : 0);
            }
        }
    }
    else
    {
        if (AFirebirdCharacter* P = Cast<AFirebirdCharacter>(DirectHit))
        {
            P->Hurt(Damage, At - Velocity.GetSafeNormal() * 300.f);
        }
        else if (AHollow* HitHollow = Cast<AHollow>(DirectHit))
        {
            // Real 3-way faction combat: rival crews & Underground Ant-Kin damage each other!
            if (const AHollow* Sender = Cast<AHollow>(Thrower); Sender && Sender->IsRivalOf(HitHollow))
                HitHollow->TakeHit(Damage * 0.85f, Velocity.GetSafeNormal(), false, nullptr);
        }
        else if (Kind == EFBProjectileKind::ArcCharge || Kind == EFBProjectileKind::IronCobble || Kind == EFBProjectileKind::AetherFlask)
        {
            const float BlastR = (Kind == EFBProjectileKind::ArcCharge) ? 210.f : 155.f;
            for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            {
                if (It->bDead) continue;
                const float Dist = FVector::Dist(It->GetActorLocation(), At);
                if (Dist <= BlastR)
                    It->Hurt(Damage * FMath::Clamp(1.f - Dist / BlastR * 0.5f, 0.45f, 1.f), At);
            }
        }
    }

    Multi_Impact(At, Normal);
    bDone = true;
    SetLifeSpan(0.35f);
}

void AEmberProjectile::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bDone) return;
    Age += DeltaSeconds;

    // Gravity arc for thrown weapons (bullets stay laser-flat)
    const float G = GravityFor(Kind);
    if (G > 0.f) Velocity.Z -= G * DeltaSeconds;

    if (Light && !bBullet)
        Light->SetIntensity(16.f * FMath::Clamp(Age / .25f, .15f, 1.f));

    if (!SpinRate.IsNearlyZero())
        Mesh->AddLocalRotation(SpinRate * DeltaSeconds);

    if (Fire && !Velocity.IsNearlyZero())
        Fire->SetWorldRotation(FRotationMatrix::MakeFromZ((-Velocity.GetSafeNormal() + FVector(0, 0, .45f)).GetSafeNormal()).Rotator());

    // Fuse countdown for bounced ArcCharge / TinderBomb
    if (HasAuthority() && FuseT > 0.f)
    {
        FuseT -= DeltaSeconds;
        if (FuseT <= 0.f)
        {
            Detonate(GetActorLocation(), FVector::UpVector, nullptr);
            return;
        }
    }

    const FVector From = GetActorLocation();
    const FVector To = From + Velocity * DeltaSeconds;

    if (HasAuthority())
    {
        FHitResult Hit;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(Ember), false, this);
        if (Thrower) Q.AddIgnoredActor(Thrower);
        FCollisionObjectQueryParams Objects;
        Objects.AddObjectTypesToQuery(ECC_WorldStatic);
        Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
        Objects.AddObjectTypesToQuery(ECC_Pawn);
        const float SweepR = (Kind == EFBProjectileKind::IronCobble) ? 20.f : (Kind == EFBProjectileKind::Bullet ? 10.f : 14.f);

        if (GetWorld()->SweepSingleByObjectType(Hit, From, To, FQuat::Identity, Objects, FCollisionShape::MakeSphere(SweepR), Q))
        {
            AActor* HitActor = Hit.GetActor();
            const bool bHitPawn = Cast<AFirebirdCharacter>(HitActor) != nullptr || Cast<AHollow>(HitActor) != nullptr;
            const int32 MaxBounces = (Kind == EFBProjectileKind::ArcCharge) ? 2 : (Kind == EFBProjectileKind::TinderBomb ? 1 : 0);

            if (!bHitPawn && Bounces < MaxBounces)
            {
                // Bounce cleanly off cobbles/walls and start short detonation fuse!
                const float Restitution = (Kind == EFBProjectileKind::ArcCharge) ? 0.56f : 0.44f;
                const FVector N = Hit.ImpactNormal.GetSafeNormal();
                const FVector Reflected = (Velocity - 2.f * FVector::DotProduct(Velocity, N) * N) * Restitution;
                Multi_Bounce(Hit.ImpactPoint, N, Reflected);
                if (FuseT < 0.f) FuseT = (Kind == EFBProjectileKind::ArcCharge) ? 0.65f : 0.42f;
                return;
            }

            Detonate(Hit.ImpactPoint, Hit.ImpactNormal, HitActor);
            return;
        }
        if (Age > 4.5f)
        {
            if (Kind == EFBProjectileKind::TinderBomb || Kind == EFBProjectileKind::ArcCharge)
                Detonate(GetActorLocation(), FVector::UpVector, nullptr);
            else
                Destroy();
            return;
        }
    }

    SetActorLocation(To);
    TrailT -= DeltaSeconds;
    if (TrailT <= 0.f)
    {
        TrailT = bBullet ? 1000.f : .045f;
        if (!bBullet)
        {
            const FLinearColor TrailCol = (Kind == EFBProjectileKind::AetherFlask) ? FLinearColor(.38f, .96f, .62f)
                : (Kind == EFBProjectileKind::IronCobble) ? FLinearColor(.36f, .30f, .25f) : FB::Orange;
            const float TrailEmis = (Kind == EFBProjectileKind::IronCobble) ? 0.f : 8.f;
            AFBFx::Burst(GetWorld(), From, 1, TrailCol, 65.f, .42f, 2.3f, 200.f, TrailEmis);
        }
    }
}
