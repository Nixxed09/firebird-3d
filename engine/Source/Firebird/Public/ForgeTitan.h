#pragma once
#include "CoreMinimal.h"
#include "Hollow.h"
#include "ForgeTitan.generated.h"

// The same Hollow rules apply to the final release. Only the server moves
// the encounter forward. Clients draw the pulse from the shared game clock.
UCLASS()
class FIREBIRD_API AForgeTitan : public AHollow
{
    GENERATED_BODY()
public:
    AForgeTitan();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual bool TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By) override;
    virtual void Think(float Dt) override;
    virtual FFBBody Body() const override
    {
        if (PeopleMade()) return { TEXT("SK_FB_Titan"), TEXT("Titan"), FLinearColor(1.f, .2f, .03f), 2.25f, 2.3f, TEXT("/Game/FirebirdMen"), true, 1.1f };   // coals behind his chest grate
        return { TEXT("SK_FB_Titan"), TEXT("Titan"), FLinearColor(1.f, .2f, .03f), 1.32f, .82f };
    }
    virtual bool HoldsEmber() const override { return false; }
    virtual bool FireInHand() const override { return State == EHollowState::Windup; }
    virtual EFBAct CurrentAct(float& Pinned) const override;
    static constexpr float PulseSpeed = 820.f;
    float Radius() const;
    UPROPERTY(Replicated) float LifeFraction = 1.f;
    UPROPERTY(Replicated) bool bPulse = false;
    UPROPERTY(Replicated) int32 MarkedSeat = -1;
    UPROPERTY(Replicated) float PulseAt = -1.f;
    UPROPERTY(Replicated) int32 Fans = 0;
    UPROPERTY(Replicated) int32 Pulses = 0;
private:
    float Clock() const;
    void BeginAttack(bool bRing);
    void SweepPulse();
    UPROPERTY() UStaticMeshComponent* WaveMesh;
    UPROPERTY() UStaticMeshComponent* Halo;
    UPROPERTY() UMaterialInstanceDynamic* HaloMaterial;
    FVector AimPoint = FVector::ZeroVector;
    float Cooldown = 1.f;
    float CrowdT = 0.f;      // how long someone has stood at its feet
    float RingUnit = 1.f;
    int32 NextSeat = 0;
    TSet<TWeakObjectPtr<AFirebirdCharacter>> Passed;
    float PrevRadius = 0.f;
    bool bNextRing = false;
};
