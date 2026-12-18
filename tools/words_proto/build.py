"""PROTOTYPE (throwaway): trial Word lesson. Runs in tools/.venv.

  python build.py samples                  English voice samples -> tools/out/words_trial/samples/
  python build.py lesson VOICE [words.json] Words_09.mp3 + Words_09.json  -> tools/out/words_trial/
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools" / "out" / "words_trial"
CACHE = OUT / "voice"
RATE = 24000
PIPER_PY = ROOT / "tools/out/piper_venv/bin/python"
KOKORO_PY = ROOT / "tools/out/kokoro_venv/bin/python"
PIPER_VOICES = ROOT / "tools/out/piper_voices"
UZ = "piper:uz_UZ-cv30fd02-medium"

EN_VOICES = ["kokoro:af_heart", "kokoro:am_michael", "kokoro:bf_emma", "kokoro:bm_george",
             "piper:en_US-ryan-high", "piper:en_GB-cori-high"]
SLOW = {"kokoro": 0.75, "piper": 1.4}     # Kokoro speed / Piper length_scale for the slow word

GAP = 0.6          # between lines; must stay under the app's 1 s Speaking pause threshold
TIGHT = 0.25       # between the Uzbek and English parts of one explanation sentence
PAUSE_MIN = 2.5    # Speaking pause: 1.5 x the English to repeat + 1 s, at least this
TARGET_RMS = 0.07


# ---------------------------------------------------------------- voices

def read(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(a: np.ndarray) -> np.ndarray:
    """Cut leading/trailing near-silence, keep 30 ms."""
    loud = np.flatnonzero(np.abs(a) > 0.01)
    if not len(loud):
        return a
    pad = int(0.03 * RATE)
    return a[max(0, loud[0] - pad): loud[-1] + pad]


def level(a: np.ndarray) -> np.ndarray:
    r = float(np.sqrt(np.mean(a ** 2))) if len(a) else 0
    return a * (TARGET_RMS / r) if r > 1e-5 else a


def speak(items: list[tuple[str, str, bool]]) -> list[np.ndarray]:
    """items: (voice, text, slow) -> leveled, trimmed clips. Recordings are cached."""
    CACHE.mkdir(parents=True, exist_ok=True)
    paths, jobs = [], {"piper": {}, "kokoro": {}}
    for voice, text, slow in items:
        engine, name = voice.split(":")
        say = text.replace("ʻ", "'").replace("ʼ", "'") if voice == UZ else text
        p = CACHE / f"{hashlib.sha1(f'{voice}|{slow}|{say}'.encode()).hexdigest()[:16]}.wav"
        paths.append(p)
        if p.exists():
            continue
        if engine == "piper":
            jobs["piper"][str(p)] = dict(text=say, path=str(p), model=str(PIPER_VOICES / f"{name}.onnx"),
                                         length_scale=SLOW["piper"] if slow else 1.0)
        else:
            jobs["kokoro"][str(p)] = dict(text=say, path=str(p), voice=name, speed=SLOW["kokoro"] if slow else 1.0)
    for engine, py in (("piper", PIPER_PY), ("kokoro", KOKORO_PY)):
        if jobs[engine]:
            subprocess.run([str(py), str(Path(__file__).with_name(f"{engine}_say.py"))],
                           input=json.dumps(list(jobs[engine].values())).encode(), check=True)
    return [level(trim(read(p))) for p in paths]


def mp3(audio: np.ndarray, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(tmp)],
                   input=np.clip(audio, -1, 1).astype("float32").tobytes(), check=True)
    tmp.replace(path)


# ---------------------------------------------------------------- samples

SAMPLE = [("avoid", False), ("avoid", True), ("can't stand", False), ("can't stand", True),
          ("I avoid driving in the city centre.", False), ("Have you considered changing your job?", False),
          ("Take your winter coat, it's snowing.", False), ("second-hand clothes", False)]
ORDINAL = ["Birinchi", "Ikkinchi", "Uchinchi", "Toʻrtinchi", "Beshinchi", "Oltinchi"]


def samples():
    sil = lambda s: np.zeros(int(s * RATE), np.float32)
    every = []
    labels = speak([(UZ, f"{ORDINAL[i]} ovoz.", False) for i in range(len(EN_VOICES))])
    for i, v in enumerate(EN_VOICES):
        clips = speak([(v, t, slow) for t, slow in SAMPLE])
        one = np.concatenate([np.concatenate([c, sil(0.8)]) for c in clips])
        name = f"{i + 1}-{v.replace(':', '-')}"
        mp3(one, OUT / "samples" / f"{name}.mp3")
        every += [labels[i], sil(0.6), one, sil(1.2)]
        print(name, f"{len(one) / RATE:.1f} s")
    mp3(np.concatenate(every), OUT / "samples" / "all-voices.mp3")


# ---------------------------------------------------------------- lesson

def lesson(en: str, words_json: Path):
    t0 = time.time()
    d = json.loads(words_json.read_text())
    W = d["words"]
    # A plan: lines (voice, text, slow, lang, gap_after) and pauses ("pause", seconds-of-English-to-repeat)
    plan: list[tuple] = []

    def uz(text, gap=GAP):
        """Uzbek text with [[English]] spans: split into Uzbek and English lines."""
        parts = [p for p in re.split(r"\[\[(.+?)\]\]", text)]
        for k, p in enumerate(parts):
            p = p.strip(" ,")
            if not p.strip(".:;"):
                continue
            last = k == len(parts) - 1 or all(not q.strip(" ,.") for q in parts[k + 1:])
            plan.append(((en if k % 2 else UZ), p, False, "en" if k % 2 else "uz", gap if last else TIGHT))

    def say_en(text, slow=False, gap=GAP):
        plan.append((en, text, slow, "en", gap))

    def pause(repeat_text):
        plan.append(("pause", repeat_text))

    uz(f"Bu darsda {len(W)} ta yangi soʻz oʻrganamiz.")
    for w in W:
        uz("Yangi soʻz.")
        say_en(w["en"])
        uz("Tinglang va takrorlang.")
        say_en(w["en"], slow=True, gap=0)
        pause(w["en"])
        say_en(w["en"])
        uz(w["explain"])
        for f in w["forms"]:
            uz(f"{f['label']}:", gap=TIGHT)
            say_en(f["en"])
        for ex in w["examples"]:
            uz("Misol.")
            say_en(ex["en"])
            uz(ex["uz"], gap=0)
            pause(ex["en"])
            say_en(ex["en"])
    uz("Endi takrorlaymiz.")
    for w in W:
        uz(f"{w['uz']}ni inglizcha qanday aytasiz?", gap=0)
        pause(w["en"])
        say_en(w["en"])
    uz("Dars tugadi. Barakalla!")

    lines = [p for p in plan if p[0] != "pause"]
    clips = speak([(v, t, slow) for v, t, slow, _, _ in lines])
    # English length for pause sizing: the normal-speed clip of the text
    en_len = {t: len(c) / RATE for (v, t, slow, _, _), c in zip(lines, clips) if v == en and not slow}

    audio, segments, pos, k = [], [], 0.0, 0
    sil = lambda s: np.zeros(int(round(s * RATE)), np.float32)
    audio.append(sil(0.5)); pos = 0.5
    for p in plan:
        if p[0] == "pause":
            s = max(PAUSE_MIN, 1.5 * en_len.get(p[1], 1.0) + 1.0)
            audio.append(sil(s)); pos += s
            continue
        v, t, slow, lang, gap = p
        c = clips[k]; k += 1
        segments.append(dict(start=round(pos, 2), end=round(pos + len(c) / RATE, 2), text=t, lang=lang))
        audio += [c, sil(gap)]; pos += len(c) / RATE + gap
    full = np.concatenate(audio)
    n = d["number"]
    mp3(full, OUT / f"Words_{n:02d}.mp3")
    (OUT / f"Words_{n:02d}.json").write_text(json.dumps(dict(
        id=f"Words_{n:02d}", title=f"{n:02d} · {d['title']}", words=len(W), source=f"Words_{n:02d}.mp3",
        duration=round(len(full) / RATE, 2), voice=dict(en=en, uz=UZ), segments=segments), ensure_ascii=False, indent=1))
    print(f"Words_{n:02d}: {len(full) / RATE / 60:.1f} min, {len(segments)} lines, "
          f"{sum(1 for p in plan if p[0] == 'pause')} pauses, built in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    if sys.argv[1] == "samples":
        samples()
    else:
        lesson(sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "words/12-1-5-grammar-1.json")
