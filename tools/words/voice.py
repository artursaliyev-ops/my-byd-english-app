"""Recordings of lines: Kokoro for English, Piper for the Uzbek Narrator. Each is made once and kept."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

from .script import RATE, Line

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "tools" / "out" / "words" / "voice"
KOKORO_PY = ROOT / "tools" / "out" / "kokoro_venv" / "bin" / "python"
PIPER_PY = ROOT / "tools" / "out" / "piper_venv" / "bin" / "python"
PIPER_VOICES = ROOT / "tools" / "out" / "piper_voices"

EN = "kokoro:am_michael"
UZ = "piper:uz_UZ-cv30fd02-medium"
SLOW_SPEED = 0.75      # Kokoro speed for the slow word
TARGET_RMS = 0.07


def read(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(a: np.ndarray) -> np.ndarray:
    """Cut leading and trailing near-silence, keep 30 ms."""
    loud = np.flatnonzero(np.abs(a) > 0.01)
    if not len(loud):
        return a
    pad = int(0.03 * RATE)
    return a[max(0, loud[0] - pad): loud[-1] + pad]


def level(a: np.ndarray) -> np.ndarray:
    r = float(np.sqrt(np.mean(a ** 2))) if len(a) else 0
    return a * (TARGET_RMS / r) if r > 1e-5 else a


def said(line: Line) -> str:
    """What is sent to the voice: the Uzbek apostrophe letters become ' for Piper."""
    if line.lang == "uz":
        return line.text.replace("ʻ", "'").replace("ʼ", "'").replace("«", "").replace("»", "")
    return line.text


def path(line: Line) -> Path:
    voice = EN if line.lang == "en" else UZ
    return CACHE / f"{hashlib.sha1(f'{voice}|{line.slow}|{said(line)}'.encode()).hexdigest()[:16]}.wav"


def record(lines: list[Line]) -> int:
    """Makes the recordings not made yet, all in one run per voice. Returns how many were made."""
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = {"kokoro": {}, "piper": {}}
    for l in lines:
        p = path(l)
        if p.exists():
            continue
        if l.lang == "en":
            jobs["kokoro"][str(p)] = dict(text=said(l), path=str(p), voice=EN.split(":")[1], speed=SLOW_SPEED if l.slow else 1.0)
        else:
            jobs["piper"][str(p)] = dict(text=said(l), path=str(p), model=str(PIPER_VOICES / f"{UZ.split(':')[1]}.onnx"),
                                         length_scale=1.0)
    for engine, py in (("kokoro", KOKORO_PY), ("piper", PIPER_PY)):
        if jobs[engine]:
            subprocess.run([str(py), str(Path(__file__).with_name(f"{engine}_say.py"))],
                           input=json.dumps(list(jobs[engine].values())).encode(), check=True)
    return len(jobs["kokoro"]) + len(jobs["piper"])


def clip(line: Line) -> np.ndarray:
    return level(trim(read(path(line))))


def mp3(audio: np.ndarray, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(tmp)],
                   input=np.clip(audio, -1, 1).astype("float32").tobytes(), check=True)
    tmp.replace(out)
