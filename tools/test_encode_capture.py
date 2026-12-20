"""Run with python -m pytest -q tools/test_encode_capture.py."""

import json
import shutil
import subprocess

import pytest

from encode_capture import encode, timeline


@pytest.fixture
def capture(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    for name in ("f_00000", "f_00001"):
        (frames / f"{name}.png").write_bytes(b"invalid png")
    for name in ("hit", "skip", "land"):
        (tmp_path / f"{name}.png").write_bytes(b"invalid png")
    return dict(scenario="gun", frames=2, shots=["hit", "skip", "land"],
                video_keys=[[1, "hit"], [1, "skip"], [2, "land"]])


def test_adjacent_and_last_stills(tmp_path, capture):
    assert [p.stem for p in timeline(tmp_path, capture)] == [
        "f_00000", "hit", "skip", "f_00001", "land"
    ]


def test_legacy_capture(tmp_path, capture):
    expected = timeline(tmp_path, capture)
    del capture["video_keys"]
    log = tmp_path / "game.log"
    log.write_text("".join(f'Tracing Screenshot "{p.stem}" taken\n' for p in expected))
    assert timeline(tmp_path, capture) == expected
    log.write_text("")
    with pytest.raises(ValueError, match="trace"):
        timeline(tmp_path, capture)


@pytest.mark.parametrize("name", ["hit.png", "frames/f_00001.png"])
def test_missing_input(tmp_path, capture, name):
    (tmp_path / name).unlink()
    with pytest.raises(ValueError, match="Missing or empty"):
        timeline(tmp_path, capture)


@pytest.mark.parametrize("key", [[0, "skip"], [3, "skip"], [1, "hit"], [1, "../skip"]])
def test_bad_order_repeated_or_unsafe_name(tmp_path, capture, key):
    capture["video_keys"][1] = key
    with pytest.raises(ValueError):
        timeline(tmp_path, capture)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg")
def test_encoder_error_preserves_previous_video_and_frames(tmp_path, capture):
    (tmp_path / "summary.json").write_text(json.dumps(capture))
    video = tmp_path / "gun.mp4"
    video.write_bytes(b"previous")
    with pytest.raises((OSError, subprocess.CalledProcessError)):
        encode(tmp_path)
    assert video.read_bytes() == b"previous"
    assert len(timeline(tmp_path, capture)) == 5


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="requires video tools")
def test_encoded_movie_keeps_bright_contact_ticks(tmp_path, capture):
    (tmp_path / "summary.json").write_text(json.dumps(capture))
    for color, folder in (("black", tmp_path / "frames"), ("white", tmp_path)):
        png = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={color}:s=32x32",
            "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1",
        ])
        for path in folder.glob("*.png"):
            path.write_bytes(png)
    encode(tmp_path)
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", tmp_path / "gun.mp4",
        "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1",
    ])
    assert [sample > 128 for sample in pixels[::32 * 32]] == [False, True, True, False, True]
