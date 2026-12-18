"""Turn Word lists into Word lessons. Spec: .scratch/word-lessons/spec.md

Usage (from the repo root):  tools/.venv/bin/python -m tools.words COMMAND [LESSON...]
  LESSON is a Word lesson number (12) or "all".

  build NN|all  voice and assemble words/NN-*.json into tools/out/words/Words_NN.mp3 + Words_NN.json
  check         check every Word list and every built Word lesson; exits 1 if any fails
  car           check, then copy every built Word lesson into tools/out/car/Words/

Recordings are kept in tools/out/words/voice/, so a rebuild only voices what changed.

Setup, once:
  English: python3.12 -m venv tools/out/kokoro_venv && tools/out/kokoro_venv/bin/pip install kokoro soundfile "torch==2.8.*"
           and espeak-ng from Homebrew.
  Uzbek:   python3 -m venv tools/out/piper_venv && tools/out/piper_venv/bin/pip install piper-tts==1.9.1
           and uz_UZ-cv30fd02-medium.onnx with its .onnx.json from huggingface.co/rhasspy/piper-voices in tools/out/piper_voices/.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import check, script, voice
from .script import Line

ROOT = Path(__file__).resolve().parents[2]
LISTS = ROOT / "words"
OUT = ROOT / "tools" / "out" / "words"
CAR = ROOT / "tools" / "out" / "car" / "Words"


def word_lists() -> dict[int, Path]:
    out = {}
    for p in sorted(LISTS.glob("*.json")):
        m = re.match(r"(\d+)-", p.name)
        if not m:
            raise SystemExit(f"{p.name}: a Word list file name starts with its number, like 12-1-5-grammar-1.json")
        if int(m[1]) in out:
            raise SystemExit(f"two Word lists numbered {int(m[1])}: {out[int(m[1])].name}, {p.name}")
        out[int(m[1])] = p
    return out


def name(n: int) -> str:
    return f"Words_{n:02d}"


def load(path: Path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    os.replace(tmp, path)


def build(numbers: list[int]):
    lists = word_lists()
    t0 = time.time()
    plans = {}
    for n in numbers:
        d = load(lists[n])
        bad = check.list_failures(d, n)
        if bad:
            print(f"{name(n)}: not built, {len(bad)} problems in {lists[n].name}, first: {bad[0]}")
            continue
        plans[n] = (d, script.plan(d))
    every = list({s: None for _, steps in plans.values() for s in steps if isinstance(s, Line)})
    made = voice.record(every)
    if made:
        print(f"{made} new recordings, {time.time() - t0:.0f} s")
    for n, (d, steps) in plans.items():
        clips = {l: voice.clip(l) for l in {s for s in steps if isinstance(s, Line)}}
        audio, segments = script.assemble(steps, clips)
        old = load(OUT / f"{name(n)}.json")
        transcript = dict(id=name(n), title=f"{n:02d} · {d['title']}", words=len(d["words"]), source=f"{name(n)}.mp3",
                          duration=round(len(audio) / script.RATE, 2), voice=dict(en=voice.EN, uz=voice.UZ),
                          segments=segments)
        state = "new" if not old else "unchanged" if old == transcript and (OUT / f"{name(n)}.mp3").exists() else "changed"
        if state != "unchanged":
            voice.mp3(audio, OUT / f"{name(n)}.mp3")
            save(OUT / f"{name(n)}.json", transcript)
        print(f"{transcript['title']}: {state}, {len(d['words'])} words, {len(audio) / script.RATE / 60:.1f} min, "
              f"{sum(isinstance(s, script.Pause) for s in steps)} Speaking pauses")


def mp3_seconds(path: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def check_all() -> bool:
    lists, ok = word_lists(), True
    for p in sorted(OUT.glob("Words_*.json")):
        if int(p.stem.split("_")[1]) not in lists:
            print(f"{p.stem}: FAILED\n    built, but its Word list is gone from words/")
            ok = False
    taught: dict[str, int] = {}
    for n, path in lists.items():
        d = load(path)
        bad = check.list_failures(d, n)
        for w in d.get("words", []):
            first = taught.setdefault(w.get("en", "").lower(), n)
            if first != n:
                bad.append(f"{w['en']}: already taught in Word lesson {first:02d}")
        transcript, audio = load(OUT / f"{name(n)}.json"), OUT / f"{name(n)}.mp3"
        if not (transcript and audio.exists()):
            bad.append("not built")
        elif not bad:
            bad += check.lesson_failures(script.plan(d), transcript, mp3_seconds(audio))
        summary = f", {transcript['duration'] / 60:.1f} min" if transcript else ""
        print(f"{name(n)}: {'FAILED' if bad else 'ok'}, {len(d.get('words', []))} words{summary}")
        for b in bad:
            print("   ", b)
        ok &= not bad
    return ok


def car() -> bool:
    if not check_all():
        print("Nothing copied: fix the failures first.")
        return False
    CAR.mkdir(parents=True, exist_ok=True)
    built = {p.name for p in OUT.glob("Words_*.mp3")} | {p.name for p in OUT.glob("Words_*.json")}
    for p in CAR.glob("Words_*"):
        if p.name not in built:
            p.unlink()
            print(f"removed {p.name}")
    copied = 0
    for f in sorted(built):
        src, dst = OUT / f, CAR / f
        if not dst.exists() or dst.stat().st_size != src.stat().st_size or src.read_bytes() != dst.read_bytes():
            shutil.copy2(src, dst)
            copied += 1
    print(f"{CAR}: {len(built) // 2} Word lessons, {copied} files copied")
    return True


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("build", "check", "car") or (argv[0] == "build" and len(argv) < 2):
        print(__doc__)
        return 2
    if argv[0] == "check":
        return 0 if check_all() else 1
    if argv[0] == "car":
        return 0 if car() else 1
    lists = word_lists()
    numbers = []
    for a in argv[1:]:
        if a == "all":
            numbers += list(lists)
        elif a.isdigit() and int(a) in lists:
            numbers.append(int(a))
        else:
            raise SystemExit(f"no Word list numbered “{a}” in words/")
    build(list(dict.fromkeys(numbers)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
