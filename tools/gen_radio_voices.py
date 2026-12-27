"""Generate 1889 brass-telegraph voiced radio WAVs for all Firebird contracts.

Parses engine/Source/Firebird/Private/FBContract.cpp directly so voice clips stay
100% synchronized with in-game dialogue, synthesizes each speaker with a distinct
neural voice (edge-tts, zero API billing), and runs a custom scipy/numpy 1889
spark-gap brass radio DSP chain (relay click-in, Reckoner crimson chime vs ally
brass ping, 260-3800 Hz band-pass, presence boost, subtle carbon-mic warmth,
crackle floor, relay click-out).

Outputs:
  engine/Content/Firebird/Audio/Radio/Source/radio_<contract>_*.wav
  docs/evidence/ue-sound/radio-cast-reel.wav (audition reel of all 8 actors)
"""
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import edge_tts
import numpy as np
from scipy import signal

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACT_CPP = os.path.join(ROOT, "engine", "Source", "Firebird", "Private", "FBContract.cpp")
CONTRACTS_JSON_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "Data", "Contracts")
OUT_DIR = os.path.join(ROOT, "engine", "Content", "Firebird", "Audio", "Radio", "Source")
REEL_PATH = os.path.join(ROOT, "docs", "evidence", "ue-sound", "radio-cast-reel.wav")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

# Distinct 1889 character cast (voice, rate, pitch)
CAST = {
    "RECKONER":      ("en-GB-RyanNeural",              "-8%",  "-6Hz"),
    "CAPT. VANE":    ("en-US-SteffanNeural",           "-4%",  "-10Hz"),
    "CLARA":         ("en-US-AvaMultilingualNeural",   "-2%",  "-3Hz"),
    "ELDER LIN":     ("en-HK-SamNeural",               "-8%",  "-8Hz"),
    "RILEY":         ("en-GB-SoniaNeural",             "+4%",  "+2Hz"),
    "ODO":           ("en-IE-ConnorNeural",            "-6%",  "-7Hz"),
    "HARBOR MASTER": ("en-AU-WilliamNeural",           "-4%",  "-8Hz"),
    "PHOENIX":       ("en-US-BrianMultilingualNeural", "+0%",  "-2Hz"),
}


def unescape_cpp(s: str) -> str:
    return s.replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")


