#pragma once

#include "CoreMinimal.h"
#include "FBWeapons.generated.h"

// Every weapon in the game is ONE ENTRY in the table in FBWeapons.cpp. The player, the
// host, the view in your hands, the gun on a teammate's figure, the pickups and the HUD
// all read that entry, so a new weapon is a new entry (docs/WEAPONS.md, "Add a weapon").

// The order is the network id. Add new weapons at the end.
enum class EFBWeapon : uint8 { Sixgun, Repeater, CoachGun, CoilCarbine, LongRifle, SunLance, Count, None = 255 };

// Common to legendary. Each step adds damage and quickens the reload a little.
enum class EFBRarity : uint8 { Common, Uncommon, Rare, Epic, Legendary, Count };

// One layer of a weapon's report. Stand-ins are layered from the sounds we have.
struct FFBSoundLayer { const TCHAR* Name; float Volume; float Pitch; };

struct FFBWeaponDef
{
    const TCHAR* Id;                // used by tests and -FBWeapon=
    const TCHAR* Name;              // on the HUD

    // ---- firing
    bool bAuto = false;             // holding fires at full speed
    float Interval = .3f;           // seconds between shots while held
    float ClickInterval = .14f;     // seconds between shots when clicked fast
    int32 Mag = 6;
    float Reload = 1.05f;
    int32 SparkCost = 1;            // sparks used by each round
    float Equip = .3f;              // seconds before it can fire after switching to it

    // ---- damage
    float Damage = 16.f;            // each pellet
    float WeakSpot = 2.f;           // multiplier on a weak spot
    int32 Pellets = 1;
    float PelletCone = 0.f;         // degrees, the fixed pattern of a multi-pellet shot
    float FalloffStart = 8000.f, FalloffEnd = 8000.f, FalloffMin = 1.f;   // cm, cm, share left
    float Range = 8000.f;
    float BoltSpeed = 0.f;          // cm/s: above 0 it launches a bolt of light instead
    float BlastRadius = 0.f;

    // ---- spread, in degrees. Standing still and rested is Stand; everything adds to it
    float Stand = 0.f, Run = .9f, Air = .6f;
    float BloomShot = .55f, BloomMax = 2.5f, BloomDecay = 3.f;
    float AimedSpread = .15f;       // share of all of that left down the sights

    // ---- recoil: how far your aim climbs per shot, and how much of it comes back by itself
    float KickUp = .5f, KickSide = .15f, KickReturn = .85f;

    // ---- aiming
    float AimTime = .16f;           // seconds from the hip to the sights
    float AimZoom = .72f;           // field of view multiplier
    float AimMove = .85f;           // running speed while aiming
    float AimOut = 0.f;             // seconds from the sights back to the hip; 0 = AimTime
    float AimSway = 0.f;            // degrees your aim drifts while you breathe down the sights
    float AimedKick = .75f;         // share of the climb left down the sights
    float AimedJump = .45f;         // share of the jump in your hands left down the sights
    float ZoomKick = 1.f;           // how much a shot punches the view wider
    bool bScope = false;

    // ---- how it looks. Empty Mesh = the sixgun, which is built from parts
    const TCHAR* Mesh = TEXT("");   // a skeletal mesh: muzzle +X, up +Z, origin at the grip
    const TCHAR* Anim = TEXT("");   // one cycle of its working parts
    bool bCycleShot = false;        // the cycle plays after each shot (lever, bolt)
    bool bCycleReload = false;      // the cycle plays over the reload (break open, jar swap)
    FVector Hip = FVector(33.f, 16.f, -18.f);    // the grip in camera space
    float AimAhead = 24.f;          // how far ahead of the eye the grip sits when aiming
    FVector Sight = FVector(0.f, 0.f, 7.f);      // the point on the gun that meets the crosshair when aimed
    // Iron sights. SightRear is the point you look through; set, the line from it to Sight is laid along
    // your view, Relief cm from the eye. Putting it above the gun's top keeps the gun out of the picture.
    FVector SightRear = FVector::ZeroVector;
    float Relief = 26.f;
    // A six o'clock hold: aimed, the sights line up on a point this many degrees under the aim point, so the
    // target stands above the gun instead of behind it. The HUD then keeps its aim dot. 0: the sights cover it.
    float HoldUnder = 0.f;
    float SightRing = 0.f;          // a fold-up rear sight: above 0 a ring of this radius, below 0 a notch this wide
    float SightPost = 0.f;          // a lit front post this tall, ending at Sight
    FVector Muzzle = FVector(25.4f, 0.f, 6.2f);
    FVector Support = FVector::ZeroVector;       // the left hand (zero: one-handed)
    FVector AimAt = FVector::ZeroVector;         // set: the aimed pose by hand, instead of lining up Sight
    float ViewKick = 1.f;           // how hard it jumps in your hands
    float FlashSize = 1.f;
    FLinearColor Tracer = FLinearColor(1.f, .78f, .45f);
    FLinearColor Glow = FLinearColor(.80f, .56f, .26f);  // its bright parts: polished brass, never a light
    TArray<FFBSoundLayer, TInlineAllocator<3>> Report;
};

// What one slot holds. Replicated, so teammates see the right gun.
USTRUCT()
struct FFBHeld
{
    GENERATED_BODY()
    UPROPERTY() uint8 Kind = 255;
    UPROPERTY() uint8 Rarity = 0;
    bool IsEmpty() const { return Kind >= uint8(EFBWeapon::Count); }
    bool operator==(const FFBHeld& O) const { return Kind == O.Kind && Rarity == O.Rarity; }
    bool operator!=(const FFBHeld& O) const { return !(*this == O); }
};

namespace FBWeapons
{
    constexpr int32 Slots = 3;                    // the sixgun always has the first one
    FIREBIRD_API const FFBWeaponDef& Get(uint8 Kind);          // a bad id gives the sixgun
    // The same gun handled the old way (settings, GUN FEEL). Only aiming, spread and kick differ. Damage, rate of
    // fire, loading and range are the same entry, so two players on different feels are still in a fair fight.
    FIREBIRD_API const FFBWeaponDef& GetOldWar(uint8 Kind);
    FIREBIRD_API uint8 Find(const FString& Id);                // 255 when there is no such weapon
    FIREBIRD_API FLinearColor RarityColor(uint8 Rarity);
    FIREBIRD_API const TCHAR* RarityName(uint8 Rarity);
    FIREBIRD_API float RarityDamage(uint8 Rarity);             // 1, 1.06, 1.12 ...
    FIREBIRD_API float RarityReload(uint8 Rarity);             // 1, 0.95, 0.9 ...
    // a rolled rarity: Luck 0 is a first wave, 1 is the end of a run
    FIREBIRD_API uint8 RollRarity(float Luck);

    // ---- the maths every shot uses (pure, so the host, the shooter and the tests agree)
    FIREBIRD_API float Falloff(const FFBWeaponDef& D, float Distance);
    // pellet i of a shot: the same pattern on every computer for the same seed
    FIREBIRD_API FRotator PelletAim(const FFBWeaponDef& D, const FRotator& Aim, int32 Pellet, uint8 Seed);
    // a body shot never skips the crack window: an unbroken shell is left standing on 1
    FIREBIRD_API float CapForCrack(float Damage, float Hp, float CrackBelow, bool bCracked, bool bWeakSpot);
}
