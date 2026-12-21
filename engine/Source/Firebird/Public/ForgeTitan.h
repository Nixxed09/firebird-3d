#pragma once
#include "CoreMinimal.h"
#include "Hollow.h"
#include "ForgeTitan.generated.h"

// Three distinct colossal Giant bosses for solo & co-op (all share the fair jumpable shockwave
// & cracked-gold release rules, while escalating scale, silhouettes, attacks, and co-op tactics).
UENUM()
enum class EFBGiantBoss : uint8
{
    ForgeTitan,    // Three embers, then five at half health, plus a shockwave ring
    IronColossus,  // 2.35x — armored siege giant: 5-ember wide barrage + faster double-shockwave slams
    BellGiant      // 2.55x — colossal Tartarian bell-carrier: split co-op firebolts + Phase II bell reinforcements
};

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
    virtual FFBBody Body() const override;
    virtual bool HoldsEmber() const override { return false; }
    virtual bool FireInHand() const override { return State == EHollowState::Windup; }
    virtual EFBAct CurrentAct(float& Pinned) const override;

    // Host: configure which Giant Boss archetype this actor is right after spawning.
    void ConfigureBoss(EFBGiantBoss Kind, int32 Players);
    const TCHAR* BossTitle() const;
    float ActivePulseSpeed() const { return BossKind == EFBGiantBoss::IronColossus ? PulseSpeed * 1.15f : PulseSpeed; }

    static constexpr float PulseSpeed = 820.f;
    float Radius() const;
    UPROPERTY(ReplicatedUsing = OnRep_BossKind) EFBGiantBoss BossKind = EFBGiantBoss::ForgeTitan;
    UFUNCTION() void OnRep_BossKind();
    UPROPERTY(Replicated) float LifeFraction = 1.f;
    UPROPERTY(Replicated) bool bPulse = false;
    UPROPERTY(Replicated) int32 MarkedSeat = -1;
    UPROPERTY(Replicated) float PulseAt = -1.f;
    UPROPERTY(Replicated) int32 Fans = 0;
    UPROPERTY(Replicated) bool bForgeCountered = false;
    bool ForgeCounterDue() const
    {
        return BossKind == EFBGiantBoss::ForgeTitan && LifeFraction <= .5f && !bForgeCountered;
    }
    UPROPERTY(Replicated) int32 Pulses = 0;
private:
    float Clock() const;
    void ApplyBossLook();
    void SummonEscorts();
    void BeginAttack(bool bRing);
    void SweepPulse();
    UPROPERTY() UStaticMeshComponent* WaveMesh;
    UPROPERTY() UStaticMeshComponent* Halo;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> BossArmor;
    UPROPERTY() UMaterialInstanceDynamic* HaloMaterial;
    FVector AimPoint = FVector::ZeroVector;
    float Cooldown = 1.f;
    float CrowdT = 0.f;      // how long someone has stood at its feet
    float RingUnit = 1.f;
    int32 NextSeat = 0;
    int32 PlayerCount = 1;
    bool bCalledEscorts = false;
    TSet<TWeakObjectPtr<AFirebirdCharacter>> Passed;
    float PrevRadius = 0.f;
    bool bNextRing = false;
    bool bEchoPending = false; // Server only. The second slam gets its own windup and pulse clock.
};
