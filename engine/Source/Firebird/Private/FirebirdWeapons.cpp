// The Firebird's weapons, part 1: what you hold, how it fires, how it kicks and what it hits.
// Part 2, how it looks in your hands, is FirebirdWeaponView.cpp. The numbers are in FBWeapons.cpp.
//
// One shot, start to finish:
//   owner   TickWeapon -> FireSpark: picks the aim (crosshair + spread) and a seed, draws the shot at
//           once, kicks the view, and sends eye, aim, slot and seed to the host
//   host    Server_Fire: works out the same pellets from the seed, hits what is really there, scales
//           damage by distance, weak spot and rarity, and tells the shooter what it did
//   others  Multi_ShotFx: draw the same pellets from the same seed
#include "FirebirdCharacter.h"
#if WITH_EDITOR
#include "FBAgent.h"
#endif
#include "FBTraining.h"
#include "Firebird.h"
#include "FBAudio.h"
#include "FBFx.h"
#include "FBHall.h"
#include "FBDeckRules.h"
#include "FBGate.h"
#include "FBMarketBell.h"
#include "Components/SphereComponent.h"
#include "FBConvoy.h"
#include "FBUnderworldDirector.h"
#include "FBSunBolt.h"
#include "EmberProjectile.h"
#include "FBWeaponPickup.h"
#include "FirebirdSession.h"
#include "Hollow.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

// ---- what you hold ----------------------------------------------------------------------------

int32 AFirebirdCharacter::GiveWeapon(uint8 Kind, uint8 Rarity, bool bEquip, FFBHeld& OutDropped)
{
    OutDropped = FFBHeld();
    if (!HasAuthority() || Kind >= uint8(EFBWeapon::Count)) return INDEX_NONE;
    int32 To = INDEX_NONE;
    // the sixgun keeps its slot: a better one replaces it there
    if (Kind == uint8(EFBWeapon::Sixgun)) To = 0;
    for (int32 i = 1; i < FBWeapons::Slots && To == INDEX_NONE; ++i) if (Held[i].Kind == Kind) To = i;   // an upgrade of one you have
    for (int32 i = 1; i < FBWeapons::Slots && To == INDEX_NONE; ++i) if (Held[i].IsEmpty()) To = i;
    if (To == INDEX_NONE) To = Slot > 0 ? Slot : 1;   // full: swap the one in hand (never the sixgun)
    OutDropped = Held[To];
    Held[To].Kind = Kind;
    Held[To].Rarity = Rarity;
    UE_LOG(LogFirebird, Display, TEXT("FB_WEAPON P%d slot=%d %s %s"), PlayerIndex + 1, To + 1, FBWeapons::RarityName(Rarity), FBWeapons::Get(Kind).Id);
    if (bEquip) { Slot = uint8(To); Client_Equip(uint8(To)); }
    ForceNetUpdate();
    return To;
}

void AFirebirdCharacter::ResetWeapons()
{
    if (!HasAuthority()) return;
    for (FFBHeld& H : Held) H = FFBHeld();
    Held[0].Kind = uint8(EFBWeapon::Sixgun);
    Slot = 0;
    Client_Equip(0);
    ForceNetUpdate();
}

void AFirebirdCharacter::Equip(int32 To)
{
    if (To < 0 || To >= FBWeapons::Slots || To == Slot || Held[To].IsEmpty() || bDead) return;
    PendingSlot = 0;
    Slot = uint8(To);
    if (!HasAuthority()) Server_Equip(Slot);
}

void AFirebirdCharacter::Server_Equip_Implementation(uint8 To)
{
    if (To < FBWeapons::Slots && !Held[To].IsEmpty()) Slot = To;
}

void AFirebirdCharacter::Client_Equip_Implementation(uint8 To)
{
    // the order can arrive before the weapon itself does: then wait for it (ApplyHeld)
    if (To >= FBWeapons::Slots) return;
    if (Held[To].IsEmpty()) PendingSlot = To;
    else { Slot = To; PendingSlot = 0; }
}

void AFirebirdCharacter::Server_Take_Implementation(AFBWeaponPickup* Pickup)
{
    if (IsValid(Pickup) && !bDead) Pickup->Take(this, true);
}

AFBWeaponPickup* AFirebirdCharacter::NearPickup() const
{
    AFBWeaponPickup* Best = nullptr;
    float BestScore = 0.f;
    const FVector Look = GetControlRotation().Vector().GetSafeNormal2D();
    for (TActorIterator<AFBWeaponPickup> It(GetWorld()); It; ++It)
    {
        if (!It->IsReady()) continue;
        const FVector To = It->GetActorLocation() - GetActorLocation();
        const float D = To.Size2D();
        if (D > AFBWeaponPickup::Reach || FMath::Abs(To.Z) > 220.f) continue;
        const float Facing = D < 90.f ? 1.f : FVector::DotProduct(To.GetSafeNormal2D(), Look);
        if (Facing < .35f) continue;
        const float Score = Facing * 2.f + 1.f - D / AFBWeaponPickup::Reach;
        if (Score > BestScore) { Best = *It; BestScore = Score; }
    }
    return Best;
}

