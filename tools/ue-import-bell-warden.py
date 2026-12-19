"""Import the Tartarian Brass Bellkeeper into /Game/Firebird/BadGuys. Run through ue-import-bell-warden.ps1."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'ue-import-torch-men.py').read_text(encoding='utf-8')
for a, b in (("'/Game/FirebirdMen'", "'/Game/Firebird/BadGuys'"),
             ('T_TM_', 'T_BW_'),
             ("'M_FB_Man'", "'M_BG_BellWarden'"),
             ("'M_FB_Goggles'", "'M_BG_BellWardenGlass'"),
             ("('Torchman', 'Warden')", "('BellWarden',)"),
             ('FB_MEN_', 'FB_BWARDEN_'),
             ("'FB_MEN %s", "'FB_BWARDEN %s")):
    if a not in src:
        raise RuntimeError('ue-import-torch-men.py changed: no ' + a)
    src = src.replace(a, b)
exec(compile(src, 'ue-import-bell-warden', 'exec'))
