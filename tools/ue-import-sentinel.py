"""Import the Clockwork Sentinel (SK_FB_Sentinel) into /Game/Firebird/BadGuys."""
from pathlib import Path
src = (Path(__file__).resolve().parent / 'ue-import-torch-men.py').read_text(encoding='utf-8')
for a, b in (("'/Game/FirebirdMen'", "'/Game/Firebird/BadGuys'"),
             ('T_TM_', 'T_CS_'),
             ("'M_FB_Man'", "'M_BG_Sentinel'"),
             ("'M_FB_Goggles'", "'M_BG_SentinelGlass'"),
             ("('Torchman', 'Warden')", "('Sentinel',)"),
             ('FB_MEN_', 'FB_SENTINEL_'),
             ("'FB_MEN %s", "'FB_SENTINEL %s")):
    if a not in src:
        raise RuntimeError('ue-import-torch-men.py changed: no ' + a)
    src = src.replace(a, b)
exec(compile(src, 'ue-import-sentinel', 'exec'))
