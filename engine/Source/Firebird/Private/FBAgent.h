#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBAgent.generated.h"

// Offline editor play only. The world clock stops while the agent reads the screen.
UCLASS()
class UFBAgent : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual bool IsTickableWhenPaused() const override { return true; }
    virtual TStatId GetStatId() const override;
    virtual void Tick(float Dt) override;
    int32 InstantShots = 0;
    int32 InstantHits = 0;

private:
    void Observe(class AFirebirdCharacter* P, class AFBHall* Hall);
    void Act(class AFirebirdCharacter* P, class AFBHall* Hall, const FJsonObject& Action);

    FString Dir;
    int32 Turn = 0;
    int32 FramesLeft = 18; // settle the camera, streaming and rival before the first picture
    int32 Deaths = 0;
    bool bWasDead = false;
    bool bPicture = true;
    bool bFilm = false;
    int32 FilmFrame = 0;
    double Deadline = 0;
};
