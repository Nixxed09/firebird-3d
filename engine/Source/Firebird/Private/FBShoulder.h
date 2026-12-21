#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FBShoulder.generated.h"

// The shoulder seat: a person's AI teammate watches the whole yard and calls things out to them.
// It never touches the controls. Twice a second it publishes yard.json; when call.json changes,
// the call is shown on the player's screen. On only with -FBShoulder=<folder> or FIREBIRD_SHOULDER.
// Rules and the pilot's page: docs/GUEST_SEAT.md.
UCLASS()
class UFBShoulder : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual TStatId GetStatId() const override;
    virtual void Tick(float Dt) override;

private:
    void Publish(class AFirebirdCharacter* P, class AFBHall* Hall);
    void Hear(class AFirebirdCharacter* P);

    FString Dir;
    double NextPublish = 0;
    double NextHear = 0;
    int32 Heard = 0;
    TMap<int32, TWeakObjectPtr<AActor>> Marked; // ids in the last yard.json, so a call can point at one
};
