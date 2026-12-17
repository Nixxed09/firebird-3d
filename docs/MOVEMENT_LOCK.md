# Movement lock

Phoenix likes how Firebird moves (said 2026-12-16). **The movement is finished. Build everything else
around it.** Nobody changes these numbers unless Phoenix plays the change and says yes.

Check before every commit that touches the player, heroes, weapons or levels:

```
.\tools\check-movement-lock.ps1
```

It fails if any number below has changed, or if a hero changes run speed or dash recharge.

## What is locked

Feel, with the numbers in code (`engine/Source/Firebird/Public/FirebirdCharacter.h` and
`Private/FirebirdCharacter.cpp`):

| Part | Number |
|---|---|
| Run speed | 1000 cm/s, acceleration 9500, braking 6500, ground friction 9 |
| Jump | speed 640, gravity 1.6, air control `0.55 * 7000 / 9500` |
| Forgiveness | coyote time 0.12 s, jump buffer 0.12 s |
| Ember Dash | 2 charges, 2300 cm/s for 0.16 s, leaves at 1150, one charge back every 1.1 s, works in the air |
| Slide | starts above 600 cm/s, boost 1300, up to 1.1 s, low friction 0.4, braking 450 |
| Crouch | 360 cm/s, half height 46, camera 24 crouched / 68 standing |
| View | field of view 100; mouse 0.055 degrees per count; stick 230 / 160 degrees per second |

The checker's list of exact lines is `tools/movement-lock.json`. The last feel run that passed all six
checks (coyote jump, dash over the gap, slide under the gate, read and dodge) is in
`docs/evidence/movement-lock/feel-baseline.json`.

## Rules

1. **Heroes change looks, health, reload, bell and heals. They do not change movement.** `SpeedMult` and
   `DashMult` stay `1.0` for every hero in `FBHeroes.cpp`. *Why:* a 10% faster hero is a different game in a
   duel, and on the LAN everyone should move the same way.
2. **Levels fit the movement, not the other way round.** Gaps are sized for a jump plus a dash, slide gates are
   110 cm, and lanes have room to dash sideways. If a level feels slow, change the level. Sizes:
   [MOVEMENT_REACH.md](MOVEMENT_REACH.md).
3. **Weapons do not slow you down** (no weight or aim slowdown) unless Phoenix plays it and asks for it.
4. **To change a number:** make the change behind a console variable or on a test branch, Phoenix plays both
   side by side, and his words go in `docs/REBOOT_LOG.md`. Then update this file, `tools/movement-lock.json`,
   and the feel baseline together, in one commit.
5. After any change to `FirebirdCharacter.cpp`, run `.\tools\ue-capture.ps1 -Scenario feel`. All six proofs
   must still pass.
