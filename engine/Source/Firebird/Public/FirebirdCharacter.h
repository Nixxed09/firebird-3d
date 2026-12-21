#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "FBWeapons.h"
#include "FBHeroes.h"
#include "FirebirdCharacter.generated.h"

class UCameraComponent;
class UPointLightComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class AHollow;

// What the player is pressing this frame. Real input fills it from the
// keyboard and mouse (ReadInput); automation fills it directly, so a scripted
// run goes through exactly the same movement and combat code as a player.
USTRUCT()
struct FFirebirdInput
{
    GENERATED_BODY()
    FVector2D Move = FVector2D::ZeroVector;   // x = right, y = forward, each -1..1
    FVector2D Look = FVector2D::ZeroVector;   // degrees this frame: yaw, pitch
    bool bJump = false;        // pressed this frame
    bool bDash = false;        // pressed this frame
    bool bCrouchHeld = false;
    bool bCrouchPressed = false;
    bool bFireHeld = false;
    bool bFirePressed = false; // pressed this frame (a click fires at once; holding fans slower)
    bool bAimHeld = false;     // right mouse / LT: down the sights
    bool bReload = false;      // pressed this frame
    bool bBell = false;
    bool bFist = false;        // pressed this frame
    bool bUse = false;         // pressed this frame: take the weapon in front of you
    bool bPing = false;        // pressed this frame: co-op world ping (G / Middle-Mouse)
    bool bSalute = false;      // pressed this frame: ring hand-bell salute (T / B)
    bool bThrow = false;       // pressed this frame: throw 1890s Brass Tinder-Bomb (X / 4 / DPad-Right)
    int32 Slot = 0;            // 1..3: switch to that weapon slot
    int32 Cycle = 0;           // +1 / -1: the next or previous weapon
};

// The Firebird: the player. Doom-fast movement with modern tech (FUN_AUDIT
// "feel in the hands"): coyote time and jump buffering, the Ember Dash (two
// charges, works in the air), and a slide out of a run or a dash. The Spark
// Caster shoots; the Ember Fist punches, and on a cracked Hollow it RELEASES
// the light inside, which heals the Firebird (push-forward combat, contract C2).
//
// Multiplayer (home LAN co-op, 1-4 players): the owning computer runs its own
// movement (dash, slide and coyote stay instant; the host accepts the position,
// fine on a home network), and the host owns everything that matters between
// players: Hollows, damage, health, sparks and heals. Shots and punches show
// at once on the shooter's screen and are checked by the host. Other players
// see a Firebird figure in the player's colour.
enum class EFBChamber : uint8 { Empty, Live, Spent };
// a fired case falling past your view, in the view's own space
struct FFBLooseCase
{
    FVector At = FVector::ZeroVector, Speed = FVector::ZeroVector, Spin = FVector::ZeroVector;
    FQuat Turn = FQuat::Identity;
    float T = -1.f;
};

