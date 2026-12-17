#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBBellDrop.generated.h"

class ADirectionalLight;

// The World Bell comes down when the Titan arrives (docs/WORLD_BELL.md). Placed in L_TownBell by tools/editor/build_bell.py.
// Every machine runs it from the hall's replicated bFinale, so host and guests see the same thing without extra traffic.
// Level tags it reads: "Lift:<cm>" moves an actor up or down; "Chain" with "End:x,y,z" swings a chain round its own origin
// so its far end follows a lift; "NightOnly" and "DayOnly" show or hide; "Sun" is the light that sets.
UCLASS()
class FIREBIRD_API AFBBellDrop : public AActor
{
    GENERATED_BODY()
public:
    AFBBellDrop();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    static constexpr float Seconds = 9.f;

private:
    struct FMove { TWeakObjectPtr<AActor> Who; FVector From; float Lift; };
    struct FSwing { TWeakObjectPtr<AActor> Who; FVector End; float Lift; };
    TArray<FMove> Moves;
    TArray<FSwing> Swings;
    TArray<TWeakObjectPtr<AActor>> Night, Day;
    TWeakObjectPtr<ADirectionalLight> Sun;
    FRotator SunFrom;
    float SunPower = 0.f;
    FLinearColor SunColour;
    float T = -1.f;
    bool bDown = false;
    void Show(float To);
};
