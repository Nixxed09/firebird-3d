"""Encode an Unreal capture, including the ticks reserved for named stills."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile


def legacy_keys(root, count, shots):
    """Older builds left the ordering only in Unreal's screenshot trace."""
    keys = []
    index = 0
    with (root / "game.log").open(encoding="utf-8-sig", errors="replace") as log:
        for line in log:
            match = re.search(r'Tracing Screenshot "([^"]+)" taken', line)
            if not match:
                continue
            name = match[1]
            if name == f"f_{index:05d}":
                index += 1
            elif name in shots:
                keys.append((index, name))
    if index != count or [name for _, name in keys] != shots:
        raise ValueError("Incomplete screenshot trace in this older capture")
    return keys


def timeline(root, summary):
    count = summary["frames"]
    if type(count) is not int or count <= 0:
        raise ValueError("No numbered frames. Build Firebird and capture with -Video")
    shots = list(filter(None, summary["shots"]))
    keys = summary.get("video_keys")
    if keys is None:
        keys = legacy_keys(root, count, shots)
    files = []
    names = set()
    start = 0
    for index, name in keys:
        if type(index) is not int or not start <= index <= count:
            raise ValueError(f"Out-of-order shot {name} at {index}")
        if not re.fullmatch(r"[\w -]+", name) or name in names:
            raise ValueError(f"Invalid or repeated screenshot name: {name}")
        names.add(name)
        files.extend(root / "frames" / f"f_{i:05d}.png" for i in range(start, index))
        files.append(root / f"{name}.png")
        start = index
    if missing := set(shots) - names:
        raise ValueError(f"Missing shot timing: {sorted(missing)}")
    files.extend(root / "frames" / f"f_{i:05d}.png" for i in range(start, count))
    for path in files:
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty frame: {path}")
    return files


def encode(root):
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8-sig"))
    scenario = summary["scenario"]
    if not re.fullmatch(r"[\w-]+", scenario):
        raise ValueError("Invalid scenario name")
    files = timeline(root, summary)
    video = root / f"{scenario}.mp4"
    # Stream the PNGs in tick order without renaming or duplicating a run.
    # Keep an existing good MP4 intact until the replacement is complete.
    with tempfile.TemporaryDirectory(dir=root) as folder:
        temp = Path(folder) / video.name
        command = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-xerror", "-framerate", "30",
            "-f", "image2pipe", "-vcodec", "png", "-i", "pipe:0", "-c:v", "libx264",
            "-threads", "3", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", temp,
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
            for path in files:
                process.stdin.write(path.read_bytes())
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)
        actual = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=nb_frames", "-of", "csv=p=0", temp,
        ], text=True).strip()
        if actual != str(len(files)):
            raise ValueError(f"Encoded {actual} of {len(files)} frames")
        temp.replace(video)
    print(f"FB_VIDEO {video} ({actual} frames including {len(files) - summary['frames']} stills)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="Capture folder containing summary.json and frames/")
    args = parser.parse_args()
    try:
        encode(args.capture)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Video failed: {error}\nRaw files retained in {args.capture}\n")