// Slot and Held can change here (a key) or from the host (a pickup, a new round). Either way the
// next frame sees that what is in hand is not what is loaded, and switches.
void AFirebirdCharacter::ApplyHeld()
{
    if (PendingSlot > 0 && !Held[PendingSlot].IsEmpty()) { Slot = uint8(PendingSlot); PendingSlot = 0; }
    if (Held[Slot].IsEmpty()) Slot = 0;
    for (int32 i = 0; i < FBWeapons::Slots; ++i)
        if (LoadedFor[i] != Held[i])
        {
            // a gun you just picked up is full
            LoadedFor[i] = Held[i];
            Loaded[i] = Held[i].IsEmpty() ? 0 : FBWeapons::Get(Held[i].Kind).Mag;
            if (i == InHandSlot) InHandSlot = -1;
        }
    if (InHandSlot == Slot) return;
    const bool bFirst = InHand.IsEmpty();
    InHandSlot = Slot;
    InHand = Held[Slot];
    const FFBWeaponDef& D = Weapon();
    DrumSize = D.Mag;
    AimZoom = D.AimZoom;
    // a fresh Firebird starts from the host's 50 sparks, which may not have arrived yet
    Drum = FMath::Min(Loaded[Slot], FMath::Max(Sparks, bFirst || bDead ? 50 : 0) / D.SparkCost);
    ReloadT = 0.f;
    CycleT = -1.f;
    FireQueued = 0.f;
    Bloom = 0.f;
    DrawT = 0.f;
    EquipT = bFirst ? 0.f : D.Equip;
    DrawnFor = 0.f;
    SparkCooldown = FMath::Min(SparkCooldown, 0.f);
    if (!bFirst) FB::Sound(this, TEXT("caster_close"), GetActorLocation(), .45f, 1.15f);
    if (Slot == 0) SyncChambers(EFBChamber::Spent);
}

// ---- the frame --------------------------------------------------------------------------------

void AFirebirdCharacter::TickWeapon(float Dt, const FFirebirdInput& I)
{
    // choose: a number goes straight there, the wheel and the pad button step over empty slots
    if (I.Slot > 0) Equip(I.Slot - 1);
    else if (I.Cycle != 0)
        for (int32 k = 1; k < FBWeapons::Slots; ++k)
        {
            const int32 To = (Slot + I.Cycle * k + FBWeapons::Slots * 2) % FBWeapons::Slots;
            if (!Held[To].IsEmpty()) { Equip(To); break; }
        }
    if (I.bUse)
        if (AFBWeaponPickup* Pickup = NearPickup()) Server_Take(Pickup);
    ApplyHeld();

    const FFBWeaponDef& D = Weapon();
    UCharacterMovementComponent* M = GetCharacterMovement();
    SparkCooldown -= Dt;
    FistCooldown -= Dt;
    if (!GunBody)
    {
        // UpdateView runs these down with the drawn hands. A computer player has none, and
        // without this its first punch or bell held the trigger shut for the rest of its life.
        FistAnim = FMath::Max(0.f, FistAnim - Dt / .22f);
        BellAnim = FMath::Max(0.f, BellAnim - Dt / .54f);
    }
    SinceShot += Dt;
    DrawnFor += Dt;
    EquipT = FMath::Max(0.f, EquipT - Dt);
    AimBlend = FMath::FInterpConstantTo(AimBlend, IsAiming() ? 1.f : 0.f, Dt, 1.f / D.AimTime);
    const float HarmonyBoost = (GetWorld() && GetWorld()->GetTimeSeconds() < HarmonyUntil) ? 1.12f : 1.f;
    M->MaxWalkSpeed = RunSpeed * HarmonyBoost * FMath::Lerp(1.f, D.AimMove, AimBlend);

    // the cone: rested and still is the gun's own accuracy; running, jumping and fast fire open it,
    // crouching and the sights close it. The crosshair draws exactly this number.
    Bloom = FMath::Max(0.f, Bloom - Dt * D.BloomDecay);
    const float Move = FMath::Clamp(HorizontalSpeed() / RunSpeed, 0.f, 1.f) * D.Run + (M->IsMovingOnGround() ? 0.f : D.Air);
    SpreadDeg = (D.Stand + Move + Bloom) * FMath::Lerp(1.f, D.AimedSpread, AimBlend) * (bIsCrouched && !bSliding ? .75f : 1.f);
    TickRecoil(Dt, I);

    if (CycleT >= 0.f)
    {
        const float Before = CycleT;
        CycleT += Dt;
        const float Len = D.Interval * .94f;
        if (Before < Len * .22f && CycleT >= Len * .22f) FB::Sound(this, TEXT("caster_open"), GetActorLocation(), .4f, 1.3f);
        if (Before < Len * .68f && CycleT >= Len * .68f) FB::Sound(this, TEXT("caster_close"), GetActorLocation(), .45f, 1.2f);
        if (CycleT >= Len) CycleT = -1.f;
    }

    // A click fires as soon as the gun is ready; holding fires at its own rhythm. A press during the
    // cooldown is remembered for a moment, so a quick double-click never eats a shot.
    if (I.bFirePressed) FireQueued = .12f;
    FireQueued = FMath::Max(0.f, FireQueued - Dt);
    if (ReloadT > 0.f)
    {
        ReloadT -= Dt;
        if (Slot == 0)
        {
            TickSixgunLoad();
        }
        else
        {
            const int32 Clicks = FMath::Clamp(FMath::FloorToInt((1.f - ReloadT / LoadLength - .34f) / .16f), 0, 2);
            while (ReloadClicks < Clicks) { ++ReloadClicks; FB::Sound(this, TEXT("caster_chamber"), GetActorLocation(), .6f, .8f + .1f * ReloadClicks); }
        }
        if (ReloadT <= 0.f) FinishReload();
    }
    const bool bHandsBusy = EquipT > 0.f || CycleT >= 0.f;
    const bool bCanLoad = Drum < DrumSize && Sparks / D.SparkCost > Drum && ReloadT <= 0.f && !bHandsBusy;
    if ((I.bReload || (Drum == 0 && (BellAnim > 0.f || SinceShot > .25f))) && bCanLoad) StartReload();

    if (I.bBell && BellRemaining() <= 0.f && FistAnim <= 0.f) RingBell();
    else if (I.bFist && FistCooldown <= 0.f && BellAnim < .4f) Punch();
    else if ((FireQueued > 0.f || I.bFireHeld) && ReloadT <= 0.f && FistAnim <= 0.3f && BellAnim < .4f && EquipT <= 0.f)
    {
        const bool bFanning = Slot == 0 && I.bFireHeld && AimBlend < .25f && FireQueued <= 0.f;
        const float Since = D.Interval - SparkCooldown;   // seconds since the last shot
        const float HoldGap = bFanning ? (D.Interval * .58f) : D.Interval;
        const bool bReady = FireQueued > 0.f ? Since >= D.ClickInterval : Since >= HoldGap;
        if (bReady)
        {
            FireQueued = 0.f;
            if (Drum > 0)
            {
                if (bFanning) Bloom = FMath::Min(Bloom + .85f, D.BloomMax);
                FireSpark();
            }
            else if (Sparks >= D.SparkCost) StartReload();
            else { FB::Sound(this, TEXT("caster_dry"), GetActorLocation(), 0.6f); SparkCooldown = FMath::Max(.3f, D.Interval); }
        }
    }
    Loaded[Slot] = Drum;

    for (int32 i = DamageNumbers.Num() - 1; i >= 0; --i)
        if ((DamageNumbers[i].T += Dt) > .9f) DamageNumbers.RemoveAt(i);
    CritMarker = FMath::Max(0.f, CritMarker - Dt);
}

