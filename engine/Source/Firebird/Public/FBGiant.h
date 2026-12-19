#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBGiant.generated.h"

// A towering Tartarian Giant / Rebuilder Enforcer (~3 metres tall) that fights in regular waves
// and escorts Giant Bosses in co-op. Slow, heavy, unmistakable silhouette with two telegraphed
// attacks: a twin-fire volley at range, and a jumpable ground stomp if players crowd its feet.
UCLASS()
class FIREBIRD_API AFBGiant : public AHollow
{
    GENERATED_BODY()
public:
    AFBGiant();
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual void Think(float Dt) override;
    virtual FFBBody Body() const override;
    virtual bool HoldsEmber() const override { return false; }
    virtual bool FireInHand() const override { return State == EHollowState::Windup; }
    virtual EFBAct CurrentAct(float& Pinned) const override;

    UPROPERTY(Replicated) bool bStomp = false;

private:
    FVector AimPoint = FVector::ZeroVector;
    float SlamCooldown = 0.f;
    static constexpr float StompRadius = 430.f;
};
