#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBWeapons.h"
#include "FBSunBolt.generated.h"

class AFirebirdCharacter;

// What a launcher fires: a bolt of light that flies, bursts on the first thing it meets and
// shares its damage by distance (AFirebirdCharacter::BlastAt). Any weapon in the table with a
// BoltSpeed uses it. The host flies the real one; every computer draws its own from the same start.
UCLASS()
class FIREBIRD_API AFBSunBolt : public AActor
{
    GENERATED_BODY()
public:
    AFBSunBolt();
    static AFBSunBolt* Launch(AFirebirdCharacter* By, const FVector& From, const FVector& Dir, const FFBHeld& Gun);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

private:
    UFUNCTION(NetMulticast, Reliable) void Multi_Burst(FVector_NetQuantize At);
    UPROPERTY(Replicated) FVector_NetQuantize100 Velocity;
    UPROPERTY(Replicated) FFBHeld Gun;
    UPROPERTY() class UStaticMeshComponent* Mesh;
    UPROPERTY() class UPointLightComponent* Light;
    TWeakObjectPtr<AFirebirdCharacter> Shooter;
    float Age = 0.f, TrailT = 0.f;
    bool bDone = false;
};
