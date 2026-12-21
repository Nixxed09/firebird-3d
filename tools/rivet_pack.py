"""Create a private standalone Windows playtest and bind it to a local screening."""
import argparse
import hashlib
import json
import mmap
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rivet

ARCHIVE = "Firebird-Rivet-Windows.zip"
BINARY = "Firebird/Binaries/Win64/Firebird.exe"
MAP = "/Game/Firebird/Maps/L_TownTwinDay"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def launcher(opponent="", watch=""):
    args = f" {MAP} -FBRivet={opponent}" if opponent else ""
    if watch:
        args += " -FBRivetWatch="+watch
    return ('@echo off\r\ncd /d "%~dp0"\r\nstart "" "Firebird\\Binaries\\Win64\\Firebird.exe"'
            + args + " -windowed -ResX=1600 -ResY=900\r\n")


def champion_launchers(champions):
    if not champions or len(champions)!=len(set(champions)) or any(c not in rivet.CLUBS for c in champions):
        raise ValueError("Expected distinct league clubs")
    return {("Beat the Champion.cmd" if len(champions)==1 else f"Beat Champion {club.title()}.cmd"):
            launcher(club) for club in champions}


def pack(package, dest, champions=None):
    exe = package/BINARY
    content = package/"Firebird/Content/Paks"
    if not exe.is_file() or not (content/"Firebird-Windows.ucas").is_file():
        raise ValueError("Expected a packaged Windows game")
    with exe.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        if any(binary.find(word.encode("utf-16le")) < 0 for word in ("rivet-rt2","FBRivetWatch=")):
            raise ValueError("This executable lacks the real-time RIVET opponents")
    dest.mkdir(parents=True, exist_ok=True)
    binary_hash = digest(exe)
    assets = digest(content/"Firebird-Windows.ucas")
    build = hashlib.sha256((binary_hash+assets).encode()).hexdigest()[:16]
    archive = dest/ARCHIVE
    tmp = archive.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp,"w",allowZip64=True) as z:
        for path in sorted(package.rglob("*")):
            rel = path.relative_to(package)
            if not path.is_file() or rel.parts[0] not in ("Firebird","Engine","Firebird.exe","NOTICES.txt"):
                continue
            if "Saved" in rel.parts or path.suffix.lower() in (".pdb",".log",".dmp"):
                continue
            z.write(path, rel.as_posix())
        z.writestr("BUILD-INFO.txt",f"Game: firebird-coop\nBuild id: {build}\nConfiguration: Development\nRivet: rt2\n")
        z.writestr("Play Firebird.cmd",launcher())
        z.writestr("Beat Crown.cmd",launcher("crown"))
        z.writestr("Face Foundry.cmd",launcher("foundry"))
        z.writestr("Watch Foundry vs Spire.cmd",launcher("spire","foundry"))
        intro=""
        if champions is not None:
            for name,command in champion_launchers(champions).items():
                z.writestr(name,command)
                intro+=f"Open {name} for the season challenge.\r\n"
            intro+="Beat Crown is a separate match against the house AI.\r\n\r\n"
        z.writestr("START HERE.txt",
            "RIVET  /  FIREBIRD     Windows playtest\r\n\r\n"+intro+
            "Extract the entire ZIP first. Open Beat Crown.cmd to take Foundry's place.\r\n"
            "Face Foundry.cmd puts the rushing club on the other side.\r\n"
            "Watch Foundry vs Spire.cmd runs a new match between agents.\r\n"
            "To pick another opponent open Play Firebird.cmd, then Play > Duel > Twin Yards (Day).\r\n"
            "Highlight RIVET Duel, use left or right, then Enter or A.\r\n"
            "First to three tags. R or A for a rematch. Esc or Start for the menu.\r\n"
            "Match scores stay in Firebird/Saved/Rivet. This edition runs offline.\r\n")
    with zipfile.ZipFile(tmp) as z:
        bad = z.testzip()
        if bad:
            raise ValueError("Corrupt archive member "+bad)
    tmp.replace(archive)
    record = dict(id="opening-beat-crown",audience="local",policy="rivet-rt2",opponent="crown",
                  edition=dest.name,build=build,exe=binary_hash,content=assets,
                  size=archive.stat().st_size,sha256=digest(archive))
    if champions is not None:
        record.update(id=dest.parent.name+"-beat-the-champion",opponent=champions)
    (dest/"challenge.json").write_text(json.dumps(record,indent=2))
    return record


def offer(dest):
    path = dest/"challenge.json"
    if not path.exists():
        return None
    record = json.loads(path.read_text())
    archive = dest/ARCHIVE
    if (record.get("id")!="opening-beat-crown" or record.get("edition")!=dest.name or
            record.get("audience")!="local" or record.get("opponent")!="crown" or
            record.get("policy")!="rivet-rt2" or not archive.is_file() or
            archive.stat().st_size!=record.get("size") or digest(archive)!=record.get("sha256")):
        return None
    return record


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("package",type=Path)
    p.add_argument("day",type=rivet.name)
    args=p.parse_args()
    print(pack(args.package.resolve(), rivet.OUT/args.day))
