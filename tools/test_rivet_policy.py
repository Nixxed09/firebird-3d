"""Run the actual portable C++ club policies against Python decision fixtures."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import rivet


class NativeClubs(unittest.TestCase):
    def test_same_choices(self):
        header = Path(__file__).resolve().parents[1]/"engine/Source/Firebird/Public/FBRivetPolicy.h"
        src = ['#include "' + header.as_posix() + '"', 'using namespace FBRivet;', 'int main() {']
        checks = []
        for club in rivet.CLUBS:
            brain = rivet.Player()
            src.append('{ Mind m;')
            for i, distance in enumerate([0]*12 + [6, 4, 1, 9, 13, 14, 0, 5, 0, 8, 1, 0, 0, 7], 1):
                view = dict(turn=i, dead=False, deaths=int(i>=24), score=int(i>=19),
                            speed=(0 if i%3==0 else 120), pitch=8, ammo=i%7,
                            reload=i%2, tinder=i%2,
                            visible=[dict(yaw=12, pitch=-4, metres=distance)] if distance else [])
                cmd = brain(view,club)
                if i == 24:
                    src.append('m=Mind(); m.Respawned=true;')
                src.append('{ View v; v.Speed=%d; v.Pitch=8; v.Ammo=%d; v.Score=%d; v.Reloading=%d; v.CanThrow=%d;'
                           % (view["speed"],view["ammo"],view["score"],view["reload"],1-view["tinder"]))
                if distance:
                    src.append(f'v.Visible=true; v.Metres={distance}; v.YawError=12; v.PitchError=-4;')
                src.append(f'const auto a=m.Decide({club.title()},v);')
                checks.append((club,i))
                keys = 'frames yaw pitch forward right fire aim jump dash reload throw fist'.split()
                for key in keys:
                    val = float(cmd.get(key,0))
                    src.append(f'if (a.{key.title()} != {val}) return {len(checks)};')
                src.append('}')
            src.append('}')
        src.append('return 0; }')
        with tempfile.TemporaryDirectory() as tmp:
            code = Path(tmp)/"verify.cpp"
            code.write_text("\n".join(src))
            compiler = shutil.which("clang++") or shutil.which("g++")
            if compiler:
                build = [compiler, "-std=c++17", code.name, "-o", "verify.exe"]
            else:
                vc = Path("C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Auxiliary/Build/vcvars64.bat")
                if not vc.exists():
                    self.skipTest("Run on a UE build machine with a C++ compiler")
                build = f'cmd.exe /d /s /c "call "{vc}" >nul && cl /nologo /std:c++17 verify.cpp"'
            subprocess.run(build, cwd=tmp, check=True)
            result = subprocess.run([str(Path(tmp)/"verify.exe")], cwd=tmp)
            if result.returncode:
                self.fail(f"action mismatch at {checks[result.returncode-1]}")


if __name__ == "__main__":
    unittest.main()