// Your aim really climbs, and most of it comes back when you stop. Pulling down against the climb
// uses it up, so fighting the recoil never leaves you looking at the floor.
void AFirebirdCharacter::TickRecoil(float Dt, const FFirebirdInput& I)
{
    AController* C = GetController();
    if (!C) return;
    const float Show = 1.f - FMath::Exp(-38.f * Dt);
    const FVector2D Step = RecoilPending * Show;
    RecoilPending -= Step;
    RecoilOwed += Step * Weapon().KickReturn;
    if (I.Look.Y < 0.f && RecoilOwed.X > 0.f) RecoilOwed.X = FMath::Max(0.0, RecoilOwed.X + I.Look.Y);
    if (I.Look.X * RecoilOwed.Y < 0.f)
        RecoilOwed.Y = FMath::Sign(RecoilOwed.Y) * FMath::Max(0.0, FMath::Abs(RecoilOwed.Y) - FMath::Abs(I.Look.X));
    FVector2D Back = FVector2D::ZeroVector;
    if (SinceShot > .12f) { Back = RecoilOwed * (1.f - FMath::Exp(-9.f * Dt)); RecoilOwed -= Back; }
    const FVector2D Turn = Step - Back;
    if (Turn.IsNearlyZero(1.e-5)) return;
    FRotator R = C->GetControlRotation();
    R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + Turn.X, -89.0, 89.0);
    R.Yaw = FRotator::NormalizeAxis(R.Yaw + Turn.Y);
    C->SetControlRotation(R);
}

// Controller only: the stick slows while it crosses an enemy, and the view follows a little of the
// enemy's movement while you are steering. It never moves the aim by itself and never picks targets.
FVector2D AFirebirdCharacter::AimAssist(const FVector2D& Stick, FVector2D Look, float Dt)
{
    const FVector Eye = Camera->GetComponentLocation();
    const FRotator View = GetControlRotation();
    const FVector Fwd = View.Vector();
    AActor* Best = nullptr;
    FVector BestAt = FVector::ZeroVector;
    float BestOff = 1.f;
    auto Consider = [&](AActor* A, const FVector& At, float Radius)
    {
        const FVector To = At - Eye;
        const float Dist = To.Size();
        if (Dist < 120.f || Dist > 4500.f) return;
        const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To / Dist, Fwd), -1.0, 1.0)));
        const float Reach = FMath::RadiansToDegrees(FMath::Atan(Radius / Dist)) + 1.6f;
        const float Off = Angle / Reach;   // 0 dead centre .. 1 at the edge of the help
        if (Off < BestOff) { BestOff = Off; Best = A; BestAt = At; }
    };
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
        if (It->IsAlive()) Consider(*It, It->GetActorLocation() + FVector(0, 0, 25), 48.f);
    if (const auto* Hall = AFBHall::Get(GetWorld()); Hall && Hall->DuelLive())
        for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
            if (*It != this && !It->bDead) Consider(*It, It->GetActorLocation() + FVector(0, 0, 25), 42.f);
    if (Best)
    {
        FHitResult Wall;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(AimAssist), false, this);
        FCollisionObjectQueryParams Solid(ECC_WorldStatic);
        if (GetWorld()->LineTraceSingleByObjectType(Wall, Eye, BestAt, Solid, Q)) Best = nullptr;
    }
    if (!Best) { AssistTarget.Reset(); return Look; }
    const FRotator ToTarget = (BestAt - Eye).Rotation();
    const FVector2D Now(ToTarget.Yaw, ToTarget.Pitch);
    const float Strength = 1.f - .5f * FMath::Clamp(BestOff, 0.f, 1.f);
    Look *= 1.f - .45f * Strength;
    if (AssistTarget.Get() == Best && (!Stick.IsNearlyZero() || HorizontalSpeed() > 80.f))
    {
        const FVector2D Moved(FRotator::NormalizeAxis(Now.X - AssistLast.X), Now.Y - AssistLast.Y);
        if (Moved.Size() < 6.f) Look += Moved * .45f * Strength;
    }
    AssistTarget = Best;
    AssistLast = Now;
    return Look;
}

// ---- firing -----------------------------------------------------------------------------------