UCLASS()
class FIREBIRD_API AFirebirdCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    AFirebirdCharacter();

    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void Landed(const FHitResult& Hit) override;
    virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
    virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    // ---- tuning (cm, seconds) -------------------------------------------------
    UPROPERTY(EditAnywhere, Category = "Feel") float RunSpeed = 1000.f;          // v2: 5 cells/s
    UPROPERTY(EditAnywhere, Category = "Feel") float JumpSpeed = 640.f;
    UPROPERTY(EditAnywhere, Category = "Feel") float Gravity = 1.6f;
    UPROPERTY(EditAnywhere, Category = "Feel") float CoyoteTime = 0.12f;
    UPROPERTY(EditAnywhere, Category = "Feel") float JumpBufferTime = 0.12f;
    UPROPERTY(EditAnywhere, Category = "Feel") float DashSpeed = 2300.f;
    UPROPERTY(EditAnywhere, Category = "Feel") float DashTime = 0.16f;
    UPROPERTY(EditAnywhere, Category = "Feel") float DashExitSpeed = 1150.f;
    UPROPERTY(EditAnywhere, Category = "Feel") int32 DashCharges = 2;
    UPROPERTY(EditAnywhere, Category = "Feel") float DashRecharge = 1.1f;
    UPROPERTY(EditAnywhere, Category = "Feel") float SlideMinSpeed = 600.f;
    UPROPERTY(EditAnywhere, Category = "Feel") float SlideBoost = 1300.f;
    UPROPERTY(EditAnywhere, Category = "Feel") float SlideMaxTime = 1.1f;
    UPROPERTY(EditAnywhere, Category = "Feel") float Fov = 100.f;

    // Weapon numbers live in the table in FBWeapons.cpp. These two follow the weapon in hand.
    int32 DrumSize = 6;
    float AimZoom = 0.72f;
    UPROPERTY(EditAnywhere, Category = "Combat") float FistInterval = 0.42f;
    UPROPERTY(EditAnywhere, Category = "Combat") float FistRange = 190.f;
    UPROPERTY(EditAnywhere, Category = "Combat") float ReleaseHeal = 20.f;
    UPROPERTY(EditAnywhere, Category = "Combat") int32 ReleaseSparks = 6;   // a release refills ammo too (push forward)

    // ---- replicated state (the host owns it) ----------------------------------
    UPROPERTY(Replicated) float Health = 100.f;
    UPROPERTY(Replicated) bool bDead = false;
    UPROPERTY(Replicated) int32 Sparks = 50;
    UPROPERTY(Replicated) int32 HallScore = 0;
    bool bSavedPlayResult = false;
    void SavePlayResult();
    // Two bits per wave. Each player can build a different set in the same run.
    UPROPERTY(Replicated) uint8 Blessings = 0;
    UPROPERTY(Replicated) float BellReadyAt = 0.f;
    UPROPERTY(Replicated) int32 BellHits = 0;
    int32 Choice(int32 Wave) const { return Wave >= 1 && Wave <= 3 ? (Blessings >> (2*(Wave-1))) & 3 : 0; }
    int32 Rank(int32 Kind) const { return (Choice(1)==Kind)+(Choice(2)==Kind)+(Choice(3)==Kind); }
    float LoadDuration() const { return FMath::Max(.35f, Weapon().Reload * FBWeapons::RarityReload(Held[Slot].Rarity) * FBHeroes::Get(HeroIndex).ReloadMult - .2f * Rank(1)); }
    float BellDuration() const { return FMath::Max(2.5f, 7.5f - FBHeroes::Get(HeroIndex).BellBonus - 1.5f * Rank(2)); }
    float RescueHealth() const { return ReleaseHeal + FBHeroes::Get(HeroIndex).HealBonus + 10.f * Rank(3); }
    float BellRemaining() const;
    void GrantBlessing(int32 Wave, int32 Kind);
    UFUNCTION(Server, Reliable) void Server_Blessing(int32 Wave, int32 Kind);
    UFUNCTION(Server, Reliable) void Server_DeckAction(uint8 Action, uint32 Serial);
    double AllyHintAt = -100.;
    UFUNCTION(Server, Reliable) void Server_PartyPress(int32 Serial, int32 Button, int32 Beat);
    UFUNCTION(Server, Reliable) void Server_RingBell(FVector_NetQuantize Origin, FRotator Aim, const TArray<class AHollow*>& Seen);
    void RingBell();
    TMap<class AHollow*, int32> BellContacts(const FVector& Origin, const FRotator& Aim) const;
    UFUNCTION(NetMulticast, Unreliable) void Multi_Bell(FVector_NetQuantize Origin, FRotator Aim);
    float BellAnim = 0.f;
    float LoadLength = 1.05f;
    UPROPERTY(Replicated) int32 PlayerIndex = 0;   // 0..3: colour and name (P1..P4)
    UPROPERTY(ReplicatedUsing = OnRep_HeroIndex) uint8 HeroIndex = 0;  // 0..19: Nix, animals, people, archetypes (FBHeroes)
    UFUNCTION() void OnRep_HeroIndex();
    UFUNCTION(Server, Reliable) void Server_SetHero(uint8 Index);
    // Whose rules this match plays by (FBPlayStyles). The host sets it on everyone; 1.0 is the locked game.
    UPROPERTY(ReplicatedUsing = OnRep_PlayStyle) float StyleRun = 1.f;
    UPROPERTY(ReplicatedUsing = OnRep_PlayStyle) float StyleDash = 1.f;
    UPROPERTY(Replicated) uint8 StyleId = 0;
    UFUNCTION() void OnRep_PlayStyle();
    void SetPlayStyle(int32 Id);   // host only
    void ApplyPlayStyle();
    void ApplyHeroTraits(bool bRestoreHealth = false);
    // Shared by the view, body and cached weapons of this holder only.
    UMaterialInstanceDynamic* GunFinish(bool bMetal);
    FLinearColor HeroColor() const { return FBHeroes::Get(HeroIndex).Coat; }
    const TCHAR* HeroName() const { return FBHeroes::Get(HeroIndex).Name; }
    float MaxHealth = 100.f;
    int32 MaxSparks = 200;

    // ---- weapons: three slots, the sixgun always in the first ---------------------
    UPROPERTY(Replicated) FFBHeld Held[FBWeapons::Slots];
    UPROPERTY(Replicated) uint8 Slot = 0;        // the owner decides and shows it at once
    const FFBWeaponDef& Weapon() const { return FBWeapons::Get(Held[Slot].Kind); }
    uint8 WeaponKind() const { return Held[Slot].Kind; }
    // host: put a weapon in a slot. Returns the slot, and what had to be dropped for it.
    int32 GiveWeapon(uint8 Kind, uint8 Rarity, bool bEquip, FFBHeld& OutDropped);
    void ResetWeapons();                         // host: back to just the sixgun
    void Equip(int32 To);                        // owner
    class AFBWeaponPickup* NearPickup() const;   // the weapon you would take by pressing use
    int32 Loaded[FBWeapons::Slots] = { 6, 0, 0 };   // rounds in each gun (the one in hand is Drum)
    float EquipT = 0.f;                          // >0 while the new weapon comes up
    float DrawnFor = 10.f;                       // seconds since this weapon came to hand
    float CritMarker = 0.f;                      // >0: that one hit a weak spot
    int32 WeakHits = 0;
    int32 RicochetHits = 0;
    int32 SaluteCount = 0;
    float AirTime = 0.f;
    float LanternHealAccum = 0.f;
    float DamageDealt = 0.f;
    void IgniteNearestLantern(const FVector& Near);   // Dawnheart Lantern Ward: lights nearest unlit streetlamp
    static const TCHAR* DayNightPairMap(const UWorld* World);
    class USkeletalMeshComponent* HeldRig() const { USkeletalMeshComponent* const* R = ViewRigs.Find(WeaponKind()); return R ? *R : nullptr; }
    FVector2D SightError() const;   // how far the rear and front sights are from the crosshair, in degrees
    float ViewClimb() const { return RecoilOwed.X; }
    struct FDamageNumber { FVector At; float Amount; float T; bool bWeak; bool bBroke; TWeakObjectPtr<AActor> Target; };
    TArray<FDamageNumber> DamageNumbers;         // the HUD draws them

    // ---- local state the HUD and automation read ------------------------------
    int32 Drum = 6;                   // crystals loaded in the drum (drawn from Sparks)
    float ReloadT = 0.f;              // >0 while reloading (seconds left)
    float SpreadDeg = 0.f;            // current cone, for the crosshair
    float AimBlend = 0.f;             // 0 hip .. 1 down the sights
    bool IsReloading() const { return ReloadT > 0.f; }
    float DashCharge = 2.f;           // fractional: 1.6 = one ready, the second 60% back
    bool bSliding = false;
    float DamageFlash = 0.f;
    float HitMarker = 0.f;            // >0: a shot landed (confirmed by the host)
    float KillMarker = 0.f;           // >0: something broke
    float ReleaseFlash = 0.f;         // >0: a release just healed you
    float LastReleaseHeal = 0.f;
    FVector LastHurtFrom = FVector::ZeroVector;
    TWeakObjectPtr<AActor> LastHurtBy;   // the arrow follows them while it shows; else it points at LastHurtFrom
    float HurtDirT = 0.f;

    // Stratum -2 ("The Sunken Vault") voluntary dread & Buried Stalker grab-and-drag state
    float VaultDread = 0.f;                        // 0..1 depth + Stalker proximity dread gradient
    UPROPERTY(Replicated) float VaultTakenT = 0.f; // 0..1 active drag blackout progress
    UPROPERTY(Replicated) float VaultRescueRemaining = 0.f; // >0 in co-op while pinned in Taken Alcove (20 s)

    // automation: when true, ReadInput is skipped and Input is what the driver set
    bool bAutoDriven = false;
    // test runs point at the menus with these (screen pixels; X below zero means no pointer)
    FVector2D MenuTestMouse = FVector2D(-1, -1);
    bool bMenuTestClick = false;
    FFirebirdInput Input;

    // feel and co-op numbers for proofs
    int32 CoyoteJumps = 0;
    int32 BufferedJumps = 0;
    int32 Dashes = 0;
    int32 Slides = 0;
    int32 Releases = 0;
    int32 ConfirmedHits = 0;
    int32 Breaks = 0;
    float TimeSinceGrounded = 0.f;

    FVector Checkpoint = FVector(200.f, 0.f, 120.f);
    float CheckpointYaw = 0.f;

    // host only: damage from a Hollow's ember (or a fall)
    float ProtectedUntil = 0.f;
    void Hurt(float Amount, const FVector& From, AActor* By = nullptr);   // By: who did it, so the hit arrow can follow them
    // a cracked Hollow the fist can release from here, looking that way
    AHollow* ReleaseTarget() const;
    AHollow* ReleaseTargetFrom(const FVector& From, const FVector& Look) const;
    // a game controller: stick dead zone, which device is in use, right-stick look speed (degrees/second at full tilt)
    static FVector2D PadStick(class APlayerController* PC, const FKey& X, const FKey& Y, float Dead = 0.18f);
    void NotePadUse(class APlayerController* PC, class UFirebirdSession* S);
    static constexpr float PadYawSpeed = 230.f;
    static constexpr float PadPitchSpeed = 160.f;
    // About 21 cm per revolution at 800 DPI. Sensitivity 0.8 retains the original speed.
    static constexpr float MouseDegPerCount = 0.055f;
    float HorizontalSpeed() const;
    uint32 GetBodyPunchSerial() const { return BodyPunchSerial; }
    uint32 GetBodyShotSerial() const { return BodyShotSerial; }
    const USceneComponent* GetBodyGun() const { return BodyGun; }
    bool ShowsBodyWeapon(uint8 Kind) const { return BodyGun && ShownBody == Kind && BodyRoots.Contains(Kind); }
    // the owning computer puts its Firebird somewhere (movement is owned there)
    void TeleportOwned(const FVector& To, float Yaw);

    static FLinearColor PlayerColor(int32 Index);

    UPROPERTY(VisibleAnywhere) UCameraComponent* Camera;

    // ---- network --------------------------------------------------------------
    UFUNCTION(Server, Reliable) void Server_Fire(FVector_NetQuantize Eye, FRotator Aim, uint8 FromSlot, uint8 Seed);
    UFUNCTION(Server, Reliable) void Server_Equip(uint8 To);
    UFUNCTION(Server, Reliable) void Server_Take(class AFBWeaponPickup* Pickup);
    UFUNCTION(Client, Reliable) void Client_Equip(uint8 To);
    UFUNCTION(Client, Reliable) void Client_ShotHit(AActor* Target, FVector_NetQuantize At, float Amount, bool bWeak, bool bBroke);
    UFUNCTION(Client, Reliable) void Client_Push(FVector Velocity);   // a blast lifts you: movement is owned there
    UFUNCTION(Server, Reliable) void Server_Punch(FVector_NetQuantize Eye, FVector_NetQuantizeNormal Look);
    UFUNCTION(Server, Reliable) void Server_Fell();
    UFUNCTION(Server, Reliable) void Server_Respawned();
    UFUNCTION(Client, Reliable) void Client_SendTo(FVector_NetQuantize To, float Yaw);   // the host moves you: a mission starts over
    UFUNCTION(Client, Reliable) void Client_HitConfirm(bool bBroke);
    UFUNCTION(Client, Reliable) void Client_Released(float Heal);
    UFUNCTION(Client, Reliable) void Client_SharedLight(float Heal);
    UFUNCTION(Client, Reliable) void Client_Hurt(float Amount, FVector_NetQuantize From, AActor* By);
    UFUNCTION(NetMulticast, Unreliable) void Multi_ShotFx(FVector_NetQuantize Eye, FRotator Aim, uint8 Kind, uint8 Seed);
    UFUNCTION(NetMulticast, Unreliable) void Multi_RicochetFx(FVector_NetQuantize From, FVector_NetQuantize To);
    UFUNCTION(Server, Unreliable) void Server_DashPulse(FVector_NetQuantize At, FVector_NetQuantizeNormal Dir);
    UFUNCTION(NetMulticast, Unreliable) void Multi_DashPulse(FVector_NetQuantize At);
    UFUNCTION(Server, Unreliable) void Server_Ping(FVector_NetQuantize At, const FString& Label, bool bDanger);
    UFUNCTION(NetMulticast, Unreliable) void Multi_Ping(FVector_NetQuantize At, const FString& Label, bool bDanger, int32 BySeat);
    UFUNCTION(Server, Unreliable) void Server_Salute();
    UFUNCTION(NetMulticast, Unreliable) void Multi_Salute(int32 BySeat, uint8 LineIndex, bool bHarmony);
    UFUNCTION(Server, Reliable) void Server_RespondOffer(bool bAccept);
    UFUNCTION(Server, Reliable) void Server_ThrowTinder(FVector_NetQuantize Eye, FVector_NetQuantizeNormal AimDir);
    UFUNCTION(NetMulticast, Unreliable) void Multi_Punch();
    float HarmonyUntil = 0.f;
    float PingCooldown = 0.f;
    float SaluteCooldown = 0.f;
    float TinderCooldown = 0.f;