def parse_contracts(cpp_path: str):
    """Extract all contract radio cues directly from FBContract.cpp."""
    with open(cpp_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Match each contract block starting from // <idx>: ... { TEXT("id"),
    # Extract string literals per contract reliably by splitting on the All = { ... }; table.
    m_table = re.search(r"static (?:const )?TArray<FFBContractDef> All = \{(.*?)\n        \};", text, re.S)
    if not m_table:
        raise RuntimeError("Could not locate All contract table in FBContract.cpp")
    body = m_table.group(1)

    # Split top-level contract entries by comment marker "// N: "
    chunks = re.split(r"(?=// \d+: )", body)
    cues = []
    for ch in chunks:
        if not ch.strip().startswith("//"):
            continue
        strs = [unescape_cpp(x) for x in re.findall(r'TEXT\("((?:\\.|[^"\\])*)"\)', ch)]
        if len(strs) < 14:
            continue
        cid = strs[0]
        boss_radio = strs[7]
        reckoner_radio = strs[8]
        epilogue_radio = strs[9]
        # strs[10] = ArtifactName, strs[11] = ChronicleHeadline, strs[12] = LedgerClue
        # Remaining strings from index 13 onward are stages, each stage has 5 TEXT(...) fields:
        # Goal, Marker, ActionVerb, Radio, FollowUpRadio
        stage_strs = strs[13:]
        stage_idx = 0
        i = 0
        while i + 4 < len(stage_strs):
            radio_a = stage_strs[i + 3]
            radio_b = stage_strs[i + 4]
            cues.append((f"radio_{cid}_s{stage_idx}_a", radio_a))
            if radio_b.strip():
                cues.append((f"radio_{cid}_s{stage_idx}_b", radio_b))
            stage_idx += 1
            i += 5
        cues.append((f"radio_{cid}_boss", boss_radio))
        if reckoner_radio.strip():
            cues.append((f"radio_{cid}_reckoner", reckoner_radio))
        if epilogue_radio.strip():
            cues.append((f"radio_{cid}_epilogue", epilogue_radio))

    # Also parse dynamic Neighbor-Memory Callbacks table
    m_mem = re.search(r"static const TArray<FFBMemoryCallbackDef> Mem = \{(.*?)\n        \};", text, re.S)
    if m_mem:
        mem_strs = [unescape_cpp(x) for x in re.findall(r'TEXT\("((?:\\.|[^"\\])*)"\)', m_mem.group(1))]
        j = 0
        while j + 2 < len(mem_strs):
            mid, _trig, mradio = mem_strs[j], mem_strs[j + 1], mem_strs[j + 2]
            cues.append((f"radio_mem_{mid}", mradio))
            j += 3

    # Also parse zero-C++ JSON contracts in engine/Content/Firebird/Data/Contracts/*.json
    if os.path.isdir(CONTRACTS_JSON_DIR):
        seen_cues = {k for k, _ in cues}
        for fname in sorted(os.listdir(CONTRACTS_JSON_DIR)):
            if not fname.endswith(".json"):
                continue
            with open(os.path.join(CONTRACTS_JSON_DIR, fname), "r", encoding="utf-8") as jf:
                data = json.load(jf)
            cid = str(data.get("id") or "").strip()
            if not cid:
                continue
            def add_cue(k: str, text: str):
                if text and text.strip() and k not in seen_cues:
                    seen_cues.add(k)
                    cues.append((k, text.strip()))
            add_cue(f"radio_{cid}_boss", str(data.get("boss_radio") or ""))
            add_cue(f"radio_{cid}_reckoner", str(data.get("reckoner_radio") or ""))
            add_cue(f"radio_{cid}_epilogue", str(data.get("epilogue_radio") or ""))
            for si, st in enumerate(data.get("stages") or []):
                add_cue(f"radio_{cid}_s{si}_a", str(st.get("radio") or ""))
                add_cue(f"radio_{cid}_s{si}_b", str(st.get("followup") or ""))
    return cues


def split_speaker(line: str):
    if ": " in line:
        who, spoken = line.split(": ", 1)
        if who.strip().upper() in CAST:
            return who.strip().upper(), spoken.strip()
    return "PHOENIX", line.strip()


def clean_for_speech(spoken: str) -> str:
    # Make em-dashes natural dramatic pauses for neural TTS
    s = spoken.replace(" — ", ", ... ").replace("—", ", ")
    s = s.replace("minus-one", "minus one")
    return s


def synth_relay_intro(is_reckoner: bool, rng: np.random.Generator) -> np.ndarray:
    """1889 brass spark-gap telegraph switch click + harmonic chime."""
    dur = 0.24 if is_reckoner else 0.16
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    out = np.zeros_like(t)

    # Mechanical brass relay snap (first 18 ms)
    n_snap = int(SR * 0.018)
    snap = rng.standard_normal(n_snap) * np.exp(-np.linspace(0, 8, n_snap))
    b_hp, a_hp = signal.butter(2, [900 / (SR / 2), 3400 / (SR / 2)], btype="band")
    out[:n_snap] += signal.lfilter(b_hp, a_hp, snap) * 0.35

    if is_reckoner:
        # Ominous cold iron bell minor-second / fifth hijack pulse
        env = np.exp(-t * 9.5) * np.minimum(1.0, t / 0.008)
        bell = (
            0.22 * np.sin(2 * np.pi * 196.0 * t)
            + 0.16 * np.sin(2 * np.pi * 293.66 * t)
            + 0.12 * np.sin(2 * np.pi * 415.30 * t)
        ) * env
        # Brief high-voltage static burst before Reckoner speaks
        burst_n = int(SR * 0.08)
        burst = rng.standard_normal(burst_n) * np.exp(-np.linspace(0, 4, burst_n)) * 0.16
        out[:burst_n] += signal.lfilter(b_hp, a_hp, burst)
        out += bell
    else:
        # Warm twin-tone Ashgate brass telegraph chime
        env = np.exp(-t * 18.0) * np.minimum(1.0, t / 0.005)
        chime = (0.16 * np.sin(2 * np.pi * 659.25 * t) + 0.10 * np.sin(2 * np.pi * 987.77 * t)) * env
        out += chime
    return out


def synth_relay_outro(rng: np.random.Generator) -> np.ndarray:
    dur = 0.08
    n_s = int(SR * dur)
    t = np.linspace(0, dur, n_s, endpoint=False)
    click = rng.standard_normal(n_s) * np.exp(-t * 65.0) * 0.25
    b, a = signal.butter(2, [700 / (SR / 2), 2600 / (SR / 2)], btype="band")
    return signal.lfilter(b, a, click)


def apply_1889_radio_dsp(samples: np.ndarray, is_reckoner: bool, seed: int) -> np.ndarray:
    """Apply authentic 1889 brass spark-gap telegraph EQ & warmth."""
    rng = np.random.default_rng(seed)
    x = samples.astype(np.float64)
    if x.size == 0:
        return x

    # Trim leading/trailing near-silence tightly so HUD timing feels snappy
    peak = np.max(np.abs(x))
    if peak > 1e-6:
        x = x / peak
        nz = np.where(np.abs(x) > 0.015)[0]
        if nz.size > 0:
            lo = max(0, nz[0] - int(SR * 0.03))
            hi = min(x.size, nz[-1] + int(SR * 0.06))
            x = x[lo:hi]

    # 1. Carbon-microphone band-pass (260 Hz - 3800 Hz; slightly colder/crisper for Reckoner)
    lo_hz = 240.0 if is_reckoner else 260.0
    hi_hz = 4000.0 if is_reckoner else 3700.0
    sos_bp = signal.butter(3, [lo_hz, hi_hz], btype="bandpass", fs=SR, output="sos")
    y = signal.sosfilt(sos_bp, x)

    # 2. Clarity presence bump around 1.85 kHz so speech cuts through gunfire
    sos_pres = signal.butter(2, [1300.0, 2500.0], btype="bandpass", fs=SR, output="sos")
    y = y + 0.32 * signal.sosfilt(sos_pres, y)

    # 3. Warm tube / carbon soft saturation
    drive = 1.65 if is_reckoner else 1.45
    y = np.tanh(y * drive) / np.tanh(drive)

    # 4. Subtle spark-gap radio crackle bed (-35 dB)
    crackle = rng.standard_normal(y.size) * 0.012
    # Occasional tiny static pops
    pop_mask = rng.random(y.size) < (14.0 / SR)
    crackle += pop_mask * rng.uniform(-0.10, 0.10, size=y.size)
    crackle = signal.sosfilt(sos_bp, crackle)
    y = y + crackle

    # 5. Assemble click-in + processed voice + click-out
    intro = synth_relay_intro(is_reckoner, rng)
    outro = synth_relay_outro(rng)
    full = np.concatenate([intro, y, outro])

    # Normalize cleanly to -1.2 dBFS (0.87)
    mx = np.max(np.abs(full))
    if mx > 1e-6:
        full = full * (0.87 / mx)
    return np.clip(full, -1.0, 1.0)


def write_wav_16bit(path: str, samples: np.ndarray):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def mp3_to_float_array(mp3_path: str) -> np.ndarray:
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", mp3_path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32)


async def render_one(sem: asyncio.Semaphore, tmpdir: str, idx: int, name: str, raw_line: str):
    who, spoken = split_speaker(raw_line)
    voice, rate, pitch = CAST[who]
    text = clean_for_speech(spoken)
    mp3_path = os.path.join(tmpdir, f"{name}.mp3")
    wav_path = os.path.join(OUT_DIR, f"{name}.wav")

    async with sem:
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
                await comm.save(mp3_path)
                break
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError(f"Failed TTS for {name} ({who}): {exc}") from exc
                await asyncio.sleep(1.0 * (attempt + 1))

    raw = mp3_to_float_array(mp3_path)
    processed = apply_1889_radio_dsp(raw, is_reckoner=(who == "RECKONER"), seed=1889 + idx)
    write_wav_16bit(wav_path, processed)
    dur = processed.size / SR
    return {"name": name, "speaker": who, "voice": voice, "duration_sec": round(dur, 2), "line": raw_line}


async def main_async():
    cues = parse_contracts(CONTRACT_CPP)
    if not cues:
        raise RuntimeError("No contract cues parsed from FBContract.cpp")
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest_path = os.path.join(OUT_DIR, "_manifest.json")
    prev = {}
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as mf:
                for row in json.load(mf):
                    prev[row["name"]] = row
        except Exception:
            prev = {}

    to_render = []
    cached = {}
    for i, (name, line) in enumerate(cues):
        wav_path = os.path.join(OUT_DIR, f"{name}.wav")
        if name in prev and prev[name].get("line") == line and os.path.isfile(wav_path):
            cached[name] = prev[name]
        else:
            to_render.append((i, name, line))

    print(f"Parsed {len(cues)} radio cues ({len(cached)} cached, {len(to_render)} to generate)...")
    sem = asyncio.Semaphore(6)
    fresh = {}
    if to_render:
        with tempfile.TemporaryDirectory() as tmpdir:
            tasks = [render_one(sem, tmpdir, i, name, line) for i, name, line in to_render]
            for row in await asyncio.gather(*tasks):
                fresh[row["name"]] = row

    results = [fresh.get(name) or cached[name] for name, _ in cues]
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(results, mf, indent=2)

    # Build audition reel containing 1 signature clip per speaker (8 speakers)
    seen = set()
    reel_chunks = []
    gap = np.zeros(int(SR * 0.45), dtype=np.float64)
    # Prefer dramatic / boss / Reckoner clips for the audition reel
    ordered = sorted(results, key=lambda r: (0 if ("reckoner" in r["name"] or "boss" in r["name"]) else 1, r["name"]))
    for item in ordered:
        spk = item["speaker"]
        if spk in seen:
            continue
        seen.add(spk)
        wav_path = os.path.join(OUT_DIR, f"{item['name']}.wav")
        with wave.open(wav_path, "rb") as wf:
            arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32767.0
        reel_chunks.append(arr)
        reel_chunks.append(gap)
    if reel_chunks:
        write_wav_16bit(REEL_PATH, np.concatenate(reel_chunks))

    total_sec = sum(r["duration_sec"] for r in results)
    print(f"FB_RADIO_VOICES ok: {len(results)} WAVs ({total_sec:.1f}s total) -> {OUT_DIR}")
    print(f"Audition reel ({len(seen)} actors) -> {REEL_PATH}")


if __name__ == "__main__":
    asyncio.run(main_async())