// The first thing a pellet meets: a Hollow's real shape, a rival in a duel, or the world.
static bool SparkTrace(UWorld* W, const AActor* Self, const FVector& Eye, const FVector& Dir, float Range, float Radius, FHitResult& Hit)
{
    FCollisionQueryParams Q(SCENE_QUERY_STAT(Spark), true, Self);
    Q.bTraceComplex = false;
    const auto* Hall = AFBHall::Get(W);
    const bool bDuel = Hall && Hall->DuelLive();
    for (TActorIterator<AFirebirdCharacter> It(W); It; ++It) if (!bDuel || It->bDead) Q.AddIgnoredActor(*It);
    FCollisionObjectQueryParams Solid;
    Solid.AddObjectTypesToQuery(ECC_WorldStatic);
    Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
    const FVector End = Eye + Dir * Range;
    bool bHit = W->LineTraceSingleByObjectType(Hit, Eye, End, Solid, Q);
    FVector Stop = bHit ? FVector(Hit.ImpactPoint) : End;
    FHitResult Body;
    if (AHollow::TraceBodies(W, Eye, Stop, Radius, Body)) { Hit = Body; Stop = Body.ImpactPoint; bHit = true; }
    // rivals: a fat bolt, so a shot whose crosshair is on your edge counts
    FHitResult Rival;
    if (bDuel && W->SweepSingleByObjectType(Rival, Eye, Stop, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Radius + 4.f), Q)
        && Cast<AFirebirdCharacter>(Rival.GetActor())) { Hit = Rival; bHit = true; }
    return bHit;
}

static float SparkRadius(const FFBWeaponDef& D) { return D.Pellets > 1 ? 3.f : 6.f; }

void AFirebirdCharacter::FireSpark()
{
    const FFBWeaponDef& D = Weapon();
    if (Sparks < D.SparkCost || Drum <= 0) { SparkCooldown = .3f; return; }
    if (!HasAuthority()) Sparks -= D.SparkCost;   // shown at once here; the host keeps the real count
    Drum--;
    // carry the part of a frame this shot came late by, or held fire runs slow at low frame rates
    SparkCooldown = D.Interval + FMath::Clamp(SparkCooldown, -.034f, 0.f) * (SinceShot < D.Interval + .05f ? 1.f : 0.f);
    SinceShot = 0.f;
    if (D.bCycleShot) CycleT = 0.f;
    if (Slot == 0)
    {
        SixgunShot();   // the hammer falls, and the cylinder turns as it is cocked again
    }
    // the kick in your hands, on springs, less down the sights
    const float AimK = FMath::Lerp(1.f, 0.45f, AimBlend);
    KickPitchV += 900.f * AimK * D.ViewKick;
    KickBackV += 260.f * AimK * D.ViewKick;
    Shake += .16f * AimK * D.ViewKick;
    FovKick += 1.2f * D.ViewKick;
    // enough to light a wall beside you without whiting it out; far less on a fast gun, or it strobes
    if (GunBody) MuzzleLight->SetIntensity((D.bAuto ? 110.f : 380.f) * FMath::Min(1.6f, D.FlashSize));

    const FVector Eye = Camera->GetComponentLocation();
    const FVector2D Off = FMath::RandPointInCircle(1.f) * FMath::Tan(FMath::DegreesToRadians(SpreadDeg));
    const FRotator Aim = GetControlRotation().RotateVector(FVector(1.f, Off.X, Off.Y)).Rotation();
    // A local sight check, separate from the shot. The real trace still
    // passes through a companion and can hit something behind them.
    if (IsLocallyControlled() && IsPlayerControlled() && GetWorld()->GetTimeSeconds() - AllyHintAt >= FBDeck::HintCooldown)
        if (const auto* Mode = AFBHall::Get(GetWorld()); Mode && Mode->bPatrol)
        {
            FCollisionObjectQueryParams Types(ECC_Pawn);
            Types.AddObjectTypesToQuery(ECC_WorldStatic);
            Types.AddObjectTypesToQuery(ECC_WorldDynamic);
            FHitResult Seen;
            if (GetWorld()->LineTraceSingleByObjectType(Seen, Eye, Eye + Aim.Vector() * D.Range, Types,
                                                         FCollisionQueryParams(SCENE_QUERY_STAT(AllySight), false, this)))
                if (const auto* Ally = Cast<AFirebirdCharacter>(Seen.GetActor()); Ally && !Ally->bDead)
                    AllyHintAt = GetWorld()->GetTimeSeconds();
        }
    // the kick on your aim comes after the shot it belongs to
    RecoilPending += FVector2D(D.KickUp * FMath::FRandRange(.9f, 1.1f), D.KickSide * FMath::FRandRange(-1.f, 1.f))
        * FMath::Lerp(1.f, .75f, AimBlend) * (bIsCrouched ? .85f : 1.f);
    Bloom = FMath::Min(Bloom + D.BloomShot, D.BloomMax);
    ++ShotSeed;
    const FVector Muzzle = GunBody ? DrawnMuzzle() : GetActorLocation() + GetActorRotation().RotateVector(FVector(55.f, 22.f, 20.f));
    ShotFx(Muzzle, Eye, Aim, D, ShotSeed);
#if WITH_EDITOR
    const int32 BeforeHit = ConfirmedHits;
#endif
    Server_Fire(Eye, Aim, Slot, ShotSeed);
#if WITH_EDITOR
    // In a standalone game hitscan resolves synchronously. Count each trigger once,
    // excluding the Sun Lance's delayed bolt, punches, bell and splash damage.
    if (D.BoltSpeed <= 0.f && IsLocallyControlled() && IsPlayerControlled())
        if (auto* Agent = GetWorld()->GetSubsystem<UFBAgent>())
        {
            ++Agent->InstantShots;
            if (ConfirmedHits > BeforeHit) ++Agent->InstantHits;
        }
#endif
}

