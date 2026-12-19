#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EmberProjectile.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UNiagaraComponent;

// Distinct 1890s projectile & thrown-weapon archetypes:
//   Brand       - Torchman's lobbed burning rag brand (gravity arc + tumbling flame trail)
//   Bullet      - Surveyor/Warden high-velocity brass rifle round (flat streak + stone/metal sparks)
//   AetherFlask - Aether Chemist's arcing glass flask (shatters into glass shards + burning pool)
//   ArcCharge   - Sapper's bouncing copper dynamo charge (bounces off cobbles/walls, chirps, blasts)
//   IronCobble  - Heavy Giant / Forge Titan hurled iron ingot/cobblestone (heavy arc + dust crunch + shove)
//   TinderBomb  - Player's thrown 1890s brass oil-bomb (bounces once or detonates on direct hit + ember pool + ragdoll blast)
UENUM()
enum class EFBProjectileKind : uint8
{
    Brand,
    Bullet,
    AetherFlask,
    ArcCharge,
    IronCobble,
    TinderBomb
};

// Short-lived crackling ember/oil pool left on the ground by shattered Aether Flasks & Brass Tinder-Bombs.
UCLASS()
class FIREBIRD_API AFBEmberPool : public AActor
{
    GENERATED_BODY()
public:
    AFBEmberPool();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    static AFBEmberPool* SpawnPool(UWorld* World, const FVector& At, AActor* InOwner, bool bPlayerOwned, bool bAetherGreen, float Radius = 155.f, float Duration = 3.5f);

    float PoolRadius = 155.f;
    float Life = 3.5f;
    bool bOwnedByPlayer = false;
    bool bAetherTint = false;
    UPROPERTY() TWeakObjectPtr<AActor> SourceActor;

private:
    UPROPERTY() UStaticMeshComponent* Disc;
    UPROPERTY() UPointLightComponent* Glow;
    float Age = 0.f;
    float TickDmgT = 0.25f;
    float SparkT = 0.f;
};

// What Rebuilders, Giants, and Players throw and shoot.
// Multiplayer: the host owns collision/damage/detonation; every computer simulates the
// exact same gravity arc, spin, and bounces from initial replicated velocity + kind.
UCLASS()
class FIREBIRD_API AEmberProjectile : public AActor
{
    GENERATED_BODY()
public:
    AEmberProjectile();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    // Backwards-compatible launcher (Brand or Bullet)
    static AEmberProjectile* Launch(UWorld* World, const FVector& From, const FVector& Velocity, AActor* Thrower, float Damage, bool bBullet = false);
    // Typed launcher for all 1890s thrown & fired projectiles
    static AEmberProjectile* LaunchKind(UWorld* World, const FVector& From, const FVector& Velocity, AActor* Thrower, float Damage, EFBProjectileKind InKind, bool bInPlayerOwned = false);
    // Computes an exact gravity-compensated launch velocity so arcing throws land on Target
    static FVector BallisticVelocity(const FVector& From, const FVector& Target, float Speed, EFBProjectileKind InKind);
    static float GravityFor(EFBProjectileKind InKind);

    UPROPERTY(Replicated) FVector Velocity = FVector::ZeroVector;
    UPROPERTY(Replicated) bool bBullet = false;
    UPROPERTY(Replicated) EFBProjectileKind Kind = EFBProjectileKind::Brand;
    UPROPERTY(Replicated) bool bPlayerOwned = false;
    float Damage = 12.f;
    float Age = 0.f;
    UPROPERTY() AActor* Thrower = nullptr;

    UFUNCTION(NetMulticast, Unreliable) void Multi_Impact(FVector_NetQuantize At, FVector_NetQuantizeNormal Normal);
    UFUNCTION(NetMulticast, Unreliable) void Multi_Bounce(FVector_NetQuantize At, FVector_NetQuantizeNormal Normal, FVector NewVelocity);

private:
    void Detonate(const FVector& At, const FVector& Normal, AActor* DirectHit);

    UPROPERTY() UStaticMeshComponent* Mesh;
    UPROPERTY() UPointLightComponent* Light;
    UPROPERTY() TObjectPtr<UNiagaraComponent> Fire;
    FRotator SpinRate = FRotator::ZeroRotator;
    float TrailT = 0.f;
    float FuseT = -1.f;
    int32 Bounces = 0;
    bool bDone = false;
};
