#include "FBWeapons.h"

namespace
{
    // ---------------------------------------------------------------------------------------
    // THE WEAPONS. Numbers are tuned against a 40 HP Hollow that cracks at 15, a 360 HP Titan
    // and a 100 HP Firebird. docs/WEAPONS.md says what each number does and how to tune it.
    // ---------------------------------------------------------------------------------------
    const TArray<FFBWeaponDef>& Table()
    {
        static const TArray<FFBWeaponDef> T = []
        {
            TArray<FFBWeaponDef> W;
            W.SetNum(int32(EFBWeapon::Count));
            auto At = [&W](EFBWeapon K) -> FFBWeaponDef& { return W[int32(K)]; };

            {   // the sidearm you always have: exact, quick to click, good on weak spots
                auto& D = At(EFBWeapon::Sixgun);
                D.Id = TEXT("sixgun"); D.Name = TEXT("SIXGUN");
                D.Damage = 16; D.WeakSpot = 2.f;
                D.FalloffStart = 2600; D.FalloffEnd = 5000; D.FalloffMin = .6f;
                D.KickUp = .55f; D.KickSide = .18f;
                D.Reload = 2.1f;                // all six; fewer take less (FBSixgun.cpp)
                // its own sights: the groove in the top strap and the blade
                D.Hip = FVector(27.f, 11.f, -9.f); D.Sight = FVector(17.5f, 0, 6.25f);   // hip: high enough to see the glove on the grip, clear of the ammo count
                D.SightRear = FVector(2.5f, 0, 5.95f); D.Relief = 60;   // at full arm's length: closer, the cylinder hid a rival at 8-15 m (agent duels)
                D.HoldUnder = 2.5f;   // and a six o'clock hold, deep enough that a rival at 8-10 m shows head and body
                D.Muzzle = FVector(19.2f, 0, 4.64f);
                D.Report = { { TEXT("spark_fire"), .75f, 1.f } };
            }
            {   // mid range: a steady rhythm of heavy, exact shots
                auto& D = At(EFBWeapon::Repeater);
                D.Id = TEXT("repeater"); D.Name = TEXT("LEVER REPEATER");
                D.Interval = D.ClickInterval = .40f; D.Mag = 10; D.Reload = 1.75f; D.SparkCost = 1; D.Equip = .38f;
                D.Damage = 27; D.WeakSpot = 1.9f;
                D.FalloffStart = 4500; D.FalloffEnd = 7500; D.FalloffMin = .7f;
                D.Stand = .25f; D.Run = 1.3f; D.Air = 1.2f; D.BloomShot = .5f; D.BloomMax = 1.4f; D.AimedSpread = .05f;
                D.KickUp = .95f; D.KickSide = .22f; D.KickReturn = .9f;
                D.AimTime = .2f; D.AimZoom = .6f; D.AimMove = .72f;
                D.Mesh = TEXT("/Game/Firebird/Packs/PeriodArms/SK_lever_rifle.SK_lever_rifle");
                D.Anim = TEXT("/Game/Firebird/Packs/PeriodArms/SK_lever_rifle_Anim.SK_lever_rifle_Anim");
                D.bCycleShot = true;
                D.Hip = FVector(26, 12.5f, -15.5f); D.Sight = FVector(79, 0, 9.9f); D.SightRear = FVector(1, 0, 12.6f);
                D.Relief = 25; D.SightRing = 1.25f; D.SightPost = .9f;
                D.Muzzle = FVector(81.5f, 0, 5.0f); D.Support = FVector(33, 0, 1.0f);
                D.ViewKick = .95f; D.FlashSize = 1.2f;
                D.Report = { { TEXT("spark_fire"), .72f, .86f }, { TEXT("spark_hit_wall"), .25f, .7f } };
            }
            {   // up close: two barrels, a fixed pattern of eight, nothing past the next pillar
                auto& D = At(EFBWeapon::CoachGun);
                D.Id = TEXT("coachgun"); D.Name = TEXT("COACH GUN");
                D.Interval = D.ClickInterval = .34f; D.Mag = 2; D.Reload = 1.5f; D.SparkCost = 3; D.Equip = .4f;
                D.Damage = 10; D.WeakSpot = 1.5f; D.Pellets = 8; D.PelletCone = 3.1f;
                D.FalloffStart = 650; D.FalloffEnd = 2000; D.FalloffMin = .2f; D.Range = 4000;
                D.Run = .6f; D.Air = .8f; D.BloomShot = .4f; D.BloomMax = .8f; D.AimedSpread = .5f;
                D.KickUp = 2.4f; D.KickSide = .5f; D.KickReturn = .95f;
                D.AimTime = .15f; D.AimZoom = .82f; D.AimMove = .85f;
                D.Mesh = TEXT("/Game/Firebird/Packs/PeriodArms/SK_coach_gun.SK_coach_gun");
                D.Anim = TEXT("/Game/Firebird/Packs/PeriodArms/SK_coach_gun_Anim.SK_coach_gun_Anim");
                D.bCycleReload = true;
                D.Hip = FVector(26, 13, -15.5f); D.Sight = FVector(59.4f, 0, 7.9f); D.SightRear = FVector(5, 0, 11.4f);
                D.Relief = 30; D.SightPost = 1.4f;   // a bead and the long rib, as on a real one
                D.Muzzle = FVector(60.5f, 0, 4.65f); D.Support = FVector(28.5f, 0, .5f);
                D.ViewKick = 1.9f; D.FlashSize = 2.2f;
                D.Report = { { TEXT("spark_fire"), .95f, .62f }, { TEXT("hollow_break"), .4f, .6f } };
            }
            {   // hold it down: low damage a shot, climbs and spreads if you never let go
                auto& D = At(EFBWeapon::CoilCarbine);
                D.Id = TEXT("coil"); D.Name = TEXT("COIL CARBINE"); D.bAuto = true;
                D.Interval = D.ClickInterval = .105f; D.Mag = 28; D.Reload = 1.6f; D.SparkCost = 1; D.Equip = .35f;
                D.Damage = 11; D.WeakSpot = 1.6f;
                D.FalloffStart = 2200; D.FalloffEnd = 4500; D.FalloffMin = .55f;
                D.Stand = .35f; D.Run = 1.1f; D.Air = 1.f; D.BloomShot = .2f; D.BloomMax = 1.6f; D.BloomDecay = 1.2f; D.AimedSpread = .22f;
                D.KickUp = .26f; D.KickSide = .16f; D.KickReturn = .6f;
                D.AimTime = .19f; D.AimZoom = .68f; D.AimMove = .75f;
                D.Mesh = TEXT("/Game/Firebird/Packs/AetherArms/SK_coil_carbine.SK_coil_carbine");
                D.Anim = TEXT("/Game/Firebird/Packs/AetherArms/SK_coil_carbine_Anim.SK_coil_carbine_Anim");
                D.bCycleReload = true;
                D.Hip = FVector(26, 12.5f, -15); D.Sight = FVector(45, 0, 12.4f); D.SightRear = FVector(1, 0, 14.6f);
                D.Relief = 25; D.SightRing = 1.25f; D.SightPost = 1.2f;
                D.Muzzle = FVector(50, 0, 7.2f); D.Support = FVector(28, 0, 3.4f);
                D.ViewKick = .34f; D.FlashSize = .75f; D.Tracer = FLinearColor(1.f, .74f, .38f);
                D.Report = { { TEXT("spark_fire"), .4f, 1.55f }, { TEXT("spark_hit_hollow"), .3f, 1.5f } };
            }
            {   // far away: one exact shot through a scope, then work the bolt
                auto& D = At(EFBWeapon::LongRifle);
                D.Id = TEXT("longrifle"); D.Name = TEXT("LONG RIFLE");
                D.Interval = D.ClickInterval = 1.15f; D.Mag = 5; D.Reload = 2.3f; D.SparkCost = 3; D.Equip = .5f;
                D.Damage = 80; D.WeakSpot = 2.5f; D.Range = 20000; D.FalloffStart = D.FalloffEnd = 20000;
                D.Stand = 1.6f; D.Run = 2.4f; D.Air = 2.5f; D.BloomShot = 0; D.AimedSpread = 0.f;
                D.KickUp = 3.f; D.KickSide = .4f; D.KickReturn = .95f;
                D.AimTime = .28f; D.AimZoom = .3f; D.AimMove = .5f; D.bScope = true;
                D.Mesh = TEXT("/Game/Firebird/Packs/PeriodArms/SK_bolt_rifle.SK_bolt_rifle");
                D.Anim = TEXT("/Game/Firebird/Packs/PeriodArms/SK_bolt_rifle_Anim.SK_bolt_rifle_Anim");
                D.bCycleShot = true;
                D.Hip = FVector(25, 12.5f, -15.5f); D.AimAhead = 22; D.Sight = FVector(90, 0, 8.2f);
                D.Muzzle = FVector(96.6f, 0, 5.f); D.Support = FVector(36, 0, 0);
                D.ViewKick = 1.7f; D.FlashSize = 1.6f;
                D.Report = { { TEXT("spark_fire"), 1.f, .72f }, { TEXT("crack"), .35f, .7f } };
            }
            {   // a bolt of captured sun: slow to fly, bursts on what it meets, and can lift you
                auto& D = At(EFBWeapon::SunLance);
                D.Id = TEXT("sunlance"); D.Name = TEXT("SUN LANCE");
                D.Interval = D.ClickInterval = .9f; D.Mag = 1; D.Reload = 1.7f; D.SparkCost = 8; D.Equip = .55f;
                D.Damage = 75; D.WeakSpot = 1.f; D.BoltSpeed = 3600; D.BlastRadius = 380;
                D.Run = .5f; D.Air = .5f; D.BloomShot = 0;
                D.KickUp = 2.2f; D.KickSide = .3f; D.KickReturn = .95f;
                D.AimTime = .25f; D.AimZoom = .75f; D.AimMove = .65f;
                D.Mesh = TEXT("/Game/Firebird/Packs/AetherArms/SK_sun_lance.SK_sun_lance");
                D.Anim = TEXT("/Game/Firebird/Packs/AetherArms/SK_sun_lance_Anim.SK_sun_lance_Anim");
                D.bCycleReload = true;
                D.Hip = FVector(34, 21, -22);
                D.Sight = FVector(41.3f, 0, 16.2f); D.SightRear = FVector(2.3f, 0, 16.2f); D.Relief = 34;   // the model's own ring and bead
                D.Muzzle = FVector(52, 0, 8.5f); D.Support = FVector(24.5f, 0, 0);
                D.ViewKick = 1.6f; D.FlashSize = 2.f; D.Tracer = D.Glow = FLinearColor(1.f, .62f, .16f);
                D.Report = { { TEXT("ember_throw"), .9f, .6f }, { TEXT("spark_fire"), .5f, .6f } };
            }
            return W;
        }();
        return T;
    }

