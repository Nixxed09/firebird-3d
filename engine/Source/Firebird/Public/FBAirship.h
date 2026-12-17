// The airship over the town (map L_Skylark, built by tools/editor/build_airship.py).
// The ship itself never moves, so walking, shooting and online play stay steady.
// Instead the town below turns slowly round it, as if the ship circled the town,
// and the propellers spin. Nothing here is solid or matters to the fight.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBAirship.generated.h"

UCLASS()
class FIREBIRD_API AFBAirshipDrift : public AActor
{
    GENERATED_BODY()
public:
    AFBAirshipDrift();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    // seconds for one circle round the town
    UPROPERTY(EditAnywhere, Category = "Airship") float LapSeconds = 360.f;
    // propeller turn, degrees a second
    UPROPERTY(EditAnywhere, Category = "Airship") float PropSpeed = 420.f;

private:
    UPROPERTY() TArray<TObjectPtr<AActor>> Props;
};
