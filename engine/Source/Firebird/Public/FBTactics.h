#pragma once

#include "CoreMinimal.h"
#include "NavMesh/NavMeshBoundsVolume.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBTactics.generated.h"

class AHollow;
class AFirebirdCharacter;

// What a Hollow has decided to do about you.
UENUM()
enum class EFBTactic : uint8 { Press, Flank, Cover, Guard, Search };

// A box of walkable ground, made while playing: the maps need no editing to be walked by bad guys.
UCLASS(NotPlaceable, Transient)
class AFBNavGround : public ANavMeshBoundsVolume
{
    GENERATED_BODY()
public:
    virtual FBox GetComponentsBoundingBox(bool bNonColliding = false, bool bIncludeFromChildActors = false) const override { return Box; }
    static FBox Next;        // read while the volume registers itself
    FBox Box = Next;
};

// What the Hollows together know about one Firebird. They share it, so one that loses sight of
// you still heads for where its friends last saw or heard you, not for where you really are.
struct FFBKnown
{
    TWeakObjectPtr<AFirebirdCharacter> Who;
    FVector At = FVector::ZeroVector;
    FVector Velocity = FVector::ZeroVector;
    double SeenAt = -100., HeardAt = -100.;
    uint32 Shots = 0;
};

// The squad's shared head (host only). Every Hollow still does its own thinking, sight and
// walking; this is what makes them a team: shared sightings, taking turns to attack, not
// choosing the same cover, coming from different sides.
UCLASS()
class FIREBIRD_API UFBTactics : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    static UFBTactics* Get(const UObject* Context);
    virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

    virtual void OnWorldBeginPlay(UWorld& InWorld) override;   // every computer: loads the bodies up front

    void Join(AHollow* H);
    void Leave(AHollow* H);
    // the living, oldest first
    const TArray<TWeakObjectPtr<AHollow>>& Squad();
    int32 Fighters();                         // awake, and not a Bellkeeper
    int32 Doing(EFBTactic Tactic, const AHollow* Except);

    FFBKnown* Know(AFirebirdCharacter* P);
    void Saw(AFirebirdCharacter* P);
    FFBKnown* Quarry(const AHollow* H);       // the best-known living player to go after

    // Taking turns. Only a few may be winding up at once, and never two in the same breath.
    bool Claim(AHollow* H, float Seconds);
    void Drop(AHollow* H);
    int32 Attacking();
    int32 MostAttacking = 0;                  // the most ever at once (the bot checks it)

    // Ground.
    void Reach(const FVector& At);            // grow the walkable box to hold this place
    bool Ready() const;
    bool Ground(FVector& At, float Wide = 150.f) const;
    bool Route(const FVector& From, const FVector& To, TArray<FVector>& Out, bool* bWhole = nullptr) const;
    bool Straight(const FVector& From, const FVector& To) const;   // nothing to walk round

    bool Blocked(const FVector& From, const FVector& To) const;    // the world is in the way of a shot
    // a place near H that Threat cannot see, not already taken, with a way out to shoot from
    bool FindCover(AHollow* H, const FVector& Threat, FVector& Out);
    // a place to the side of Threat, on H's own side of it
    bool FindFlank(AHollow* H, const FVector& Threat, const FVector& Facing, FVector& Out);

private:
    void Listen();
    bool Taken(const FVector& At, const AHollow* Except, float Gap) const;

    TArray<TWeakObjectPtr<AHollow>> Members;
    TArray<FFBKnown> Known;
    struct FTurn { TWeakObjectPtr<AHollow> Who; double Until; };
    TArray<FTurn> Turns;
    double NextTurnAt = 0.;
    uint64 HeardFrame = 0;
    UPROPERTY() TObjectPtr<AFBNavGround> Floor;
    UPROPERTY() TArray<TObjectPtr<UObject>> Warm;
};
