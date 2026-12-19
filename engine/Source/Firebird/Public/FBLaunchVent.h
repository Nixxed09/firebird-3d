#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBLaunchVent.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

// 1870s pneumatic subway air-draft floor vent (Beach pneumatic transit canon, zero neon).
// Launches any Firebird character stepping onto the brass grate up to a mezzanine or bridge,
// giving the Ashgate Underway fast Quake-style vertical movement without sci-fi pads.
UCLASS()
class FIREBIRD_API AFBLaunchVent : public AActor
{
    GENERATED_BODY()
public:
    AFBLaunchVent();

    // Impulse velocity (cm/s) applied in world space (LaunchCharacter with XY/Z override).
    UPROPERTY(EditAnywhere, Category = "Firebird|Vent")
    FVector LaunchVelocity = FVector(0.f, 0.f, 920.f);

    UPROPERTY(EditAnywhere, Category = "Firebird|Vent")
    float CooldownSec = 0.35f;

protected:
    virtual void BeginPlay() override;

private:
    UFUNCTION()
    void OnVentOverlap(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
        UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

    UPROPERTY() UBoxComponent* Trigger = nullptr;
    UPROPERTY() UStaticMeshComponent* RimMesh = nullptr;
    TMap<TWeakObjectPtr<AActor>, double> LastLaunchTime;
};
