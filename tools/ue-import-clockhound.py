"""Import the clockwork hound into /Game/Firebird/BadGuys. Run through ue-import-clockhound.ps1.

It wears the torch men's material and comes in the same way, so this is their script with other names."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'ue-import-torch-men.py').read_text(encoding='utf-8')
for a, b in (("'/Game/FirebirdMen'", "'/Game/Firebird/BadGuys'"), ('T_TM_', 'T_CH_'), ("'M_FB_Man'", "'M_BG_ClockHound'"), ("'M_FB_Goggles'", "'M_BG_ClockHoundGlass'"),
             ("('Torchman', 'Warden')", "('ClockHound',)"), ('FB_MEN_', 'FB_HOUND_'), ("'FB_MEN %s", "'FB_HOUND %s")):
    if a not in src:
        raise RuntimeError('ue-import-torch-men.py changed: no ' + a)
    src = src.replace(a, b)
exec(compile(src, 'ue-import-clockhound', 'exec'))