void AFirebirdCharacter::Server_Fire_Implementation(FVector_NetQuantize Eye, FRotator Aim, uint8 FromSlot, uint8 Seed)
{
    if (bDead || FromSlot >= FBWeapons::Slots || Held[FromSlot].IsEmpty()) return;
    const FFBHeld Gun = Held[FromSlot];
    const FFBWeaponDef& D = FBWeapons::Get(Gun.Kind);
    if (Sparks < D.SparkCost) return;
    ProtectedUntil = 0.f;   // firing ends the moment of safety after a respawn
    Sparks -= D.SparkCost;
    Multi_ShotFx(Eye, Aim, Gun.Kind, Seed);
    const float Power = D.Damage * FBWeapons::RarityDamage(Gun.Rarity);

    if (D.BoltSpeed > 0.f)
    {
        // leaves the gun but flies to the crosshair
        FHitResult Hit;
        const FVector Far = SparkTrace(GetWorld(), this, Eye, Aim.Vector(), D.Range, 6.f, Hit) ? FVector(Hit.ImpactPoint) : FVector(Eye) + Aim.Vector() * D.Range;
        FVector From = FVector(Eye) + Aim.RotateVector(FVector(50.f, 12.f, -10.f));
        if (Hit.bBlockingHit && Hit.Distance < 120.f) From = Eye;   // against a wall or a face
        AFBSunBolt::Launch(this, From, (Far - From).GetSafeNormal(), Gun);
        return;
    }

    struct FTally { float Damage = 0.f; bool bWeak = false; FHitResult Hit; };
    TMap<AActor*, FTally> Tally;
    for (int32 i = 0; i < D.Pellets; ++i)
    {
        FHitResult Hit;
        const FVector Dir = FBWeapons::PelletAim(D, Aim, i, Seed).Vector();
        if (!SparkTrace(GetWorld(), this, Eye, Dir, D.Range, SparkRadius(D), Hit)) continue;
        AActor* A = Hit.GetActor();
        if (auto* Bell = Cast<AFBMarketBell>(A))
        {
            if (Cast<USphereComponent>(Hit.GetComponent()) && Bell->Strike(this)) Client_HitConfirm(false);
            continue;
        }
        if (A && A->ActorHasTag(TEXT("QuayPin")))
        {
            if (AFBHall* Hall = AFBHall::Get(GetWorld()))
                if (Hall->TripQuay(A)) Client_HitConfirm(false);
            continue;
        }
        if (AFBGate* Gate = Cast<AFBGate>(A))
        {
            if (Gate->bBreachable && Gate->IsShut())
            {
                const bool bSmashed = Gate->TakeBreachDamage(Power, Hit.ImpactPoint, this);
                Client_HitConfirm(bSmashed);
            }
            continue;
        }
        if (AFBSmugglerConvoy* Convoy = Cast<AFBSmugglerConvoy>(A))
        {
            if (Convoy->IsActiveConvoy())
            {
                const float Dmg = Power * FBWeapons::Falloff(D, Hit.Distance);
                const bool bSmashed = Convoy->TakeConvoyDamage(Dmg, Hit.ImpactPoint, this);
                Client_HitConfirm(bSmashed);
                Client_ShotHit(Convoy, Hit.ImpactPoint, Dmg, false, bSmashed);
            }
            continue;
        }
        if (A && A->ActorHasTag(TEXT("FBTreatyLantern")) && !A->IsHidden())
        {
            AFBUnderworldDirector* UwDir = AFBUnderworldDirector::Get(GetWorld());
            if (!UwDir) UwDir = GetWorld()->SpawnActor<AFBUnderworldDirector>();
            if (UwDir && UwDir->BreakTruceAt(this, Hit.ImpactPoint, A))
                Client_HitConfirm(true);
            continue;
        }
        const AHollow* H = Cast<AHollow>(A);
        const AFirebirdCharacter* P = Cast<AFirebirdCharacter>(A);
        if (!H && !P) UFBTraining::Struck(this, A);   // the Drill Yard's straw men
        if (!H && !P)
        {
            // Brass Ricochet: Sixgun (or any single-shot gun with Quicksilver) bounces off stone/brass
            // into the nearest visible foe within 12 m — iconic cowboy & arena skill shot!
            if (D.Pellets == 1 && (FromSlot == 0 || Rank(1) > 0))
            {
                const FVector FromWall = Hit.ImpactPoint + Hit.ImpactNormal * 14.f;
                const auto* Hall = AFBHall::Get(GetWorld());
                const bool bDuel = Hall && Hall->DuelLive();
                AActor* Best = nullptr;
                FVector BestAt = FVector::ZeroVector;
                float BestD = 1200.f;
                FCollisionQueryParams RQ(SCENE_QUERY_STAT(BrassRicochet), false, this);
                FCollisionObjectQueryParams WallObj(ECC_WorldStatic);
                for (TActorIterator<AHollow> It(GetWorld()); It; ++It)
                {
                    if (!It->IsAlive()) continue;
                    const FVector Pos = It->GetActorLocation() + FVector(0, 0, 35.f);
                    const float Dist = FVector::Dist(FromWall, Pos);
                    if (Dist >= BestD) continue;
                    FHitResult Blk;
                    if (!GetWorld()->LineTraceSingleByObjectType(Blk, FromWall, Pos, WallObj, RQ))
                    { Best = *It; BestAt = Pos; BestD = Dist; }
                }
                if (bDuel)
                {
                    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
                    {
                        if (*It == this || It->bDead) continue;
                        const FVector Pos = It->GetActorLocation() + FVector(0, 0, 35.f);
                        const float Dist = FVector::Dist(FromWall, Pos);
                        if (Dist >= BestD) continue;
                        FHitResult Blk;
                        if (!GetWorld()->LineTraceSingleByObjectType(Blk, FromWall, Pos, WallObj, RQ))
                        { Best = *It; BestAt = Pos; BestD = Dist; }
                    }
                }
                if (Best)
                {
                    const float RicMul = Rank(1) > 0 ? 1.0f : 0.65f;
                    FTally& T = Tally.FindOrAdd(Best);
                    T.Hit = Hit;
                    T.Hit.ImpactPoint = BestAt;
                    T.Damage += Power * RicMul;
                    ++RicochetHits;
                    Multi_RicochetFx(FromWall, BestAt);
                }
            }
            continue;
        }
        const bool bWeak = H ? H->IsWeakSpot(Hit, Dir)
            : Hit.ImpactPoint.Z > P->GetActorLocation().Z + P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * .62f;
        FTally& T = Tally.FindOrAdd(A);
        if (T.Damage <= 0.f || (bWeak && !T.bWeak)) T.Hit = Hit;   // the pellet that mattered most says where
        T.bWeak |= bWeak;
        T.Damage += Power * FBWeapons::Falloff(D, Hit.Distance) * (bWeak ? D.WeakSpot : 1.f);
    }
    for (auto& Pair : Tally)
    {
        const FTally& T = Pair.Value;
        if (AHollow* H = Cast<AHollow>(Pair.Key))
        {
            const float Before = H->Hp;
            const float Amount = FBWeapons::CapForCrack(T.Damage, H->Hp, H->CrackBelow, H->IsCracked(), T.bWeak);
            const bool bBroke = H->TakeShot(Amount, T.Hit, Aim.Vector(), this);
            if (bBroke)
            {
                Sparks = FMath::Min(MaxSparks, Sparks + 2);
                if (Rank(3) > 0) IgniteNearestLantern(H->GetActorLocation());
            }
            Client_HitConfirm(bBroke);
            Client_ShotHit(H, T.Hit.ImpactPoint, FMath::Min(Before, bBroke ? Amount : Before - H->Hp), T.bWeak, bBroke);
        }
        // a quarter more in duels, where everyone has 100: and no body shot downs a fresh rival
        else DuelHit(Pair.Key, T.bWeak ? T.Damage * 1.25f : FMath::Min(90.f, T.Damage * 1.25f), T.Hit.ImpactPoint, T.bWeak);
    }
}