    // OLD WAR: shooting like the 2003 war shooters. docs/WEAPONS.md, "Two gun feels", says where the numbers start.
    // From the hip the cone is wide, wider for each shot and widest on the run. The sights take longer to come up
    // and are then almost exact. Each shot throws the sights well off the target, and they settle by themselves.
    const TArray<FFBWeaponDef>& OldWarTable()
    {
        static const TArray<FFBWeaponDef> T = []
        {
            TArray<FFBWeaponDef> W = Table();
            auto Feel = [&W](EFBWeapon K, float Stand, float Run, float Shot, float Max, float Up, float Side, float Return, float In, float Zoom, float Sway)
            {
                FFBWeaponDef& D = W[int32(K)];
                D.Stand = Stand; D.Run = Run; D.Air = Run;
                D.BloomShot = Shot; D.BloomMax = Max; D.BloomDecay = 3.25f;
                D.KickUp = Up; D.KickSide = Side; D.KickReturn = Return;
                D.AimTime = In; D.AimOut = In * 1.33f; D.AimZoom = Zoom; D.AimSway = Sway;
                D.AimedSpread = D.Pellets > 1 ? .5f : D.bScope ? 0.f : .05f;
                D.AimedKick = 1.f; D.AimedJump = .8f; D.ZoomKick = 0.f;
            };
            //                          stand  run   shot  max    up     side  back   in    zoom   sway
            Feel(EFBWeapon::Sixgun,      .8f,  2.6f, 1.f,  4.f,  1.15f, .4f,  .95f, .22f, .72f,  .10f);
            Feel(EFBWeapon::Repeater,    .8f, 3.75f, 1.f,  4.f,  1.6f,  .5f,  .95f, .30f, .625f, .12f);
            Feel(EFBWeapon::CoachGun,    .8f,  1.2f, .8f,  1.6f, 3.2f,  .8f,  .95f, .25f, .80f,  .08f);
            Feel(EFBWeapon::CoilCarbine, 1.f,  3.f,  .5f,  4.f,  .42f,  .32f, .80f, .26f, .65f,  .06f);
            Feel(EFBWeapon::LongRifle,  2.4f, 4.75f, 1.f,  4.f,  3.8f,  .7f,  .95f, .40f, .30f,  .30f);
            Feel(EFBWeapon::SunLance,    .6f,  1.5f, .8f,  2.f,  2.8f,  .5f,  .95f, .32f, .75f,  .12f);
            return W;
        }();
        return T;
    }
}

