"""Turn Pimsleur lessons into Uzbek lessons. Spec: .scratch/uzbek-lessons/spec.md

Usage (from the repo root):  tools/.venv/bin/python tools/uzbek COMMAND LESSON...
  LESSON is an id (I_01), a part (I, II, III) or "all".

  repair  rebuild transcripts/<id>.json from the sound and prepare translations/uz/<id>.json
  lines   show the Russian lines that still need Uzbek, with the English around them
  fill    take translations from standard input, one "NUMBER|uzbek text" a line (one lesson)
  build   voice and assemble: tools/out/uzbek/Pimsleur_<id>.uz.mp3 and transcripts/<id>.uz.json
  check   run the automatic checks; exits 1 if any lesson fails
  status  one line per lesson

Every step can be repeated. repair skips lessons already repaired (--again redoes them).
A person's corrections go into tools/uzbek/fixes.json, then "repair --again".

Setup, once: python3 -m venv tools/out/piper_venv && tools/out/piper_venv/bin/pip install piper-tts==1.9.1
and uz_UZ-cv30fd02-medium.onnx with its .onnx.json from huggingface.co/rhasspy/piper-voices in tools/out/piper_voices/.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import check
import lesson
import repair
import sound

ROOT = Path(__file__).resolve().parents[2]
TRANSCRIPTS, TRANSLATIONS = ROOT / "transcripts", ROOT / "translations" / "uz"
WORK = ROOT / "tools" / "out" / "uzbek"
VOICE = "uz_UZ-cv30fd02-medium"
PIPER = ROOT / "tools" / "out" / "piper_venv" / "bin" / "python"
PIPER_MODEL = ROOT / "tools" / "out" / "piper_voices" / f"{VOICE}.onnx"


def load(path: Path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    os.replace(tmp, path)


def source(lid: str) -> Path:
    found = sorted((ROOT / "sources").glob(f"*/*/Pimsleur_{lid}.mp3"))
    if not found:
        raise SystemExit(f"{lid}: no mp3 under sources/")
    return found[0]


def fixes(lid: str) -> list:
    return load(Path(__file__).with_name("fixes.json"), {}).get(lid, [])


def mp3(lid: str) -> Path:
    return WORK / f"Pimsleur_{lid}.uz.mp3"


def do_repair(lid: str, again: bool):
    """The Whisper transcript is kept in WORK/original, so a repair never works on its own result."""
    path, original = TRANSCRIPTS / f"{lid}.json", WORK / "original" / f"{lid}.json"
    d = load(path)
    if d.get("repaired") and not again:
        print(f"{lid}: already repaired"); return
    if d.get("repaired") and not original.exists():
        raise SystemExit(f"{lid}: the original transcript is gone from {original}; restore it from git history first")
    if not d.get("repaired"):
        save(original, d)
    whisper = load(original)
    t0 = time.time()
    audio = sound.read(source(lid), sound.Ear.RATE)
    ear = sound.Ear(audio)
    cut = repair.jingle_end(whisper["segments"])
    P = [p for p in sound.phrases(sound.quiet_frames(audio, ear.RATE)) if p[0] >= cut - 0.2]
    cache = WORK / "heard" / f"{lid}.json"          # the slow part: two minutes a lesson
    known = load(cache, {})
    if set(known) != {f"{a:.2f}" for a, _ in P}:
        known = {f"{a:.2f}": x for (a, _), x in zip(P, ear.hear(P))}
        save(cache, known)
    segments, heard, log = repair.repair(whisper["segments"], P, ear, [known[f"{a:.2f}"] for a, _ in P])
    unsure = repair.apply_fixes(segments, heard, log, fixes(lid))
    save(WORK / "repair" / f"{lid}.json", dict(heard=heard, log=log))

    old = load(TRANSLATIONS / f"{lid}.json", dict(lines=[]))["lines"]
    uz = collections.defaultdict(list)              # a line keeps its translation while its Russian text stands
    for l in old:
        uz[l["ru"]].append(l)
    lines = []
    for s in segments:
        if s["lang"] == "ru":
            same = min(uz[s["text"]], key=lambda l: abs(l["start"] - s["start"]), default=None)
            lines.append(dict(start=s["start"], end=s["end"], ru=s["text"],
                              uz=same["uz"] if same and abs(same["start"] - s["start"]) < 3 else None))
    save(TRANSLATIONS / f"{lid}.json", dict(id=lid, cut_start=round(cut, 2), unsure=unsure, lines=lines))
    save(path, {**{k: v for k, v in whisper.items() if k != "segments"}, "repaired": True, "segments": segments})
    print(f"{lid}: {len(segments)} lines, {len(lines)} Russian, {sum(not l['uz'] for l in lines)} to translate, "
          f"{len(unsure)} unsure, {time.time() - t0:.0f} s", flush=True)


def do_lines(lid: str):
    S = load(TRANSCRIPTS / f"{lid}.json")["segments"]
    lines = load(TRANSLATIONS / f"{lid}.json")["lines"]
    print(f"== {lid}")
    n = -1
    for i, s in enumerate(S):
        if s["lang"] != "ru":
            continue
        n += 1
        if lines[n]["uz"]:
            continue
        before = S[i - 1]["text"][-45:] if i and S[i - 1]["lang"] == "en" else ""
        after = next((x["text"] for x in S[i + 1:i + 3] if x["lang"] == "en"), "")
        print(f"{n}|{before} >> {s['text']} >> {after[:60]}")


def do_fill(lid: str):
    path = TRANSLATIONS / f"{lid}.json"
    d, filled = load(path), 0
    for row in sys.stdin.read().splitlines():
        if not row.strip():
            continue
        m = re.fullmatch(r"(\d+)\|(.+)", row.strip())
        if not m or int(m[1]) >= len(d["lines"]):
            raise SystemExit(f"{lid}: can't read “{row}”; nothing was saved")
        d["lines"][int(m[1])]["uz"] = m[2].strip()
        filled += 1
    save(path, d)
    print(f"{lid}: {filled} filled, {sum(not l['uz'] for l in d['lines'])} still to translate")


def spoken(texts: list[str]) -> list[Path]:
    """Recordings of the texts, made once and kept."""
    paths, jobs = [], {}
    for t in texts:
        say = t.replace("ʻ", "'").replace("ʼ", "'").replace("«", "").replace("»", "")
        p = WORK / "voice" / f"{hashlib.sha1(f'{VOICE}|{say}'.encode()).hexdigest()[:16]}.wav"
        paths.append(p)
        if not p.exists():
            jobs[str(p)] = dict(text=say, path=str(p))
    if jobs:
        (WORK / "voice").mkdir(parents=True, exist_ok=True)
        subprocess.run([str(PIPER), str(Path(__file__).with_name("voice.py")), str(PIPER_MODEL)],
                       input=json.dumps(list(jobs.values())).encode(), check=True)
    return paths


def do_build(lid: str):
    t0 = time.time()
    d, tr = load(TRANSCRIPTS / f"{lid}.json"), load(TRANSLATIONS / f"{lid}.json")
    if not tr or not d.get("repaired"):
        print(f"{lid}: not repaired yet, skipped"); return
    failures = check.text_failures(tr["lines"], d["segments"])
    if failures:
        print(f"{lid}: not built, {len(failures)} lines not ready, first: {failures[0]}"); return
    S = d["segments"]
    uzbek = dict(zip([i for i, s in enumerate(S) if s["lang"] == "ru"], [l["uz"] for l in tr["lines"]]))
    clips = {i: sound.read(p, lesson.RATE) for i, p in zip(uzbek, spoken(list(uzbek.values())))}
    audio = sound.read(source(lid), lesson.RATE)
    full, segments, taken, long_lines = lesson.assemble(audio, S, uzbek, clips, sound.quiet_frames(audio, lesson.RATE),
                                                        tr["cut_start"])
    mp3(lid).parent.mkdir(parents=True, exist_ok=True)
    tmp = mp3(lid).with_suffix(".tmp.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(lesson.RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "64k", str(tmp)], input=full.astype("float32").tobytes(), check=True)
    os.replace(tmp, mp3(lid))
    save(TRANSCRIPTS / f"{lid}.uz.json", dict(id=lid, source=mp3(lid).name, duration=round(len(full) / lesson.RATE, 2),
                                              voice=VOICE, segments=segments))
    save(WORK / "build" / f"{lid}.json", dict(cuts=taken, long_lines=long_lines, original=round(len(audio) / lesson.RATE, 2)))
    print(f"{lid}: {len(audio) / lesson.RATE:.0f} s -> {len(full) / lesson.RATE:.0f} s, {time.time() - t0:.0f} s", flush=True)


def do_check(lid: str) -> bool:
    d, tr = load(TRANSCRIPTS / f"{lid}.json"), load(TRANSLATIONS / f"{lid}.json")
    uz, built = load(TRANSCRIPTS / f"{lid}.uz.json"), load(WORK / "build" / f"{lid}.json")
    if not (tr and uz and built and mp3(lid).exists()):
        print(f"{lid}: FAILED\n    not built"); return False
    S, rep = d["segments"], load(WORK / "repair" / f"{lid}.json")
    taken = {int(k): v for k, v in built["cuts"].items()}
    bad = check.text_failures(tr["lines"], S)
    if [l["uz"] for l in tr["lines"]] != [s["text"] for s in uz["segments"] if s["lang"] == "uz"]:
        bad.append("the translation changed after the build: run build again")
    length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3(lid))],
                                  capture_output=True, text=True, check=True).stdout)
    if abs(length - uz["duration"]) > 0.2:
        bad.append(f"the mp3 is {length:.1f} s, the transcript says {uz['duration']:.1f} s")
    bad += check.repeated_lines(S)
    bad += check.order_failures(uz["segments"], uz["duration"])
    quiet = sound.quiet_frames(sound.read(source(lid), lesson.RATE), lesson.RATE)
    bad += check.cut_failures(taken, quiet, [x["at"] for x in rep["log"] if x["action"] == "two languages"])
    bad += check.russian_left(rep["heard"], fixes(lid))
    loose = check.uncovered(sound.phrases(quiet), taken, S, tr["cut_start"])
    if loose:
        ear = sound.Ear(sound.read(source(lid), sound.Ear.RATE))
        bad += [f"{a}: speech under no line sounds Russian" for (a, _), x in zip(loose, ear.hear(loose)) if x < 0]
    print(f"{lid}: {'FAILED' if bad else 'ok'}, {uz['duration'] - built['original']:+.0f} s, "
          f"{len(tr['unsure'])} unsure, {len(built['long_lines'])} long")
    for b in bad:
        print("   ", b)
    for x in tr["unsure"]:
        print(f"    unsure {x['start']} ({x['lang']}) {x['text'][:70]}")
    for x in built["long_lines"]:
        print(f"    long {x['start']}: {x['ru_s']} s -> {x['uz_s']} s {x['uz'][:60]}")
    return not bad


def do_status(lid: str):
    d, tr = load(TRANSCRIPTS / f"{lid}.json"), load(TRANSLATIONS / f"{lid}.json")
    todo = sum(not l["uz"] for l in tr["lines"]) if tr else 0
    state = "whisper" if not tr or not d.get("repaired") else f"{todo} to translate" if todo else \
        "translated" if not mp3(lid).exists() else "built"
    print(f"{lid:7} {state}" + (f", {len(tr['unsure'])} unsure" if tr and tr["unsure"] else ""))


def lessons(args: list[str]) -> list[str]:
    everything = [f"{part}_{n:02d}" for part in ("I", "II", "III") for n in range(1, 31)]
    out = []
    for a in args:
        pick = [x for x in everything if a == "all" or x == a or x.split("_")[0] == a]
        if not pick:
            raise SystemExit(f"unknown lesson “{a}”")
        out += pick
    return out


def main(argv: list[str]) -> int:
    again = "--again" in argv
    argv = [a for a in argv if a != "--again"]
    if len(argv) < 2 or argv[0] not in ("repair", "lines", "fill", "build", "check", "status"):
        print(__doc__); return 2
    command, ids = argv[0], lessons(argv[1:])
    if command == "fill" and len(ids) != 1:
        raise SystemExit("fill takes one lesson")
    if command == "check":
        return 0 if all([do_check(i) for i in ids]) else 1
    for i in ids:
        {"repair": lambda: do_repair(i, again), "lines": lambda: do_lines(i), "fill": lambda: do_fill(i),
         "build": lambda: do_build(i), "status": lambda: do_status(i)}[command]()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
