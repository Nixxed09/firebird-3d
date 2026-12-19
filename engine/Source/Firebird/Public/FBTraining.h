#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBTraining.generated.h"

class AFirebirdCharacter;
class AFBWeaponPickup;

// The Drill Yard's run (docs/TRAINING_COURSE.md, part 1), on L_TrainingYard only. Passing the start bell
// starts the clock; every straw man (actors tagged TR_Target, grouped by their name tag) is shot down;
// reaching the finish bell stops it, with 2 s added for each man still standing. Walking back past the
// start bell resets the run. The best time is kept in Saved/Firebird/training.json.
// Guns: each actor tagged TR_Rack plus a weapon name (CoachGun, LongRifle, ...) gets a pickup that refills.
UCLASS()
class FIREBIRD_API UFBTraining : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    static constexpr float MissPenalty = 2.f;

    virtual void OnWorldBeginPlay(UWorld& InWorld) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UFBTraining, STATGROUP_Tickables); }
    virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
    virtual bool IsTickable() const override { return bActive; }

    // A shot from By struck Actor (anything that is not a Hollow or a Firebird). Called by the weapons.
    static void Struck(AActor* By, AActor* Actor);

    // for the test bot and the HUD
    bool bActive = false;
    bool bRunning = false, bFinished = false;
    float Clock = 0.f, LastTime = -1.f, BestTime = -1.f;
    int32 Down() const;
    int32 Total() const { return Men.Num(); }
    int32 Runs = 0;
    TArray<FVector> TargetSpots() const;      // the men still standing
    FVector StartAt = FVector::ZeroVector, FinishAt = FVector::ZeroVector;

private:
    void Reset();
    void Finish();
    struct FMan { TArray<TWeakObjectPtr<AActor>> Parts; bool bDown = false; FVector At = FVector::ZeroVector; };
    TMap<FName, FMan> Men;
    struct FRack { uint8 Kind = 255; TWeakObjectPtr<AFBWeaponPickup> Pickup; FVector At = FVector::ZeroVector; };
    TArray<FRack> Racks;
    float SayT = 0.f;
};
