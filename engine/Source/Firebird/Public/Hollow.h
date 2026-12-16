#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Hollow.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class AFirebirdCharacter;
class UAnimSequence;

UENUM()
enum class EHollowState : uint8 { Idle, Chase, Windup, Cracked, Gone };

// One piece of a Hollow's body as a shot sees it: a capsule between two bones.
struct FFBHitZone
{
    FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
    float Radius = 0.f;
    FName Part;   // head, body, arm, leg, ember
};

// A Hollow: an ash shell the Overseers filled with red mercury (STYLE_GUIDE).
// It keeps its distance and throws mercury embers. Every throw has a 0.65 s
// tell: it stops, raises its arms and its seams flare crimson (contract E4).
// Hurt it below a third and the shell CRACKS: it staggers, light leaks gold
// through the seams, and for a few seconds the Ember Fist can release it.
// Shooting a cracked Hollow still breaks it, but only a release heals you.
//
// Multiplayer: the host runs its brain and hunts the nearest Firebird; every
// computer draws its tell, crack and release from the replicated state.
UCLASS()
class FIREBIRD_API AHollow : public ACharacter
{
    GENERATED_BODY()

public:
    AHollow();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UPROPERTY(EditAnywhere, Category = "Hollow") float MaxHp = 40.f;        // v2 imp
    UPROPERTY(EditAnywhere, Category = "Hollow") float CrackBelow = 15.f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float CrackTime = 2.6f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float WindupTime = 0.65f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float Speed = 360.f;       // v2: 1.7 cells/s
    UPROPERTY(EditAnywhere, Category = "Hollow") float WakeRange = 2600.f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float EmberSpeed = 1400.f; // v2: 7 cells/s
    // The ash shell's tint (style guide: dark cracked ash, so the seams and the tell read
    // against Ashgate's bright firelight). Each kind sets its own.
    FLinearColor ShellTint = FLinearColor(.19f, .165f, .145f);
    float Aggression = 1.f;   // >1 throws more often; the 0.65 s tell never shortens (E4)

    // host only: a hit from a player; bMelee = the Ember Fist. Returns true if it broke.
    virtual bool TakeHit(float Damage, const FVector& FromDir, bool bMelee, AFirebirdCharacter* By);
    // Shots are tested against the animated body, never the movement capsule (FBHitZones.cpp).
    // Finds the nearest living Hollow the line really touches; Hit.BoneName is the part
    // (head, body, arm, leg, or the ember in its raised hand).
    static bool TraceBodies(UWorld* World, const FVector& From, const FVector& To, float Radius, FHitResult& Out);
    bool TraceBody(const FVector& From, const FVector& To, float Radius, FHitResult& Out) const;
    bool IsWeakSpot(const FHitResult& Hit, const FVector& ShotDir) const;
    // host only: a shot that landed. Limbs take less, a leg hit slows it, a shot into the raised
    // ember bursts it in its hand. The weapon scales Damage for weak spots before calling.
    virtual bool TakeShot(float Damage, const FHitResult& Hit, const FVector& Dir, AFirebirdCharacter* By);
    void HitZones(TArray<FFBHitZone, TInlineAllocator<16>>& Out) const;
    virtual bool HoldsEmber() const { return State == EHollowState::Windup && !bUndead; }
    FVector EmberHand() const;

    // it heard the fight: hunts you even without a line of sight (v2: gunfire wakes demons)
    void Alert() { if (State == EHollowState::Idle) { bAwake = true; State = EHollowState::Chase; } }
    bool IsCracked() const { return State == EHollowState::Cracked; }
    bool IsAlive() const { return State != EHollowState::Gone; }

    float Hp = 40.f;
    UPROPERTY(Replicated) bool bUndead = false;
    UPROPERTY(Replicated) EHollowState State = EHollowState::Idle;
    UPROPERTY(Replicated) float WindupT = 0.f;   // counts up during a windup (automation reads it to dodge)
    bool bAwake = false;

    // automation and the range: hold fire (so a fight can be staged beat by beat)
    bool bHoldFire = false;

    UFUNCTION(NetMulticast, Unreliable) void Multi_Hit(bool bMelee);
    UFUNCTION(NetMulticast, Reliable) void Multi_Cracked();
    UFUNCTION(NetMulticast, Reliable) void Multi_Break(bool bReleased);

protected:
    void DrawHitZones() const;
    float ZoneBulk = 1.f;        // a stouter kind has thicker zones
    float LimpT = 0.f;           // host: seconds left of a leg wound
    virtual void Think(float DeltaSeconds);       // host: the brain
    void Break(bool bReleased);
    bool Sees(const AFirebirdCharacter* P) const;
    // Kinds of Hollow (Hound, Bellkeeper, Titan) reuse the shell, its parts and its timers.
    void Draw(float DeltaSeconds);        // everyone: the look of the current state
    void Throw(AFirebirdCharacter* Target);
    AFirebirdCharacter* NearestPlayer(float& OutDist) const;
    void SetSeams(const FLinearColor& Color, float Emissive, float LightIntensity);
    void ResetArms();
    void BuildShell();

    UPROPERTY() UStaticMeshComponent* Torso;
    UPROPERTY() UStaticMeshComponent* Head;
    UPROPERTY() UStaticMeshComponent* ArmL;
    UPROPERTY() UStaticMeshComponent* ArmR;
    UPROPERTY() UStaticMeshComponent* Seam;
    UPROPERTY() UPointLightComponent* Core;
    UPROPERTY() UMaterialInstanceDynamic* ShellMat;
    UPROPERTY() UMaterialInstanceDynamic* SeamMat;
    UPROPERTY() UAnimSequence* ArtIdle;
    UPROPERTY() UAnimSequence* ArtWalk;
    UPROPERTY() UAnimSequence* ArtWindup;
    UPROPERTY() UAnimSequence* ArtCracked;
    UPROPERTY() UAnimSequence* ArtRelease;
    bool bArtShell = false;
    bool bArtWalking = false;
    bool bArtReleased = false;

    float AttackCooldown = 1.5f;
    float StrafeT = 0.f;
    float StrafeDir = 1.f;
    float FlashT = 0.f;
    float CrackT = 0.f;
    float GoneT = 0.f;
    float Bob = 0.f;
    bool bBrokenFx = false;
    EHollowState LastDrawnState = EHollowState::Idle;
};
