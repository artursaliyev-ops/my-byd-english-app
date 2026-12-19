"""What a Word lesson says, in order, and how it is laid out in time (spec, section 5). No sound here."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

RATE = 24000
LEAD = 0.5         # silence at the start
GAP = 0.6          # between lines; must stay under the app's 1 s Speaking pause threshold
TIGHT = 0.25       # between the Uzbek and English parts of one sentence
PAUSE_MIN = 3.5    # Speaking pause: 1.5 x the English to repeat + PAUSE_EXTRA, at least this
PAUSE_EXTRA = 2.0
BREAK = 1.5        # a breath before each example and each review question
WORD_BREAK = 2.5   # a longer one before a new word and before the review

ENGLISH = re.compile(r"\[\[(.+?)\]\]")
PUNCTUATION_ONLY = re.compile(r"^[\s.,:;!?…—–\-\"«»()]*$")


@dataclass(frozen=True)
class Line:
    lang: str          # "en" or "uz"
    text: str
    slow: bool = False
    gap: float = GAP   # silence after it
    rest: float = 0.0  # a breath before it: the whole silence since the line above (Narrator lines only)


@dataclass(frozen=True)
class Pause:
    repeat: str        # the English the learner repeats; it follows the pause


def spoken(word: dict) -> str:
    """The English of a word as it is said and shown: "say" if given, else "en" with sth/sb written out."""
    if word.get("say"):
        return word["say"]
    return re.sub(r"\bsb\b", "somebody", re.sub(r"\bsth\b", "something", word["en"]))


def uzbek(text: str, gap: float = GAP, rest: float = 0.0) -> list[Line]:
    """Uzbek text with [[English]] parts: one line per part. Punctuation left alone between parts is dropped."""
    parts = ENGLISH.split(text)
    kept = [(k, p.strip(" ,")) for k, p in enumerate(parts) if not PUNCTUATION_ONLY.match(p)]
    return [Line("en" if k % 2 else "uz", p, gap=gap if n == len(kept) - 1 else TIGHT,
                 rest=0.0 if n else rest) for n, (k, p) in enumerate(kept)]


def plan(lesson: dict) -> list[Line | Pause]:
    W = lesson["words"]
    out: list[Line | Pause] = []
    out += uzbek(f"Bu darsda {len(W)} ta yangi soʻz oʻrganamiz.")
    for w in W:
        en = spoken(w)
        out += uzbek("Yangi soʻz.", rest=WORD_BREAK)
        out.append(Line("en", en))
        out += uzbek("Tinglang va takrorlang.")
        out += [Line("en", en, slow=True, gap=0), Pause(en), Line("en", en)]
        out += uzbek(w["explain"])
        for f in w["forms"]:
            out += uzbek(f"{f['label']}:", gap=TIGHT)
            out.append(Line("en", f["en"]))
        for ex in w["examples"]:
            out += uzbek("Misol.", rest=BREAK)
            out.append(Line("en", ex["en"]))
            out += uzbek(ex["uz"], gap=0)
            out += [Pause(ex["en"]), Line("en", ex["en"])]
    out += uzbek("Endi takrorlaymiz.", rest=WORD_BREAK)
    for w in W:
        en = spoken(w)
        out += uzbek(f"{w['uz']}ni inglizcha qanday aytasiz?", gap=0, rest=BREAK)
        out += [Pause(en), Line("en", en)]
    out += uzbek("Dars tugadi. Barakalla!", rest=BREAK)
    return out


def pause_seconds(english_seconds: float) -> float:
    return max(PAUSE_MIN, 1.5 * english_seconds + PAUSE_EXTRA)


def assemble(steps: list[Line | Pause], clips: dict[Line, np.ndarray]) -> tuple[np.ndarray, list[dict]]:
    """The lesson's audio and its transcript segments (seconds). [clips]: the recording of every Line.

    A breath (Line.rest) belongs to the Narrator's line after it: the line starts in the transcript
    while it is still silent. Left as a gap of 1 s or more, the app would take it for a Speaking pause.
    """
    normal = {l.text: len(c) / RATE for l, c in clips.items() if l.lang == "en" and not l.slow}
    sil = lambda s: np.zeros(int(round(s * RATE)), np.float32)
    audio, segments, pos, before = [sil(LEAD)], [], LEAD, LEAD
    for s in steps:
        if isinstance(s, Pause):
            p = pause_seconds(normal[s.repeat])
            audio.append(sil(p))
            pos += p
            continue
        c = clips[s]
        start = pos
        if s.rest > before:
            audio.append(sil(s.rest - before))
            pos += s.rest - before
        segments.append(dict(start=round(start, 2), end=round(pos + len(c) / RATE, 2), text=s.text, lang=s.lang))
        audio += [c, sil(s.gap)]
        pos += len(c) / RATE + s.gap
        before = s.gap
    return np.concatenate(audio), segments
