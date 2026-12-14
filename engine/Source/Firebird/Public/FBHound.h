#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBHound.generated.h"

// The Hollow Hound: a low, fast Hollow that runs you down and lunges.
//
// The tell: it stops, drops low and its seams flare for 0.6 s (contract E4).
// It tracks you for the first 0.35 s, then the line is locked, so a sidestep or
// a dash beats it. A punch during the tell knocks it out of the lunge.
// A lunge that lands bites, then it backs off before trying again.
// A lunge that misses skids it open: the shell gapes gold and one Ember Fist
// frees it (and the freed light heals you). That is the push-forward loop:
// the brave answer to a Hound is to step aside and step in.
UCLASS()
class FIREBIRD_API AFBHound : public AHollow
{
    GENERATED_BODY()

public:
    AFBHound();
    virtual void BeginPlay() override;

    static constexpr float LockAt = .35f;      // the aim freezes here; WindupTime is the whole tell
    static constexpr float LungeSpeed = 1500.f;
    static constexpr float Bite = 14.f;

protected:
    virtual void Think(float DeltaSeconds) override;

private:
    FVector LungeDir = FVector::ForwardVector;
    float LungeT = 0.f;     // > 0 while the lunge is live
    float BackOffT = 0.f;
    bool bBit = false;
};
