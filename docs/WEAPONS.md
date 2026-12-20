# Weapons: how they work, how to add one, and what to build next

Phoenix asked for guns, looks and aiming as good as Fortnite's, built so that more weapons
keep coming. That is the direction. Only Phoenix and the family can say when it feels right
(rule R2 of [REBOOT_PLAN.md](REBOOT_PLAN.md)). Nothing here counts as "done" until a person has played it.

## 1. What is in the game

| Weapon | Job | Damage | Weak spot | Shots a second | Loaded | Sparks a shot |
|---|---|---|---|---|---|---|
| Sixgun | always with you, exact | 16 | x2 | 3.3 held, 7 clicked | 6 | 1 |
| Lever Repeater | middle distance, steady | 27 | x1.9 | 2.5 | 10 | 1 |
| Coach Gun | up close | 8 x 10 | x1.5 | 2.9 | 2 | 3 |
| Coil Carbine | hold it down | 11 | x1.6 | 9.5 | 28 | 1 |
| Long Rifle | far away, scope | 80 | x2.5 | 0.9 | 5 | 3 |
| Sun Lance | bursts, lifts you | 75 in 3.8 m | none | 1 | 1 | 8 |

- **Three slots.** The sixgun always has the first. `1` `2` `3`, the mouse wheel or pad `Y` switch.
- **Pickups** stand in the hall in a ring of their rarity's colour. Walk over one with a free slot
  to take it. With full hands, look at it and press `E` (pad `X`) to swap.
- **Rarity** goes common, uncommon, rare, epic, legendary. Each step is 6% more damage and a 5%
  quicker reload. Later waves bring better ones. When the round ends everyone is back to the sixgun.
- **One kind of ammo.** All guns use sparks, so a stronger gun costs more of them.
- **A body shot never skips the rescue.** An unbroken shell is left on 1 HP, so it cracks and can be
  freed. Only a weak-spot shot can break one outright.

### Which parts change with the holder?

The same Sixgun serves First Torches, Market Gate and Bellfounders' Row.
The grip, recoil, hammer, extractor, chamber state and shot trace stay
together. The hero supplies the enamel on the shield and loading gate,
plus the metal fittings. On the Row, Vesper
adds gold edging and amber sights over that finish. The chamber marks
move with the drum. Loose pickups retain their original materials.

