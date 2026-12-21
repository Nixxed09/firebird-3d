#pragma once

#include "CoreMinimal.h"
#include "FBHollowAnim.h"
#include "FBTactics.h"
#include "GameFramework/Character.h"
#include "Hollow.generated.h"

class UPointLightComponent;
class UNiagaraComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class AFirebirdCharacter;

UENUM()
enum class EHollowState : uint8 { Idle, Chase, Windup, Cracked, Gone };

// One piece of a Hollow's body as a shot sees it: a capsule between two bones.
struct FFBHitZone
{
    FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
    float Radius = 0.f;
    FName Part;   // head, body, arm, leg, ember
    int32 Anchor = INDEX_NONE;   // skeletal bone index for cosmetic marks
};

// Which Blender body a kind wears (art/source/bad_guys), and how far one walk cycle carries it.
struct FFBBody
{
    const TCHAR* Mesh = TEXT("SK_FB_Husk");
    const TCHAR* Clips = TEXT("Husk");
    FLinearColor Glow = FLinearColor(.9f, .04f, .06f);
    float FwdMetres = 2.f, SideMetres = 1.24f;
    const TCHAR* Folder = TEXT("/Game/Firebird/BadGuys");
    bool bMan = false;       // a Rebuilder: cloth and leather, and no light in him but his torch's
    float Coals = 0.f;       // how hot the fire he carries behind a grate burns
};

// What a Rebuilder carries. The first is the Torchman, who throws fire; the Warden shoots.
UENUM()
enum class EFBKit : uint8 { Torch, Rifle };

// Cultural / underworld faction identity for 3-way turf wars & Underground Ant-Kin clashes (docs/CAMPAIGN_DESIGN.md).
UENUM()
enum class EFBFaction : uint8 { Rebuilder = 0, StreetCrew = 1, Syndicate = 2, AntKin = 3 };

// What a Hollow makes of the player it is after, this frame (host).
struct FFBSense
{
    AFirebirdCharacter* P = nullptr;
    FFBKnown* Known = nullptr;
    FVector To = FVector::ZeroVector;    // to where it believes you are (exact while it can see you)
    FVector Dir = FVector::ForwardVector;
    float Dist = 0.f;
    float Lost = 0.f;                    // seconds since anyone saw you
    bool bSees = false;
};

// A Hollow: an ash shell the Overseers filled with red mercury (STYLE_GUIDE).
// It keeps its distance and throws mercury embers. Every throw has a 0.65 s
// tell: it stops, raises its arms and its seams flare crimson (contract E4).
// Hurt it below a third and the shell CRACKS: it staggers, light leaks gold
// through the seams, and for a few seconds the Ember Fist can release it.
// Shooting a cracked Hollow still breaks it, but only a release heals you.
//
// The brain (host only): it needs to see or hear you, remembers where, and shares that with the
// others (FBTactics). It finds its way round walls, takes cover when hurt, comes at you from the
// side, waits its turn to attack, and at higher Skill leads its throws and hops out of your aim.
// Every throw still has its tell, so every throw still has an answer.
//
// Multiplayer: every computer draws its tell, crack and release from the replicated state.
UCLASS()
class FIREBIRD_API AHollow : public ACharacter
{
    GENERATED_BODY()

public:
    AHollow();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UPROPERTY(EditAnywhere, Category = "Hollow") float MaxHp = 40.f;        // v2 imp
    UPROPERTY(EditAnywhere, Category = "Hollow") float CrackBelow = 15.f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float CrackTime = 2.6f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float WindupTime = 0.65f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float Speed = 360.f;       // v2: 1.7 cells/s
    UPROPERTY(EditAnywhere, Category = "Hollow") float WakeRange = 2600.f;
    UPROPERTY(EditAnywhere, Category = "Hollow") float EmberSpeed = 1400.f; // v2: 7 cells/s
    // The ash shell's tint (fallback for old stone bodies) and dyed leather/coat tint for Rebuilder crews (STYLE_GUIDE 2026-12-16).
    FLinearColor ShellTint = FLinearColor(.092f, .076f, .064f);
    FLinearColor CoatTint = FLinearColor(1.f, 1.f, 1.f);
    float CoatScorch = 0.f;   // 0 = clean weathered coat, >0 = ash-scorched Rebuilder crew (Horde)
    int32 Skill = 0;          // 0 = the first lesson, 1 = works as a team, 2 = leads its throws and pins you down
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
    virtual bool HoldsEmber() const { return State == EHollowState::Windup && !bUndead && Kit == EFBKit::Torch; }
    FVector EmberHand() const;