private:
    friend class AFBSunBolt;
    friend class UFirebirdAutomation; // inspect the actual cached view and body models
    friend class AEmberProjectile;   // a thrown Tinder Bomb hurts rivals in Duel and Free for All
    bool DuelHit(AActor* Other, float Amount, const FVector& At = FVector::ZeroVector, bool bWeak = false);
    void BlastAt(const FVector& At, const FFBWeaponDef& D, uint8 Rarity);   // host
    void ReadInput();
    bool IsAiming() const;
    void DoJump();
    void StartDash();
    void EndDash();
    void StartSlide();
    void EndSlide();
    void TickWeapon(float DeltaSeconds, const FFirebirdInput& I);   // FirebirdWeapons.cpp
    void FireSpark();
    void ApplyHeld();               // the slot in hand changed: load its numbers and show it
    void TickRecoil(float DeltaSeconds, const FFirebirdInput& I);
    FVector2D AimAssist(const FVector2D& Stick, FVector2D Look, float DeltaSeconds);
    void CountDamage(AActor* Target, const FVector& At, float Amount, bool bWeak, bool bBroke);
    void StartReload();
    void FinishReload();
    void UpdateWeapon(float DeltaSeconds);
    // the sixgun's works (FBSixgun.cpp)
    void BuildSixgunView(USceneComponent* Root, TArray<UStaticMeshComponent*>& Parts);
    void BuildSixgunHand(USceneComponent* To, TArray<TObjectPtr<UStaticMeshComponent>>& Hand, TArray<UStaticMeshComponent*>& Parts);
    int32 ChamberAt(float Degrees) const;
    void SetChamber(int32 Index, EFBChamber What);
    void SyncChambers(EFBChamber Rest);
    void SixgunShot();
    float PlanSixgunLoad();          // how long it will take: fewer rounds, less time
    void TickSixgunLoad();
    void DropCase();
    FVector2D PoseSixgun(float DeltaSeconds);
    void Punch();
    void ThrowTinder();
    void DoPing();
    void DoSalute();
    void UpdateView(float DeltaSeconds);
    void UpdateBody(float DeltaSeconds);
    void Hitstop(float RealSeconds);
    void ShotFx(const FVector& Muzzle, const FVector& Eye, const FRotator& Aim, const FFBWeaponDef& D, uint8 Seed);
    void ImpactFx(const FVector& Impact, const FVector& Normal, bool bHitHollow, float Scale);
    FVector DrawnMuzzle() const;
    USceneComponent* ViewWeapon(uint8 Kind);   // builds it the first time it is needed
    void BuildSights(uint8 Kind, USceneComponent* Root, TArray<class UPrimitiveComponent*>& Out);
    void PoseWeapon(float DeltaSeconds);
    void BuildViewModel();
    void BuildBody();
    void TintViewHands();

    UPROPERTY() UStaticMeshComponent* GunBody;     // the frame (non-null once the viewmodel is built)
    UPROPERTY() USceneComponent* GunPivot;          // the grip: recoil and sway turn around it
    UPROPERTY() UStaticMeshComponent* GunCylinder;  // turns one chamber per shot
    UPROPERTY() UStaticMeshComponent* GunHammer;
    UPROPERTY() UStaticMeshComponent* GunTrigger;
    UPROPERTY() UStaticMeshComponent* GunGate;
    UPROPERTY() UStaticMeshComponent* GunRod;
    UPROPERTY() UStaticMesh* RoundMesh;
    UPROPERTY() UStaticMesh* CaseMesh;
    UPROPERTY() TArray<UStaticMeshComponent*> LooseCases;
    TArray<FFBLooseCase> Loose;
    EFBChamber ChamberHas[6] = {};
    int32 NextCase = 0, LoadOut = 6, LoadIn = 6, LoadDone = 0, LoadEjected = 0;
    UPROPERTY() USceneComponent* MuzzlePoint;
    UPROPERTY() TArray<UStaticMeshComponent*> Chambers;
    UPROPERTY() UStaticMeshComponent* HandBell;
    int32 ShownBlessings = -1;
    UPROPERTY() UStaticMeshComponent* Fist;
    UPROPERTY() UPointLightComponent* MuzzleLight;
    UPROPERTY() UPointLightComponent* FistLight;
    UPROPERTY() USceneComponent* ViewRig;
    // the figure other players see
    UPROPERTY() USceneComponent* Body;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> HeroProps;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> GunEnamel;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> GunMetal;
    void RefreshGunFinish();
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ViewGloves;
    // the sixgun's own gloved hands, piece by piece: body, index1, index2, thumb1, thumb2 (FBSixgun.cpp)
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GloveR;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GloveL;
    UPROPERTY() TObjectPtr<USceneComponent> GloveLRoot;
    UPROPERTY() TObjectPtr<USceneComponent> GloveRRoot;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ViewSleeves;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ViewCuffs;
    bool bHeroSynced = false;
    // the revolver in the figure's right hand (teammates see it; hidden while down)
    UPROPERTY() USceneComponent* BodyGun;
    UPROPERTY() USceneComponent* BodyMuzzle;
    void BuildBodyGun();
    void UpdateBodyGun();
    USceneComponent* BodyWeapon(uint8 Kind);

    // the models, one per kind, built when first held
    UPROPERTY() TMap<uint8, USceneComponent*> ViewRoots;
    UPROPERTY() TMap<uint8, USceneComponent*> SightLeaves;   // fold-up rear sights
    UPROPERTY() TMap<uint8, USceneComponent*> SightFronts;
    UPROPERTY() TMap<uint8, class USkeletalMeshComponent*> ViewRigs;
    UPROPERTY() TMap<uint8, USceneComponent*> BodyRoots;
    uint8 ShownView = 254, ShownBody = 254;
    bool bScopeHidden = false;
    UPROPERTY() class UPointLightComponent* ViewFill = nullptr;
    float ViewFillFull = 0.f;
    FFBHeld InHand;                  // what ApplyHeld last loaded
    int32 InHandSlot = -1;
    int32 PendingSlot = 0;
    FFBHeld LoadedFor[FBWeapons::Slots];
    float CycleT = -1.f;             // seconds into the lever or bolt cycle; below 0 = at rest
    FVector2D RecoilOwed = FVector2D::ZeroVector;     // climb still to come back (pitch, yaw)
    FVector2D RecoilPending = FVector2D::ZeroVector;  // kick not yet shown
    float SinceShot = 10.f;
    uint8 ShotSeed = 0;
    float ServerShotAt = -10.f;
    TWeakObjectPtr<AActor> AssistTarget;
    FVector2D AssistLast = FVector2D::ZeroVector;

    float JumpBuffer = 0.f;
    bool bJumpConsumed = false;
    float DashT = 0.f;            // >0 while dashing
    FVector DashDir = FVector::ForwardVector;
    float SlideT = 0.f;
    float TrailParticles = 0.f;
    float SparkCooldown = 0.f;
    float FistCooldown = 0.f;
    float FistAnim = 0.f;         // 1 -> 0 over a punch
    // weapon animation springs (degrees / cm and their velocities)
    float KickPitch = 0.f, KickPitchV = 0.f;
    float KickBack = 0.f, KickBackV = 0.f;
    FVector2f Sway = FVector2f::ZeroVector, SwayV = FVector2f::ZeroVector;
    FVector2D LookForView = FVector2D::ZeroVector;
    float DrumFrom = 0.f, DrumTarget = 0.f;   // the cylinder, degrees
    float HammerT = 1.f;          // 0 just fell .. 1 cocked
    float DrawT = 0.f;            // 0 -> 1 as the gun comes up
    float Bloom = 0.f;
    float PadTurnBoost = 0.f;     // grows while the right stick is held at full tilt
    TWeakObjectPtr<APlayerController> InputOwner;
    bool bMenuInput = false;
    bool bWaitForMenuRelease = false;
    static constexpr float RunAcceleration = 9500.f;
    static constexpr float RunBraking = 6500.f;
    int32 ReloadClicks = 0;
    float FireQueued = 0.f;       // a click that came a moment early fires the instant it can
    bool bFireWasHeld = false;
    float FovKick = 0.f;
    float Shake = 0.f;
    FVector ShakeOffset = FVector::ZeroVector;
    float CamZ = 70.f;            // camera height over the capsule centre, smoothed
    float CamRoll = 0.f;
    float BobPhase = 0.f;
    float HitstopReal = 0.f;
    float MenuRepeatT = 0.f;                          // how long left or right has been held in a menu
    FVector2D LastMenuMouse = FVector2D(-1,-1);
    float DeadT = 0.f;
    bool bRespawnSent = false;
    bool bBuilt = false;
    uint32 BodyPunchSerial = 0;
    uint32 BodyShotSerial = 0;
};