Use [the component table](PRIMITIVES_REFERENCE.md#street-and-weapon-components)
for material slots and [the street guide](LEVELS.md#compare-the-same-weapon)
to compare holders. Check the injured Hound on the road and the Wickman's
flame on the Row when a change could affect where shots land.

## 2. Where everything is

All in `engine/Source/Firebird`.

| File | What it does |
|---|---|
| `Private/FBWeapons.cpp` | **The table.** Every weapon is one entry. Start here |
| `Public/FBWeapons.h` | What each number in an entry means |
| `Private/FirebirdWeapons.cpp` | Switching, firing, spread, recoil, aim assist, damage, reloading |
| `Private/FirebirdWeaponView.cpp` | How a gun sits, aims, kicks and reloads in your hands, and in a teammate's |
| `Private/FBWeaponModel.cpp` | Builds long guns and caches each holder's finish in both views |
| `Private/FBSixgun.cpp` | Revolver, Vesper inlays, chamber indexing, glove and reload |
| `Private/FBHeroes.cpp` | Coat, trim and metal colors for each playable hero |
| `Private/FBWeaponHud.cpp` | Crosshair, scope, hit marks, damage numbers, slots, pickup prompt |
| `Private/FBWeaponPickup.cpp` | Pickups, and the armory that stocks a round |
| `Private/FBSunBolt.cpp` | The flying bolt of a launcher |
| `Private/FirebirdAutomationArms.cpp` | The test of every weapon |

The shooter draws a shot at once. The host decides what it hit. Everyone else draws the same
shot from the same seed. The comment at the top of `FirebirdWeapons.cpp` shows the steps.

## 3. Add a weapon

No code beyond the table is needed unless the weapon does something no weapon does yet.

1. Add its name to `enum class EFBWeapon` in `FBWeapons.h`, just before `Count`. Never reorder the list:
   the position is what the network sends.
2. In `FBWeapons.cpp`, copy the entry of the closest weapon, change the name in `At(EFBWeapon::...)`,
   and give it its own `Id` and `Name`.
3. Set the numbers. Section 4 says what to aim for.
4. Make the model with the pack forge ([PACK_FORGE.md](PACK_FORGE.md)): muzzle to +X, up +Z, origin
   at the grip, one animation holding one cycle of the moving parts. Name a glowing slot `M_AetherGlow`
   and a glass one `M_JarGlass`. To import only yours, set `$env:FB_FORGE_ONLY = "<asset>"`, then run
   `tools/editor/import_forge_asset.py` and `import_forge_rig.py` in the editor. Until it exists, leave
   `Mesh` pointing at the name it will have. The game shows the lever rifle in its place.
5. Fill in the model's points in centimetres: `Muzzle`, `Sight` (the front sight),
   `SightRear` (the point you look through), `Support` (the left hand). Aiming lays the line from
   `SightRear` to `Sight` along your view, `Relief` cm from the eye. Put `SightRear` 3 to 5 cm above the
   gun's top, or the gun hides the target. `SightRing` adds a fold-up rear ring (a negative number makes
   a notch) and `SightPost` a lit front post; leave both out if the model has its own sights.
6. Give the moving rig a named fittings slot from the component table.
   Run `./tools/ue-street.ps1 check finishes -Compile` to test both views.
7. Run `.\tools\ue-capture.ps1 -Scenario arms`. It tests every weapon in the table by itself.
8. Run `pwsh .\tools\ue-hall-test.ps1 -Carry`. Two copies of the game play Siege over LAN and are handed
   every gun in turn.
9. Open the pictures in the newest `captures/ue/arms-...` folder: `a` pickup, `b` hip, `c` aim, `d` fire,
   `e` cycle, `f` burst, `g` reload.

**Done when** the build says `FB_BUILD ok`, both tests pass, and a person has seen the pictures.

## 4. Tuning

A Hollow has 40 HP and cracks at 15. The Titan has 720, and 420 more for each extra player. A Firebird has 100, and takes a
quarter more in duels.

- **Seconds to crack a Hollow** = (25 / Damage, rounded up, minus 1) x `Interval`. Keep main guns between 0 and 0.6.
- **Feels weak:** raise `ViewKick`, `FlashSize` and the volume in `Report` before raising `Damage`.
- **Hard to control:** lower `KickUp`, or raise `KickReturn` (the share of the climb that comes back by itself).
- **Sprays too easily:** raise `BloomShot`, or lower `BloomDecay`.
- **Slow to aim:** lower `AimTime`. Above 0.3 s feels heavy.
- **Too good far away:** bring `FalloffStart` in. 100 is one metre.
- **Burns through sparks:** lower `SparkCost`.

Change one number, build, play it, then change the next. Write what Phoenix said in [REBOOT_LOG.md](REBOOT_LOG.md).

## 5. The roadmap

Highest value first. Do one step at a time, in order, unless Phoenix picks another.
After each step: build, run `arms` and `gun`, add to the log, commit.

0. **Give the Titan enough life.** Built on 2026-12-15 (5737564): 720 HP, 420 more for each extra player, and
   it always lives to show one fan and one ring. *Done when* a `-Carry` run on that build sees both attacks.
1. **Phoenix plays all six.** In Siege, find each gun and use it for a whole wave. Ask: which one
   do you pick up again? Which one do you leave? Write down the exact words.
   *Done when* the log has an answer for each gun and the table has been changed to match.
2. **Real sounds.** Every gun now layers sounds made for the sixgun (`Report` in the table).
   Find a recorded shot, a tail and a reload for each gun (rule R5: not made by script; rule R9:
   ask before paying). Import to `/Game/Firebird/Sounds` and put the names in `Report`.
   *Done when* Phoenix can tell the six guns apart with closed eyes.
3. **Review the modelled Sixgun.** Watch the wrist settle after a shot and
   follow one spent chamber through extraction, loading and hammer recovery.
   Compare the standard finish with Vesper under the Row's lamps. Record what Phoenix can see.
4. **Review hand contact.** Use the Sixgun's jointed period glove as the
   starting point. Check the off hand at the lever, bolt and breech on each long gun.
   *Done when* no picture in an `arms` run shows a hand floating or passing through the gun.
5. **Teammates hold long guns with two hands.** The figure still aims every gun like a pistol. Add
   a rifle pose to the player animation and pick it when `Support` is set.
   *Done when* a LAN picture of the other player shows both hands on the rifle.
6. **Muzzle flash and smoke in Niagara.** Replace the flat shapes in `ShotFx` with one effect that takes
   colour and size from the table. *Done when* a fight holds the frame rate it had before.
7. **The AI rival uses weapons.** It only fires the sixgun. Let it walk to a pickup, keep the
   better gun and choose by distance. *Done when* a Veteran rival wins a race holding a picked-up gun.
8. **A practice range.** A room off the menu with every gun on a rack, targets at 5, 15, 40 and 80 m, and
   damage shown. A person builds the room (rule R4). *Done when* Phoenix can try any gun in 10 seconds.
9. **Hollows drop weapons.** A Bellkeeper or Titan leaves a rare one where it was freed. Use
   `AFBWeaponPickup::Fill`. *Done when* it happens in a Siege run and the test still passes.
10. **Holder skins are automatic.** Run `./tools/ue-street.ps1 capture finishes`
    and check a teammate's gun in a LAN game. A separate saved skin picker
    and stat-changing attachments remain possible future work.

### Ideas for new weapons

Period guns from 1870 to 1910, or aether arms (rule R7). Each one needs a job no other gun has.

| Idea | Its job | New code? |
|---|---|---|
| Pump shotgun | five slower shells instead of two fast ones | no |
| Gallery carbine | quiet, tiny, very fast taps on weak spots | no |
| Mortar pistol | a bolt that drops, to reach behind cover | gravity in `FBSunBolt` |
| Arc coil | jumps from one Hollow to the next | a chain step in `Server_Fire` |
| Thrown ember jar | a burst you can bounce | a throw key and a bouncing bolt |

### A decision for Phoenix

Fortnite is seen from over the shoulder and Firebird from your own eyes. Everything above works in
either view. A shoulder camera is a big change to how the game feels, so it is not planned unless he asks.