    // it heard the fight: hunts you even without a line of sight (v2: gunfire wakes demons)
    void Alert();
    virtual bool FireInHand() const { return HoldsEmber(); }   // fire shows in the hand while it winds up
    // host, right after spawning: a Warden aims longer and his shot flies faster
    void Arm(EFBKit With);
    UPROPERTY(Replicated) EFBKit Kit = EFBKit::Torch;
    void SetFaction(EFBFaction NewFaction);
    bool IsRivalOf(const AHollow* Other) const;
    UPROPERTY(Replicated) EFBFaction Faction = EFBFaction::Rebuilder;
    static bool MenMade();   // the men are built on this PC, not kept in git (art/source/torch_men)
    static bool PeopleMade();   // the Titan, the bell officer, the buried and the Firebird, dressed like the torch men
    // the drawn body
    virtual FFBBody Body() const;
    virtual EFBAct CurrentAct(float& Pinned) const;   // Pinned 0..1 holds the clip at that point, -1 lets it run
    virtual void PlayWindupTell();                    // signature 3D audio tell per enemy kind (L4D2-style readability)
    virtual FVector2f LookAngles() const;
    bool HasSpot() const { return Tactic == EFBTactic::Cover || Tactic == EFBTactic::Flank || Tactic == EFBTactic::Guard; }
    bool IsCracked() const { return State == EHollowState::Cracked; }
    bool IsAlive() const { return State != EHollowState::Gone; }

    float Hp = 40.f;
    bool bRaider = false; // Host directs this Hollow toward the Furnace core.
    UPROPERTY(Replicated) bool bUndead = false;
    UPROPERTY(Replicated) EHollowState State = EHollowState::Idle;
    UPROPERTY(Replicated) float WindupT = 0.f;   // counts up during a windup (automation reads it to dodge)
    bool bAwake = false;
    UPROPERTY(Replicated) EFBTactic Tactic = EFBTactic::Press;
    UPROPERTY(Replicated) uint8 Worn = 0;        // 0 whole .. 255 nearly broken: how far the cracks have spread
    int32 ImpactMarkCount() const { return ImpactMarks.Num(); }
    FVector Spot = FVector::ZeroVector;          // host: the cover, flank or guard post it is using
    int32 Dodges = 0, CoversTaken = 0, Flanks = 0, BlindThrows = 0;   // host: what it has done (the bot checks)
    float LastLead = 0.f;                        // host: how far ahead of you the last throw was aimed, in cm

    // automation and the range: hold fire (so a fight can be staged beat by beat)
    bool bHoldFire = false;
    // hired street-crew flanker from a mid-battle Syndicate Offer: hunts rival factions, never shoots players
    bool bMercenaryAlly = false;

