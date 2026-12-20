#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBBellRow.generated.h"

// Solo only. All geometry, cover and practical lights live in L_TownRow.
UCLASS()
class FIREBIRD_API AFBWickman : public AHollow
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual FFBBody Body() const override;
    virtual bool TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By) override;
    virtual bool TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By) override;
    int32 Throws = 0;
    bool bInterrupted = false;
    bool bCommitted = false;
    float Opening() const { return IsCracked() ? CrackT / CrackTime : 0.f; }
protected:
    virtual void Think(float Dt) override;
private:
    FVector Target = FVector::ZeroVector;
    float Replant = 0.f;
    float Side = 1.f;
};

UCLASS()
class FIREBIRD_API AFBBellRow : public AActor
{
    GENERATED_BODY()
public:
    AFBBellRow();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    static AFBBellRow* Get(UWorld* World);
    UPROPERTY() TObjectPtr<AFBWickman> Wickman;
    float Elapsed = 0.f;
    float Victory = 0.f;
    bool bReleased = false;
    bool bParried = false;
    int32 Shots = 0;
    int32 Banked = INDEX_NONE;
    int32 LampParts() const { return Lamps.Num(); }
private:
    void SetLights(int32 Dark);
    UPROPERTY() TArray<TObjectPtr<AActor>> Lamps;
    bool bRetry = false;
};
