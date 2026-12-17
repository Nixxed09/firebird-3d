#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBGardenTrials.generated.h"

class AFirebirdCharacter;

// How doable is the Hanging Garden (docs/JUMP_GARDEN.md) on a keyboard and on a controller?
// Started with -FBGarden on L_TownGardenDay. Every jump is tried over a grid of timings (jump early or
// late, dash sooner or later) by pressing real keys and pad buttons through the game viewport, so the
// character reads them exactly as it reads a player's. Writes garden.json (each try) and summary.json.
//   -FBGarden [-FBDevice=keys|pad|both] -FBOut="<dir>"   Run with -BENCHMARK -FPS=60.
UCLASS()
class FIREBIRD_API UFBGardenTrials : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& InWorld) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual TStatId GetStatId() const override;
    virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
    virtual bool IsTickable() const override { return bActive; }

    enum class EKind : uint8 { Gap, Climb, Hop, Slide };
    struct FTry
    {
        FString Jump;            // which jump in the garden
        FString Device;          // keys or pad
        EKind Kind = EKind::Gap;
        FVector Start = FVector::ZeroVector;
        float Yaw = 0.f;
        float Edge = 0.f;        // Gap/Slide: distance from Start (along Yaw) to the takeoff edge or the log
        float JumpAt = 0.f;      // Gap: press jump this far before the edge (negative: after it). Slide: crouch this far before the log
        float Dash1 = -1.f;      // seconds after the jump to dash (-1: no dash)
        float Dash2 = -1.f;      // seconds after the first dash to dash again (-1: none)
        float Hold = 0.f;        // Hop: seconds forward is held
        float JumpDelay = 0.f;   // Hop: seconds after forward starts that jump is pressed
        FVector Goal = FVector::ZeroVector;  // Gap/Hop: where to land (top centre); Climb: height to reach; Slide: past this distance
        FVector2D GoalHalf = FVector2D::ZeroVector;  // Gap: half-size along/across; Hop: radius in X
        // result
        bool bOk = false;
        FString Note;
    };

private:
    void Plan();
    void Press(const FKey& Key, bool bDown);
    void Stick(float Forward);
    void ReleaseAll();
    void Write();
    FKey KJump() const;
    FKey KDash() const;
    FKey KCrouch() const;

    bool bActive = false;
    FString OutDir;
    TArray<FTry> Tries;
    int32 Index = 0;
    int32 Phase = 0;
    float T = 0.f, TotalT = 0.f;
    float JumpT = -1.f, Dash1T = -1.f;
    int32 Dashes = 0;
    bool bJumped = false, bCrouched = false, bLeftGround = false;
    TArray<FKey> Held;
    TArray<TPair<FKey, int32>> ToRelease;   // tap: release after a few frames
};