namespace FBWeapons
{
    const FFBWeaponDef& Get(uint8 Kind) { return Table()[Kind < Table().Num() ? Kind : 0]; }
    const FFBWeaponDef& GetOldWar(uint8 Kind) { return OldWarTable()[Kind < OldWarTable().Num() ? Kind : 0]; }

    uint8 Find(const FString& Id)
    {
        for (int32 i = 0; i < Table().Num(); ++i) if (Id.Equals(Table()[i].Id, ESearchCase::IgnoreCase)) return uint8(i);
        return 255;
    }

    FLinearColor RarityColor(uint8 Rarity)
    {
        // Period enamel and precious-metal ladder: Pewter, Verdigris Moss, Prussian Slate, Imperial Plum, Burnished Gold.
        static const FColor C[] = { FColor(178, 170, 158), FColor(124, 170, 96), FColor(102, 152, 184), FColor(168, 106, 172), FColor(234, 184, 72) };
        return FLinearColor::FromSRGBColor(C[FMath::Min<int32>(Rarity, UE_ARRAY_COUNT(C) - 1)]);
    }

    const TCHAR* RarityName(uint8 Rarity)
    {
        static const TCHAR* N[] = { TEXT("COMMON"), TEXT("UNCOMMON"), TEXT("RARE"), TEXT("EPIC"), TEXT("LEGENDARY") };
        return N[FMath::Min<int32>(Rarity, UE_ARRAY_COUNT(N) - 1)];
    }

