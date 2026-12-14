#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBHall.generated.h"

class AFirebirdCharacter;
class AHollow;

// Only the host advances the round. Late arrivals get the same objective and results.
UCLASS()
class FIREBIRD_API AFBHall : public AActor
{
    GENERATED_BODY()
public:
    AFBHall();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static AFBHall* Get(UWorld* World);
    static constexpr int32 Goal = 10;
    static constexpr int32 Waves = 3;
    void Credit(AFirebirdCharacter* Player);

    UPROPERTY(Replicated) bool bRush = false;
    UPROPERTY(Replicated) bool bWaiting = true;
    UPROPERTY(Replicated) int32 Countdown = 0;
    UPROPERTY(Replicated) int32 Wave = 0;
    UPROPERTY(Replicated) int32 Left = 0;
    UPROPERTY(Replicated) int32 Winner = -1; // 0 for team, otherwise player number
    UFUNCTION(NetMulticast, Unreliable) void Multi_Flare(FVector_NetQuantize At, bool bVictory);

private:
    void ResetField();
    void EndRound(int32 Result);
    bool SpawnHollow(const TArray<AFirebirdCharacter*>& Players);
    TArray<TWeakObjectPtr<AHollow>> Enemies;
    int32 Pending = 0, SpawnIndex = 0;
    float Delay = 0.f, SpawnDelay = 0.f;
};
