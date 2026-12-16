#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBHall.generated.h"

class AFirebirdCharacter;
class AHollow;
class AForgeTitan;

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
    // The golden town (L_Town, L_TownFire, L_TownAsh) is far bigger than the hall, so it has its own places.
    static bool IsTown(const UWorld* World);
    static TArrayView<const FVector> TownSites();
    static constexpr int32 DuelGoal = 3;
    UPROPERTY(Replicated) bool bMission = false;
    UPROPERTY(Replicated) bool bHorde = false;
    UPROPERTY(Replicated) bool bArena = false;
    UPROPERTY(Replicated) int32 Charge = 0;
    static constexpr int32 HordeWaves = 5;
    int32 TagGoal() const { return bArena ? 8 : DuelGoal; }
    FVector Beacon() const { return FVector(Wave == 1 ? 1000 : Wave == 2 ? -1000 : 0,0,8); }
    bool Competitive() const { return bRush || bDuel; }
    bool DuelLive() const { return bDuel && !bWaiting && !Countdown && Winner < 0 && Wave > 0; }
    UPROPERTY(Replicated) bool bDuel = false;
    static constexpr int32 Goal = 10;
    static constexpr int32 Waves = 3;
    void Credit(AFirebirdCharacter* Player);
    bool OffersBlessing() const { return !Competitive() && Wave > 0 && Wave <= 3 && Countdown > 0 && !bWaiting && Winner < 0; }

    UPROPERTY(Replicated) bool bRush = false;
    int32 RivalSkill = 0;
    UPROPERTY() AFirebirdCharacter* Rival = nullptr;
    UPROPERTY(Replicated) bool bWaiting = true;
    UPROPERTY(Replicated) int32 Countdown = 0;
    UPROPERTY(Replicated) int32 Wave = 0;
    UPROPERTY(Replicated) int32 Left = 0;
    UPROPERTY(Replicated) int32 Winner = -1; // 0 for team, otherwise player number
    UPROPERTY(Replicated) AForgeTitan* Titan = nullptr;
    UPROPERTY(Replicated) bool bFinale = false;
    UPROPERTY(Replicated) int32 ReleasedBy = 0;
    UFUNCTION(NetMulticast, Unreliable) void Multi_Flare(FVector_NetQuantize At, bool bVictory);

private:
    void DriveRival(float Dt);
    TWeakObjectPtr<AHollow> Focus;
    float React = 0.f;
    float Sidestep = 0.f;
    void ResetField();
    void EndRound(int32 Result);
    bool SpawnHollow(const TArray<AFirebirdCharacter*>& Players);
    TArray<TWeakObjectPtr<AHollow>> Enemies;
    int32 Pending = 0, SpawnIndex = 0;
    float HoldTime = 0.f, FlareIn = 0.f;
    float Delay = 0.f, SpawnDelay = 0.f;
};
