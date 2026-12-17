#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EmberProjectile.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UNiagaraComponent;

// What the Rebuilders throw and shoot: a burning brand, slow enough to read and sidestep
// (v2: 7 cells/s), or a rifle shot drawn as a streak you can see coming.
// Multiplayer: the host decides what it hits; every computer flies its own
// copy from the launch velocity (it only travels in a straight line).
UCLASS()
class FIREBIRD_API AEmberProjectile : public AActor
{
    GENERATED_BODY()
public:
    AEmberProjectile();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    static AEmberProjectile* Launch(UWorld* World, const FVector& From, const FVector& Velocity, AActor* Thrower, float Damage, bool bBullet = false);

    UPROPERTY(Replicated) FVector Velocity = FVector::ZeroVector;
    UPROPERTY(Replicated) bool bBullet = false;   // a Warden's shot: a thin hot streak instead of a thrown fire
    float Damage = 12.f;
    float Age = 0.f;
    UPROPERTY() AActor* Thrower = nullptr;

    UFUNCTION(NetMulticast, Unreliable) void Multi_Impact(FVector_NetQuantize At);

private:
    UPROPERTY() UStaticMeshComponent* Mesh;
    UPROPERTY() UPointLightComponent* Light;
    UPROPERTY() TObjectPtr<UNiagaraComponent> Fire;
    float TrailT = 0.f;
    bool bDone = false;
};
