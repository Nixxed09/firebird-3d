"""Import the Tartarian Iron Giant into /Game/Firebird/BadGuys. Run through ue-import-iron-giant.ps1."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'ue-import-torch-men.py').read_text(encoding='utf-8')
for a, b in (("'/Game/FirebirdMen'", "'/Game/Firebird/BadGuys'"),
             ('T_TM_', 'T_IG_'),
             ("'M_FB_Man'", "'M_BG_IronGiant'"),
             ("'M_FB_Goggles'", "'M_BG_IronGiantGlass'"),
             ("('Torchman', 'Warden')", "('IronGiant',)"),
             ('FB_MEN_', 'FB_GIANT_'),
             ("'FB_MEN %s", "'FB_GIANT %s")):
    if a not in src:
        raise RuntimeError('ue-import-torch-men.py changed: no ' + a)
    src = src.replace(a, b)
exec(compile(src, 'ue-import-iron-giant', 'exec'))