    UFUNCTION(NetMulticast, Unreliable) void Multi_Hit(bool bMelee, FVector_NetQuantize At, FVector_NetQuantizeNormal Dir, FName Part = NAME_None);
    UFUNCTION(NetMulticast, Reliable) void Multi_Cracked();
    UFUNCTION(NetMulticast, Reliable) void Multi_Break(bool bReleased, FVector_NetQuantizeNormal HitDir, float HitForce, FName Part = NAME_None);

protected:
    UPROPERTY(ReplicatedUsing=ApplyImpactMarks) TArray<FVector_NetQuantize10> ImpactMarks;
    UFUNCTION() void ApplyImpactMarks();
    void DrawHitZones() const;
    float ZoneBulk = 1.f;        // a stouter kind has thicker zones
    float LimpT = 0.f;           // host: seconds left of a leg wound
    FVector HitAt = FVector::ZeroVector;          // host: where the shot being counted landed
    FName HitPart = NAME_None;                    // host: which hit-zone bone was struck (head/body/arm/leg/ember)
    FVector LastHitDir = FVector::ForwardVector;  // host: direction of the killing blow for ragdoll impulse
    float LastHitForce = 380.f;                   // host: impulse magnitude for ragdoll launch
    bool bRagdolled = false;
    virtual void Think(float DeltaSeconds);       // host: the brain
    void Break(bool bReleased);
    bool Sees(const AFirebirdCharacter* P) const;
    bool SeesActor(const AActor* Other) const;
    AHollow* NearestRival(float& OutDist) const;
    void ThrowAtActor(AActor* Target);
    AFirebirdCharacter* NearestPlayer(float& OutDist) const;

    // thinking, shared by every kind
    bool Sense(FFBSense& S, float DeltaSeconds);
    bool Go(const FVector& Goal, float DeltaSeconds, float Pace = 1.f);   // walks there, round things; true once there
    bool Sidle(const FVector& Way, float Pace);                           // a step that will not walk off a ledge
    void Face(float Yaw, float DeltaSeconds, float Quick);
    bool ClearThrow(const FFBSense& S) const;                             // no friend in the way
    bool UnderAim(const FFBSense& S) const;
    void TryDodge(const FFBSense& S, float DeltaSeconds);
    void Fight(const FFBSense& S, float DeltaSeconds);
    void Swarm(const FFBSense& S, float DeltaSeconds);
    void Choose(const FFBSense& S);
    void BeginWindup();
    void Throw(AFirebirdCharacter* Target);

    // drawing, on every computer
    virtual void Draw(float DeltaSeconds);
    void SetSeams(const FLinearColor& Color, float Emissive);
    static constexpr float FlameScale = .12f;   // NS_Fire_Small is a campfire
    void BuildShell();
    UPROPERTY() UPointLightComponent* Core;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Coats;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GlowCoat;
    UPROPERTY() TObjectPtr<UFBHollowAnim> Anim;
    UPROPERTY() TObjectPtr<UNiagaraComponent> Flame;       // a real fire: on the torch, or in a hand about to throw
    bool bDressedUndead = false;
    bool bMan = false;
    EFBKit DressedKit = EFBKit::Torch;
    EFBFaction DressedFaction = EFBFaction::Rebuilder;
    float SmoulderT = 0.f;
    bool bReleasedLook = false;
    float ThrowT = 0.f;          // the follow-through still showing
    float LastWindupT = 0.f;
    int32 LastStep = 0;

    float AttackCooldown = 1.5f;
    float StrafeT = 0.f;
    float StrafeDir = 1.f;
    float CrackT = 0.f;
    float GoneT = 0.f;
    float Bob = 0.f;
    EHollowState LastDrawnState = EHollowState::Idle;

    // host: memory between frames
    float SeeT = 0.f;            // how long it has had you in view: it needs a moment to react
    float TacticT = 0.f;
    float HideT = 0.f;
    float DodgeT = 2.f;
    float CoverRestT = 0.f;
    bool bBlind = false;         // throwing at where you were
    FVector Heading = FVector::ForwardVector;
    TArray<FVector> Path;
    FVector PathGoal = FVector::ZeroVector;
    int32 PathAt = 0;
    float RouteT = 0.f, StuckT = 0.f, SlipT = 0.f, SlipSide = 1.f;
    TWeakObjectPtr<AHollow> Shielded;    // the cracked friend it is shielding
};
