#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBHound.generated.h"

// The clockwork hound the Rebuilders wind up and set loose: brass and iron, a key in its back. It runs you down and lunges.
//
// A pack circles and spreads out, so while you watch one another is behind you. They take
// turns, they do not lunge into walls, and a badly hurt one breaks away before it comes back.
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
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual bool TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By) override;
    FName DamagedJoint() const { return Wound; }

    static constexpr float LockAt = .35f;      // the aim freezes here; WindupTime is the whole tell
    static constexpr float LungeSpeed = 1500.f;
    static constexpr float Bite = 14.f;

protected:
    virtual void Think(float DeltaSeconds) override;
    virtual void Draw(float DeltaSeconds) override;
    virtual void PlayWindupTell() override;
    virtual FFBBody Body() const override { return { TEXT("SK_FB_ClockHound"), TEXT("ClockHound"), FLinearColor(1.f, .16f, .03f), 2.39f, .68f }; }
    virtual bool HoldsEmber() const override { return false; }

private:
    // A body shot can knock the escapement without disabling a limb.
    UPROPERTY(Replicated) FName Wound;
    UPROPERTY(Replicated) FName Wheel;
    UPROPERTY(Replicated) uint8 Skips = 0;
    uint8 LastSkips = 0;
    float SkipTime = 0.f;
    float RecoilT = 0.f;
    FVector LungeDir = FVector::ForwardVector;
    float LungeT = 0.f;     // > 0 while the lunge is live
    float BackOffT = 0.f;
    bool bFled = false;     // it runs from a beating once
    FVector Circle(const FFBSense& S, float Far) const;   // its own place in the ring round you
    bool bBit = false;
};