bool AFirebirdCharacter::DuelHit(AActor* Other, float Amount, const FVector& At, bool bWeak)
{
    auto* Target = Cast<AFirebirdCharacter>(Other);
    if (!Target || Target == this || Target->bDead || !HasAuthority()) return false;
    auto* Hall = AFBHall::Get(GetWorld());
    if (!Hall || !Hall->DuelLive() || GetWorld()->GetTimeSeconds() < Target->ProtectedUntil) return false;
    if (Hall->Together.Game == EFBGame::Flags && Hall->Together.IsSun(PlayerIndex) == Hall->Together.IsSun(Target->PlayerIndex)) return false;
    ProtectedUntil = 0.f;
    Target->Hurt(Amount, GetActorLocation(), this);
    if (Target->bDead) Hall->Credit(this);
    Client_HitConfirm(Target->bDead);
    Client_ShotHit(Target, At.IsZero() ? Target->GetActorLocation() + FVector(0, 0, 40) : At, Amount, bWeak, Target->bDead);
    return true;
}

// host: a bolt burst. Everything close takes a share by distance; it never hurts your own team,
// and it lifts whoever fired it, so aiming at your feet is a jump.
void AFirebirdCharacter::BlastAt(const FVector& At, const FFBWeaponDef& D, uint8 Rarity)
{
    if (!HasAuthority()) return;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(SunBlast), false, this);
    auto Share = [&](const FVector& Body)
    {
        FHitResult Wall;
        const float Dist = FVector::Dist(At, Body);
        if (Dist > D.BlastRadius || GetWorld()->LineTraceSingleByObjectType(Wall, At, Body, FCollisionObjectQueryParams(ECC_WorldStatic), Q)) return 0.f;
        return FMath::Lerp(1.f, .35f, FMath::Clamp((Dist - 60.f) / (D.BlastRadius - 60.f), 0.f, 1.f));
    };
    const float Power = D.Damage * FBWeapons::RarityDamage(Rarity);
    TArray<AHollow*> Near;
    for (TActorIterator<AHollow> It(GetWorld()); It; ++It) if (It->IsAlive()) Near.Add(*It);
    for (AHollow* H : Near)
    {
        const float K = Share(H->GetActorLocation());
        if (K <= 0.f) continue;
        const float Before = H->Hp;
        const float Amount = FBWeapons::CapForCrack(Power * K, H->Hp, H->CrackBelow, H->IsCracked(), false);
        const bool bBroke = H->TakeHit(Amount, H->GetActorLocation() - At, false, this);
        Client_HitConfirm(bBroke);
        Client_ShotHit(H, H->GetActorLocation() + FVector(0, 0, 60), FMath::Min(Before, bBroke ? Amount : Before - H->Hp), false, bBroke);
    }
    for (TActorIterator<AFBSmugglerConvoy> It(GetWorld()); It; ++It)
    {
        if (!It->IsActiveConvoy()) continue;
        const float K = Share(It->GetActorLocation() + FVector(0, 0, 90));
        if (K <= 0.f) continue;
        const float Amount = Power * K * 1.25f;
        const bool bSmashed = It->TakeConvoyDamage(Amount, It->GetActorLocation() + FVector(0, 0, 110), this);
        Client_HitConfirm(bSmashed);
        Client_ShotHit(*It, It->GetActorLocation() + FVector(0, 0, 120), Amount, false, bSmashed);
    }
    for (TActorIterator<AFirebirdCharacter> It(GetWorld()); It; ++It)
    {
        const float K = Share(It->GetActorLocation());
        if (K <= 0.f) continue;
        if (*It == this) Client_Push((It->GetActorLocation() + FVector(0, 0, 40) - At).GetSafeNormal() * 1050.f * K);
        else DuelHit(*It, FMath::Min(90.f, Power * 1.25f * K));
    }
}

