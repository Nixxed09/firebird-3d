"""Measured two-voice desk, original beat and event sound. Render offline at 24 kHz."""
from functools import lru_cache
from pathlib import Path
import hashlib
import importlib.util
import os
import numpy as np
from scipy import signal
import soundfile as sf

from rivet import OUT

SR = 24000
CODE = Path(os.environ.get("TE_CODE_ROOT", "D:/TE-Code"))
SAMPLES = CODE / "video-engine/src/engines/html-motion/vendor/samples"
VOICES = {"Miles": ("bm_george", 1.12, "en-gb"), "Kit": ("af_heart", 1.10, "en-us")}


@lru_cache
def synth():
    spec = importlib.util.spec_from_file_location("local_speech", CODE / "audio-engine/src/ai/providers/kokoro.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.KokoroProvider(OUT / "models/kokoro-v1.0.onnx")


def speak(line, role):
    settings = VOICES[role]
    token = hashlib.sha256(repr((line, settings)).encode()).hexdigest()[:18]
    path = OUT / "booth" / (token + ".wav")
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        wav, sr = synth().synthesize_sync(line, *settings)
        assert sr == SR
        active = np.flatnonzero(abs(wav) > .007)
        wav = wav[max(0, active[0]-1300):active[-1]+3100]
        wav = signal.sosfilt(signal.butter(2, 80, fs=sr, btype="high", output="sos"), wav)
        wav = np.tanh(wav * .19 / max(.001, np.std(wav)))
        sf.write(path, wav * .83, SR)
    return path


@lru_cache
def sample(prefix):
    data, rate = sf.read(next(SAMPLES.glob(prefix + "*.wav")))
    if data.ndim > 1:
        data = data.mean(axis=1)
    data = signal.resample_poly(data, SR, rate)
    return data / max(.001, abs(data).max())


def tone(f, duration, decay, end=None, brass=False):
    t = np.arange(int(SR*duration))/SR
    a = 2*np.pi*(f*t + ((end or f)-f)*t*t/(2*duration))
    wave = np.sin(a)
    if brass:
        wave += .55*np.sin(2*a) + .32*np.sin(3*a) + .17*np.sin(4*a)
    return wave*np.exp(-decay*t)*np.minimum(1, t*110)*np.minimum(1, (duration-t)*200)


def mix(scenes, path):
    size = sum(s["length"] for s in scenes)*800
    bed = np.zeros(size)
    speech = np.zeros(size)
    fx = np.zeros(size)
    duck = np.ones(size)
    rng = np.random.default_rng(52)
    def add(track, sec, audio, level):
        at = max(0, int(sec*SR))
        if at < size:
            track[at:at+len(audio)] += audio[:size-at]*level
    def noise(length, lo, hi):
        raw = rng.normal(size=int(SR*length))
        return signal.sosfilt(signal.butter(3, [lo, hi], btype="bandpass", fs=SR, output="sos"), raw)

    # 120 BPM. Sparse syncopated minor bass and a three-note cup fanfare.
    for beat in range(int(size/SR*2)+1):
        sec = beat/2
        root = [55, 55, 65.41, 49][beat//4 % 4]
        add(bed, sec, tone(108,.17,21,32), .30 if beat%2==0 else .13)
        add(bed, sec+.25, sample("cabasa"), .055)
        if beat%2:
            add(bed, sec, sample("slapstick-slapstick-rr1"), .13)
            add(bed, sec, noise(.18,450,6200)*np.exp(-np.arange(4320)/900), .095)
        else:
            for delay, ratio in [(0,1),(.375,1.5),(.75,2)]:
                add(bed, sec+delay, tone(root*ratio,.32,8,brass=True), .10)
        if beat % 8 in (0,3,6):
            add(bed, sec, sample("marimba-marimba-hit-outrigger-g4"), .085)
    for s in scenes:
        t = s["start"]/30
        voice, rate = sf.read(s["wav"])
        assert rate == SR
        v = t+s["offset"]/30
        add(speech, v, voice, .97)
        duck[int(v*SR):int(v*SR)+len(voice)] = .37
        if s["kind"] in ("ident", "spot", "outro"):
            add(fx, t, sample("crash-cymbal"), .17)
            for dt, f in [(0,220),(.25,329.63),(.5,440),(1,392)]:
                add(fx, t+dt, tone(f,.56,5,brass=True), .083)
        if s["kind"] in ("ident", "replay", "card", "desk", "spot"):
            add(fx, max(0,t-.16), noise(.32,300,3600)*np.hanning(7680), .11)
        for frame in s.get("hits", []):
            at = t+frame/30
            add(fx, at, sample("slapstick-slapstick-rr2"), .21)
            add(fx, at, tone(127,.17,23,48), .20)
        if "goal" in s:
            at = t+s["goal"]/30
            add(fx, at, sample("glock-glock-medium-g5"), .16)
            add(fx, at, tone(440,.25,9,brass=True), .06)
        if s["kind"] == "outro":
            for dt in (0, .19):
                add(fx, t+dt, tone(1680,.14,5,1860), .044)
    from scipy.ndimage import uniform_filter1d
    music = bed * uniform_filter1d(duck, 5000)
    audio = np.tanh(speech + music + fx)
    audio[-9600:] *= np.linspace(1, 0, 9600)
    sf.write(path, audio, SR)
