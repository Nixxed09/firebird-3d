#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBMarketBell.generated.h"

// The bookseller's warning bell. Only the host scores a strike. Each
// machine swings the bell locally, including the target used by SparkTrace.
UCLASS()
class FIREBIRD_API AFBMarketBell : public AActor
{
    GENERATED_BODY()
public:
    AFBMarketBell();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    FVector AimPoint() const;
    bool Strike(class AFirebirdCharacter* Shooter);
    bool Saved() const { return bAnswered; }
    bool Delivered() const { return bDelivered; }
    int32 RoundsHit = 0;
    int32 Dressing = 0;

private:
    UPROPERTY() TObjectPtr<class USphereComponent> Target;
    UPROPERTY() TObjectPtr<class UPointLightComponent> Light;
    UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> Guides;
    UPROPERTY(Replicated) bool bAnswered = false;
    UPROPERTY(Replicated) bool bPrimed = false;
    UPROPERTY(ReplicatedUsing=OnDelivery) bool bDelivered = false;
    UFUNCTION() void OnDelivery();
    TWeakObjectPtr<class AFBHall> Hall;
    class AFBHound* Winding() const;
    UFUNCTION(NetMulticast, Reliable) void Multi_Toll(bool bSuccess);
    float Swing = 0.f;
    float Travel = 0.f;
    bool bWasPrimed = false;
};