void AFirebirdCharacter::Client_Push_Implementation(FVector Velocity) { LaunchCharacter(Velocity, false, true); }

void AFirebirdCharacter::Multi_ShotFx_Implementation(FVector_NetQuantize Eye, FRotator Aim, uint8 Kind, uint8 Seed)
{
    ++BodyShotSerial;
    if (IsLocallyControlled()) return;   // the shooter already drew it
    // teammates see the flash leave the gun in the figure's hand
    const FVector Muzzle = BodyMuzzle && BodyGun->IsVisible() ? BodyMuzzle->GetComponentLocation() : GetActorLocation() + GetActorRotation().RotateVector(FVector(55.f, 22.f, 20.f));
    ShotFx(Muzzle, Eye, Aim, FBWeapons::Get(Kind), Seed);
}

void AFirebirdCharacter::Multi_RicochetFx_Implementation(FVector_NetQuantize From, FVector_NetQuantize To)
{
    const FVector A = From, B = To, Span = B - A;
    if (Span.SizeSquared() < 16.f) return;
    AFBFx::Spawn(GetWorld(), A + Span * 0.5f, Span.Rotation(), FVector(Span.Size(), 1.3f, 1.3f), FB::Amber, 26.f, 0.09f);
    AFBFx::Burst(GetWorld(), A, 9, FB::Amber, 480.f, 0.28f, 2.5f, 820.f, 16.f);
    FB::Sound(this, TEXT("caster_close"), A, 0.85f, 1.95f);
}

void AFirebirdCharacter::Client_ShotHit_Implementation(AActor* Target, FVector_NetQuantize At, float Amount, bool bWeak, bool bBroke)
{
    CountDamage(Target, At, Amount, bWeak, bBroke);
}

void AFirebirdCharacter::CountDamage(AActor* Target, const FVector& At, float Amount, bool bWeak, bool bBroke)
{
    DamageDealt += Amount;
    if (bWeak)
    {
        ++WeakHits;
        CritMarker = .26f;
        // Layered brass headshot ping + gold spark burst (ULTRAKILL / Hunt tactile confirm)
        FB::Sound2D(this, TEXT("ui_tick"), .95f, 1.85f);
        FB::Sound2D(this, TEXT("caster_close"), .48f, 2.15f);
        FB::Sound2D(this, TEXT("release"), .42f, 1.92f);
        AFBFx::Burst(GetWorld(), At, 7, FB::Amber, 380.f, 0.24f, 2.6f, 680.f, 14.f);
        FovKick += 1.4f;
    }
    else
    {
        FB::Sound2D(this, TEXT("ui_tick"), .52f, 1.18f);
        FB::Sound2D(this, TEXT("spark_hit_hollow"), .30f, 1.22f);
    }
    if (bBroke)
    {
        // Triumphant bronze crack-toll + subtle kill hitstop
        FB::Sound2D(this, TEXT("hollow_break"), .45f, 1.15f);
        FB::Sound2D(this, TEXT("release"), .40f, 1.16f);
        if (GetNetMode() == NM_Standalone) Hitstop(0.022f);
    }
    if (Amount < .5f) return;
    // quick hits on one target add up in one number, so fast guns stay readable
    for (FDamageNumber& N : DamageNumbers)
        if (Target && N.Target.Get() == Target && N.T < .32f)
        {
            N.Amount += Amount; N.T = 0.f; N.At = At; N.bWeak = bWeak; N.bBroke |= bBroke;
            return;
        }
    DamageNumbers.Add({ At, Amount, 0.f, bWeak, bBroke, Target });
}

// ---- loading ----------------------------------------------------------------------------------

void AFirebirdCharacter::StartReload()
{
    if (ReloadT > 0.f || bDead) return;
    ReloadT = LoadLength = Slot == 0 ? PlanSixgunLoad() : LoadDuration();
    ReloadClicks = 0;
    FireQueued = 0.f;
    FB::Sound(this, TEXT("caster_open"), GetActorLocation(), 0.7f, Slot == 0 ? 1.f : .85f);
    UE_LOG(LogFirebird, Display, TEXT("FB_EVENT reload %s drum=%d sparks=%d"), Weapon().Id, Drum, Sparks);
}

void AFirebirdCharacter::FinishReload()
{
    ReloadT = 0.f;
    Drum = FMath::Min(DrumSize, Sparks / Weapon().SparkCost);
    if (Slot == 0) SyncChambers(EFBChamber::Empty);
    FB::Sound(this, TEXT("caster_close"), GetActorLocation(), 0.8f, Slot == 0 ? 1.f : .85f);
    SparkCooldown = FMath::Min(SparkCooldown, 0.f);
}

// ---- what a shot looks and sounds like --------------------------------------------------------

