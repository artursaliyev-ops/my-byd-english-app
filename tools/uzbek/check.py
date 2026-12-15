"""Automatic checks of a finished lesson (spec, section 7). A lesson with a failure is not finished."""
from __future__ import annotations

from sound import FRAME_S
from text import CYR


def text_failures(lines, segments):
    out = []
    ru = [(s["start"], s["text"]) for s in segments if s["lang"] == "ru"]
    if ru != [(l["start"], l["ru"]) for l in lines]:
        out.append("the translation file does not match the repaired transcript: run repair again")
    for l in lines:
        if not l["uz"]:
            out.append(f"{l['start']}: no translation for “{l['ru']}”")
        elif CYR.search(l["uz"]):
            out.append(f"{l['start']}: Cyrillic in “{l['uz']}”")
    return out


def repeated_lines(segments):
    """Two neighbouring Russian lines with the same text: one sentence was split and each half kept it all."""
    return [f"{b['start']}: same text as the line before, “{b['text'][:40]}”" for a, b in zip(segments, segments[1:])
            if a["lang"] == b["lang"] == "ru" and a["text"] == b["text"] and b["start"] - a["end"] < 1]


def order_failures(uz_segments, duration):
    out = [f"{b['start']}: line starts before the one above it ends" for a, b in zip(uz_segments, uz_segments[1:])
           if b["start"] < a["end"] - 0.02]
    out += [f"{s['start']}: line has no length" for s in uz_segments if s["end"] <= s["start"]]
    if uz_segments and uz_segments[-1]["end"] > duration + 0.05:
        out.append("the transcript is longer than the audio")
    return out


def cut_failures(taken, quiet, joins):
    """A cut is clean when there is a quiet frame within 60 ms of it. [joins]: places cut at a breath on purpose."""
    out = []
    for i, (a, b) in taken.items():
        for t in (a, b):
            k = int(round(t / FRAME_S))
            if k < 3 or k >= len(quiet) - 3 or any(abs(t - j) < 0.1 for j in joins):
                continue
            if any(abs(t - o) < 0.03 for n, c in taken.items() if n != i for o in c):
                continue                # two replaced lines touch: nothing is kept there
            if not quiet[k - 3:k + 4].any():
                out.append(f"{t:.2f}: the cut runs through speech")
    return out


def uncovered(spans, taken, segments, cut_start, step=0.01):
    """Stretches (≥ 0.25 s) of the original's phrases that stay in the lesson but lie under no English line.
    A phrase may be partly cut and partly English: only what neither covers counts."""
    known = sorted([tuple(c) for c in taken.values()] + [(s["start"], s["end"]) for s in segments if s["lang"] == "en"])
    out = []
    for a, b in spans:
        a, run = max(a, cut_start), None
        for k in range(int(round((b - a) / step)) + 1):
            t = a + k * step
            free = t < b and not any(x - 0.1 <= t <= y + 0.1 for x, y in known)
            if free and run is None:
                run = t
            elif not free and run is not None:
                if t - run >= 0.25:
                    out.append((round(run, 2), round(t, 2)))
                run = None
    return out


def russian_left(heard, fixes):
    """Kept phrases that sound Russian to the ear, unless a person accepted them in fixes.json."""
    return [f"{p['start']}: kept as English but sounds Russian" for p in heard
            if p["lang"] == "en" and p["raw"] < 0
            and not any(p["start"] - 0.05 <= f["start"] < p["end"] for f in fixes)]
