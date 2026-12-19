#pragma once

#include "CoreMinimal.h"
#include "Hollow.h"
#include "FBBuriedStalker.generated.h"

class AFirebirdCharacter;

UENUM()
enum class EFBStalkerPhase : uint8
{
    Lurking = 0,
    Stalking = 1,
    Hunting = 2,
    Dragging = 3,
    GuardingTaken = 4
};

// Stratum -2 ("The Sunken Vault") apex predator.
// Never forces a fight upstairs: stays strictly below the marble descent threshold so
// players always choose whether to go down and can always try to back out to the stairs.
// Hunts by sound, movement, and time spent in the dark; cuts off the stair retreat;
// grabs and drags caught players across the wet black marble into the shadows.
//   Solo:  1.65 s cinematic drag blackout -> fatal take (leaves a glowing fallen lantern where you fell).
//   Co-op: drags victim into the Taken Alcove for a 20 s squad rescue window before fatal take.
UCLASS()
class FIREBIRD_API AFBBuriedStalker : public AHollow
{
    GENERATED_BODY()

public:
    AFBBuriedStalker();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    virtual void Think(float Dt) override;
    virtual FFBBody Body() const override;
    virtual bool HoldsEmber() const override { return false; }
    virtual bool FireInHand() const override { return false; }
    virtual EFBAct CurrentAct(float& Pinned) const override;
    virtual bool TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By) override;
    virtual bool TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By) override;

    // Vault spatial bounds (Central Station Stratum -2 defaults; overridable per map placement)
    UPROPERTY(EditAnywhere, Category = "SunkenVault") float VaultMaxY = -1460.f;
    UPROPERTY(EditAnywhere, Category = "SunkenVault") float VaultMaxZ = -1340.f;
    UPROPERTY(EditAnywhere, Category = "SunkenVault") FVector StairCutoff = FVector(0.f, -2250.f, -1720.f);
    UPROPERTY(EditAnywhere, Category = "SunkenVault") FVector TakenAlcove = FVector(-860.f, -4150.f, -2040.f);
    UPROPERTY(EditAnywhere, Category = "SunkenVault") FVector HomeAnchor = FVector(480.f, -4100.f, -2040.f);

    UPROPERTY(Replicated) EFBStalkerPhase StalkerPhase = EFBStalkerPhase::Lurking;
    UPROPERTY(Replicated) float Alertness = 0.f;           // 0..1 escalating dread & hunt trigger
    UPROPERTY(Replicated) float TakenRescueLeft = 0.f;     // co-op rescue countdown (20 s)
    UPROPERTY(Replicated) TWeakObjectPtr<AFirebirdCharacter> TakenVictim;

    // Automation & gameplay hooks
    bool IsInsideVault(const FVector& Loc) const { return Loc.Y < VaultMaxY && Loc.Z < VaultMaxZ; }
    int32 GetTakesCount() const { return TakesCount; }
    bool IsRelicTaken() const { return bRelicTaken; }
    void TriggerNoiseSpike(const FVector& At, float Amount);
    void TriggerRelicTwist();

private:
    void CacheVaultLights();
    void UpdateVaultFlicker(float Dt);
    void UpdateVictimDrag(float Dt);
    void CompleteSoloTake(AFirebirdCharacter* Victim);
    void SpawnFallenLantern(const FVector& At);
    int32 CountLivingPlayers() const;

    struct FVaultLightRef
    {
        TWeakObjectPtr<class UPointLightComponent> Light;
        float BaseIntensity = 18.f;
        float Phase = 0.f;
    };
    TArray<FVaultLightRef> VaultLights;
    TWeakObjectPtr<class AFBWeaponPickup> AltarRelic;
    bool bRelicTaken = false;
    float FlickerClock = 0.f;
    float GazeFreezeT = 0.f;
    float PeekSide = 1.f;
    float FlankAudioT = 3.5f;
    float StaggerT = 0.f;
    float DreadPulseT = 0.f;
    float DragElapsed = 0.f;
    float LastVictimShotCheck = 0.f;
    FVector DragStartPos = FVector::ZeroVector;
    int32 TakesCount = 0;
};