void AFirebirdCharacter::ShotFx(const FVector& Muzzle, const FVector& Eye, const FRotator& Aim, const FFBWeaponDef& D, uint8 Seed)
{
    const bool bMine = IsLocallyControlled() && IsPlayerControlled();
    // your own shot is heard dry and close (2D); a teammate's from where they stand
    for (const FFBSoundLayer& L : D.Report)
    {
        if (bMine) FB::Sound2D(this, L.Name, L.Volume, L.Pitch);
        else FB::Sound(this, L.Name, Muzzle, L.Volume * 1.2f, L.Pitch);
    }
    // The flash: a short star of burning powder. On your own screen it sits at the pulled-in
    // muzzle a hand's length from the eye, so it is drawn smaller.
    const float Fk = ((bMine && GunBody) ? 0.3f : 1.f) * D.FlashSize;
    const FVector Dir = Aim.Vector();
    const FLinearColor Flash = FMath::Lerp(FLinearColor(1.f, 0.72f, 0.35f), D.Tracer, .15f);
    const float Spin = FMath::FRandRange(0.f, 90.f);   // never the same star twice in a row
    AFBFx::Spawn(GetWorld(), Muzzle, Aim + FRotator(0, 0, Spin), FVector(2.5f, 11.f, 1.4f) * Fk, Flash, 45.f, 0.04f, bMine ? 0.f : 60.f, 500.f);
    AFBFx::Spawn(GetWorld(), Muzzle, Aim + FRotator(0, 0, Spin + 90.f), FVector(2.5f, 11.f, 1.4f) * Fk, Flash, 45.f, 0.04f);
    AFBFx::Spawn(GetWorld(), Muzzle + Dir * 4.f * Fk, Aim, FVector(9.f, 4.f, 4.f) * Fk, FLinearColor(1.f, 0.9f, 0.7f), 60.f, 0.03f, 0.f, 0.f, FVector::ZeroVector, 0.f, true);
    if (D.BoltSpeed > 0.f) return;   // the bolt draws itself

    bool bBodySound = false, bWallSound = false;
    for (int32 i = 0; i < D.Pellets; ++i)
    {
        FHitResult Hit;
        const FVector PDir = FBWeapons::PelletAim(D, Aim, i, Seed).Vector();
        const bool bHit = SparkTrace(GetWorld(), this, Eye, PDir, D.Range, SparkRadius(D), Hit);
        const FVector Impact = bHit ? FVector(Hit.ImpactPoint) : Eye + PDir * D.Range;
        // the round: a warm streak for a frame or two, enough to read where it went
        const FVector Span = Impact - Muzzle;
        AFBFx::Spawn(GetWorld(), Muzzle + Span * 0.5f, Span.Rotation(), FVector(Span.Size(), .6f, .6f) * FVector(1.f, D.ViewKick, D.ViewKick).ComponentMax(FVector(1.f, .7f, .7f)).ComponentMin(FVector(1.f, 1.6f, 1.6f)), D.Tracer, D.Pellets > 1 ? 9.f : 18.f, 0.045f);
        if (!bHit) continue;
        // Hollow feedback is emitted once by Multi_Hit for the confirmed
        // victim. A predicted cloth puff per pellet obscured metal and fire.
        if (Cast<AHollow>(Hit.GetActor())) continue;
        const bool bBody = Cast<AFirebirdCharacter>(Hit.GetActor()) != nullptr;
        bool& bHeard = bBody ? bBodySound : bWallSound;
        if (!bHeard) { bHeard = true; FB::Sound(this, bBody ? TEXT("spark_hit_hollow") : TEXT("spark_hit_wall"), Impact, 0.75f); }
        ImpactFx(Impact, Hit.ImpactNormal, bBody, D.Pellets > 1 ? .35f : D.bAuto ? .5f : FMath::Clamp(D.ViewKick, 1.f, 1.6f));
    }
}

void AFirebirdCharacter::ImpactFx(const FVector& Impact, const FVector& Normal, bool bBody, float Scale)
{
    const float Size = FMath::Max(.75f, Scale);
    if (bBody) { AFBFx::Impact(GetWorld(), Impact, Normal, EFBImpactSurface::Cloth, Size); return; }
    AFBFx::Impact(GetWorld(), Impact, Normal, EFBImpactSurface::Stone, Size);
    if (Scale < .45f) return;
    AFBFx::Spawn(GetWorld(), Impact + Normal * 6.f, FRotator::ZeroRotator, FVector(10.f * Size), FLinearColor(0.42f, 0.38f, 0.33f), 0.05f, 0.6f, 0.f, 0.f, Normal * 40.f + FVector(0, 0, 15.f), -20.f, true);   // dust
}

void AFirebirdCharacter::ThrowTinder()
{
    if (TinderCooldown > 0.f || bDead) return;
    TinderCooldown = 4.2f;
    const FVector Eye = Camera ? Camera->GetComponentLocation() : GetActorLocation() + FVector(0, 0, 64.f);
    const FVector AimDir = GetBaseAimRotation().Vector().GetSafeNormal();
    FistAnim = 0.45f;   // quick underhand/overhand throw follow-through in viewmodel
    Server_ThrowTinder(Eye, AimDir);
}

void AFirebirdCharacter::Server_ThrowTinder_Implementation(FVector_NetQuantize Eye, FVector_NetQuantizeNormal AimDir)
{
    if (bDead) return;
    const FVector Dir = FVector(AimDir).GetSafeNormal();
    const FVector Origin = FVector(Eye) + Dir * 46.f + FVector(0.f, 0.f, -8.f);
    // Natural 1890s grenade lob: strong forward throw + upward loft + inherits half player momentum
    const FVector LaunchVel = Dir * 1280.f + FVector(0.f, 0.f, 240.f) + GetVelocity() * 0.35f;
    AEmberProjectile::LaunchKind(GetWorld(), Origin, LaunchVel, this, 58.f, EFBProjectileKind::TinderBomb, true);
}
