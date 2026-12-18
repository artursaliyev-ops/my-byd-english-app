"""Automatic checks of Word lists and built Word lessons (spec, section 7). A Word lesson with a failure is not finished."""
from __future__ import annotations

import re

from .script import ENGLISH, PUNCTUATION_ONLY, Line, Pause

MAX_WORDS = 15
MIN_PAUSE_MS = 1000      # SpeakingPauses.kt
KEEP_FROM_MS, KEEP_UNTIL_MS, MIN_KEPT_MS = 200, 100, 500
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
WRONG_APOSTROPHE = re.compile(r"['‘’`]")


def list_failures(d: dict, number: int) -> list[str]:
    """Every field of a Word list file filled, at most 15 words, Uzbek in Latin with ʻ and ʼ."""
    out = []
    if d.get("number") != number:
        out.append(f"number {d.get('number')} does not match the file name ({number})")
    for key in ("title", "source"):
        if not str(d.get(key, "")).strip():
            out.append(f"no {key}")
    W = d.get("words") or []
    if not 1 <= len(W) <= MAX_WORDS:
        out.append(f"{len(W)} words, must be 1 to {MAX_WORDS}")
    seen = set()
    for i, w in enumerate(W):
        at = f"word {i + 1} ({w.get('en', '?')})"
        for key in ("en", "uz", "explain"):
            if not str(w.get(key, "")).strip():
                out.append(f"{at}: no {key}")
        if "note" not in w:
            out.append(f"{at}: no note field (empty is fine)")
        if w.get("en") in seen:
            out.append(f"{at}: taught twice in this lesson")
        seen.add(w.get("en"))
        forms, examples = w.get("forms"), w.get("examples")
        if not isinstance(forms, list) or len(forms) > 2 or any(not f.get("label") or not f.get("en") for f in forms):
            out.append(f"{at}: forms must be up to two, each with a label and en")
        if not isinstance(examples, list) or len(examples) != 3 or any(not e.get("en") or not e.get("uz") for e in examples):
            out.append(f"{at}: needs three examples, each with en and uz")
            examples = []
        uz = [w.get("uz", ""), w.get("explain", "")] + [f.get("label", "") for f in forms or []] + [e["uz"] for e in examples]
        for t in uz:
            if t.count("[[") != t.count("]]"):
                out.append(f"{at}: unbalanced [[ ]] in “{t}”")
            bare = ENGLISH.sub("", t)
            if CYRILLIC.search(bare):
                out.append(f"{at}: Cyrillic in “{t}”")
            if WRONG_APOSTROPHE.search(bare):
                out.append(f"{at}: write oʻ, gʻ with ʻ and the separator with ʼ, not ' in “{t}”")
    return out


def app_pauses(segments: list[dict]) -> list[int]:
    """Indexes of the lines the app compares an Attempt with, by its own rule (speakingPauses in SpeakingPauses.kt)."""
    ms = [(int(s["start"] * 1000), int(s["end"] * 1000), s["lang"] == "uz") for s in segments]
    out = []
    for i, ((_, end, before_uz), (start, _, after_uz)) in enumerate(zip(ms, ms[1:])):
        if start - end < MIN_PAUSE_MS or (before_uz and after_uz):
            continue
        if (start - KEEP_UNTIL_MS) - (end + KEEP_FROM_MS) < MIN_KEPT_MS:
            continue
        out.append(i if not before_uz and after_uz else i + 1)
    return out


def lesson_failures(steps: list[Line | Pause], transcript: dict, mp3_seconds: float) -> list[str]:
    """A built Word lesson against the plan made from its Word list now."""
    out = []
    S = transcript["segments"]
    lines = [s for s in steps if isinstance(s, Line)]
    if [(l.lang, l.text) for l in lines] != [(s["lang"], s["text"]) for s in S]:
        out.append("the Word list changed after the build: run build again")
    for s in S:
        if PUNCTUATION_ONLY.match(s["text"]):
            out.append(f"{s['start']}: empty or punctuation-only line “{s['text']}”")
        if s["end"] <= s["start"]:
            out.append(f"{s['start']}: line has no length")
    for a, b in zip(S, S[1:]):
        if b["start"] < a["end"] - 0.005:
            out.append(f"{b['start']}: line starts before the one above it ends")
    planned = sum(isinstance(s, Pause) for s in steps)
    found = app_pauses(S)
    if len(found) != planned:
        out.append(f"the app finds {len(found)} Speaking pauses, {planned} are planned")
    out += [f"{S[i]['start']}: a Speaking pause is compared with a line that is not English" for i in found if S[i]["lang"] != "en"]
    long_gaps = [a["end"] for a, b in zip(S, S[1:]) if b["start"] - a["end"] >= MIN_PAUSE_MS / 1000]
    if len(long_gaps) != len(found):
        out.append(f"{len(long_gaps) - len(found)} gaps of 1 s or more that are not Speaking pauses")
    if abs(mp3_seconds - transcript["duration"]) > 0.2:
        out.append(f"the mp3 is {mp3_seconds:.1f} s, the transcript says {transcript['duration']:.1f} s")
    if S and S[-1]["end"] > transcript["duration"] + 0.05:
        out.append("the transcript is longer than the audio")
    return out
