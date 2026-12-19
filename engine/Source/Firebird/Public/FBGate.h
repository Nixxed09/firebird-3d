#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FBGate.generated.h"

class UBoxComponent;
class USceneComponent;
class UStaticMeshComponent;

// Runtime named Portal Seam gate in Ashgate (docs/WORLD_PLAN.md Step 2).
// Never an invisible wall: deploys physical see-through iron portcullis bars or
// peek-slotted timber barricades when Shut, and unbars cleanly when Open.
UCLASS()
class FIREBIRD_API AFBGate : public AActor
{
    GENERATED_BODY()
public:
    AFBGate();

    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    void SetShut(bool bNewShut, bool bPlayFx = true);
    bool IsShut() const { return bShut; }
    // Player breach mechanic (FFBMatchMarks): shooting a breachable timber gate smashes it open for the match.
    bool TakeBreachDamage(float Amount, const FVector& HitAt, AActor* By);

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    FName GateId = NAME_None;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    bool bBreachable = false;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    float BreachHp = 60.f;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    FName FromDistrict = NAME_None;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    FName ToDistrict = NAME_None;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    int32 Stratum = 0;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    bool bVertical = false;

    // portcullis, barricade, cellar_hatch
    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    FName Style = FName(TEXT("portcullis"));

    // Span along local Y (cm) and vertical height along local Z (cm)
    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    float GateWidth = 580.f;

    UPROPERTY(EditAnywhere, Category = "Firebird|Gate")
    float GateHeight = 250.f;

    UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_Shut, Category = "Firebird|Gate")
    bool bShut = true;

private:
    UFUNCTION()
    void OnRep_Shut();

    void BuildVisuals();
    void ApplyState(bool bPlayFx);

    UPROPERTY() USceneComponent* VisualRoot = nullptr;
    UPROPERTY() UBoxComponent* Blocker = nullptr;
    bool bBuiltVisuals = false;
};