    float RarityDamage(uint8 Rarity) { return 1.f + .06f * FMath::Min<int32>(Rarity, 4); }
    float RarityReload(uint8 Rarity) { return 1.f - .05f * FMath::Min<int32>(Rarity, 4); }

    uint8 RollRarity(float Luck)
    {
        const float L = FMath::Clamp(Luck, 0.f, 1.f);
        const float Weight[] = { FMath::Lerp(46.f, 8.f, L), FMath::Lerp(32.f, 24.f, L), FMath::Lerp(16.f, 34.f, L), FMath::Lerp(5.f, 23.f, L), FMath::Lerp(1.f, 11.f, L) };
        float Roll = FMath::FRand() * 100.f;
        for (int32 i = 0; i < UE_ARRAY_COUNT(Weight); ++i) { Roll -= Weight[i]; if (Roll < 0.f) return uint8(i); }
        return 0;
    }

    float Falloff(const FFBWeaponDef& D, float Distance)
    {
        if (Distance <= D.FalloffStart) return 1.f;
        if (Distance >= D.FalloffEnd) return D.FalloffMin;
        return FMath::Lerp(1.f, D.FalloffMin, (Distance - D.FalloffStart) / (D.FalloffEnd - D.FalloffStart));
    }

    FRotator PelletAim(const FFBWeaponDef& D, const FRotator& Aim, int32 Pellet, uint8 Seed)
    {
        if (Pellet <= 0 || D.Pellets <= 1) return Aim;   // the first one always goes where you aim
        // an even sunflower pattern, turned by the seed. Offsets are in the aim's own frame, so the
        // pattern keeps its shape when you look steeply up or down.
        const float R = FMath::Tan(FMath::DegreesToRadians(D.PelletCone * FMath::Sqrt(float(Pellet) / float(D.Pellets - 1))));
        const float A = Pellet * 2.39996f + Seed * .0245437f;
        return Aim.RotateVector(FVector(1.f, FMath::Cos(A) * R, FMath::Sin(A) * R)).Rotation();
    }

    float CapForCrack(float Damage, float Hp, float CrackBelow, bool bCracked, bool bWeakSpot)
    {
        if (bCracked || bWeakSpot || Hp <= CrackBelow) return Damage;
        return FMath::Min(Damage, FMath::Max(0.f, Hp - 1.f));
    }
}
