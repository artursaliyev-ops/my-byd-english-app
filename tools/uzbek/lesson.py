"""Lay an Uzbek lesson out: English and silences from the original, Uzbek recordings for the Russian lines."""
from __future__ import annotations

import numpy as np

from sound import FRAME_S, rms

RATE = 22050
LEAD, TAIL = 0.04, 0.06     # what a cut takes around the speech, so no onset or decay is left behind
FADE_S = 0.02
CLICK_S, CLICK_NEAR_S = 0.3, 0.4


def trim(x: np.ndarray) -> np.ndarray:
    loud = np.where(np.abs(x) > 0.03 * max(1e-9, float(np.abs(x).max())))[0] if len(x) else []
    return x[max(0, loud[0] - int(0.03 * RATE)):loud[-1] + int(0.05 * RATE)] if len(loud) else x


def fade(x: np.ndarray) -> np.ndarray:
    x, n = x.copy(), min(int(FADE_S * RATE), len(x) // 2)
    if n:
        x[:n] *= np.linspace(0, 1, n)
        x[-n:] *= np.linspace(1, 0, n)
    return x


def absorb(quiet: np.ndarray, b: float, limit: float) -> float:
    """Moves a cut's end past a last click or breath of the narrator just after it, never past [limit]."""
    frame = lambda t: int(round(t / FRAME_S))
    while True:
        k = j = frame(b)
        while j < len(quiet) and quiet[j]:
            j += 1
        e = j
        while e < len(quiet) and not quiet[e]:
            e += 1
        if j == k or (j - k) * FRAME_S >= CLICK_NEAR_S or (e - j) * FRAME_S > CLICK_S or (e + 1) * FRAME_S > limit:
            return b
        b = (e + 1) * FRAME_S


def cuts(segments, quiet: np.ndarray, length: float, cut_start: float = 0.0) -> dict[int, tuple[float, float]]:
    """For each Russian line, the stretch of the original it takes away (seconds). Never reaches a neighbour."""
    out, floor = {}, cut_start
    for i, s in enumerate(segments):
        if s["lang"] != "ru":
            floor = max(floor, s["end"])
            continue
        following = segments[i + 1]["start"] if i + 1 < len(segments) else length
        a = max(floor, s["start"] - min(LEAD, max(0.0, s["start"] - floor) / 2))
        b = min(length, s["end"] + min(TAIL, max(0.0, following - s["end"]) / 2))
        b = max(a, absorb(quiet, b, following - 0.05))
        out[i] = (round(a, 3), round(b, 3))
        floor = b
    return out


def assemble(audio: np.ndarray, segments, uzbek: dict[int, str], clips: dict[int, np.ndarray], quiet: np.ndarray,
             cut_start: float = 0.0):
    """Returns (audio, transcript segments, lines that came out much longer than the Russian)."""
    taken = cuts(segments, quiet, len(audio) / RATE, cut_start)
    pos = int(cut_start * RATE)
    parts, out, long_lines, written = [], [], [], 0
    shift = -pos / RATE                 # kept segments move by the growth of everything replaced before them
    for i, s in enumerate(segments):
        if i not in taken:
            start = round(s["start"] + shift, 2)
            out.append(dict(start=start, end=round(s["end"] + shift, 2), text=s["text"], lang="en"))
            continue
        a, b = (int(t * RATE) for t in taken[i])
        a = max(a, pos); b = max(a, b)
        clip, level = trim(clips[i]), rms(audio[a:b])
        if rms(clip) > 0 and level > 0:
            clip = clip * (level / rms(clip))
        clip = fade(np.clip(clip, -1, 1))
        parts += [audio[pos:a], clip]
        start = (written + a - pos) / RATE
        written += a - pos + len(clip)
        pos = b
        shift = (written - b) / RATE
        out.append(dict(start=round(start, 2), end=round(written / RATE, 2), text=uzbek[i], lang="uz",
                        src_text=s["text"], src_start=s["start"], src_end=s["end"]))
        if len(clip) > 1.5 * (b - a) and len(clip) - (b - a) > RATE:
            long_lines.append(dict(start=round(start, 2), ru_s=round((b - a) / RATE, 2), uz_s=round(len(clip) / RATE, 2),
                                   uz=uzbek[i]))
    parts.append(audio[pos:])
    return np.concatenate(parts), out, taken, long_lines
