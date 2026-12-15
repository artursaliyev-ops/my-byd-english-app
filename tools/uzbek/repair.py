"""Rebuild a lesson's Whisper transcript from the sound, with no hand fixes.

The audio is cut into phrases at every 160 ms hush. Each phrase gets a spoken
language, decided together by the ear, the script of the text over it and its
neighbours. The segments are then rebuilt on the phrases:
  no phrase under a segment        -> phantom, dropped
  phrases match the text's script  -> text kept, edges moved to the speech
  anything else                    -> split per language and pause, re-transcribed
  a phrase under no segment        -> missed speech, transcribed and added
See .scratch/uzbek-lessons/spec.md, section 3.
"""
from __future__ import annotations

import collections
import re

import numpy as np

from text import COMMAND, LAT, LOOP, junk, quotes, script, split_command

PAUSE = 1.2         # a longer silence inside a line is a real pause and must survive
NEAR = 0.35         # phrases closer than this belong to one utterance


def jingle_end(segments) -> float:
    """Where the pirate site's opening (parts II and III) ends, or 0."""
    return max([s["end"] for s in segments if s["start"] < 40 and "spyenglish" in s["text"].lower()] or [0.0])


def owners(P, S):
    """For each phrase, the segment it overlaps most, or None."""
    out = []
    for a, b in P:
        best, at = 0.0, None
        for i, s in enumerate(S):
            o = min(b, s["end"]) - max(a, s["start"])
            if o > best:
                best, at = o, i
        out.append(at if best >= min(0.25 * (b - a), 0.3) else None)
    return out


def scores(P, S, owner, raw, tie):
    """Evidence per phrase: > 0 English. [tie] settles very short phrases that contradict an English text."""
    whole = collections.defaultdict(float)      # what each segment sounds like as a whole
    for (a, b), o, x in zip(P, owner, raw):
        whole[o] += (b - a) * x
    out = []
    for n, ((a, b), o, x) in enumerate(zip(P, owner, raw)):
        t = S[o]["text"] if o is not None else ""
        kind = script(t)
        if b - a < 0.8 and kind == "en" and x < -1:
            out.append(tie(a, b)); continue
        v = float(np.clip(x, -4, 4)) * min(1, (b - a) / 0.8)
        if v < 0:
            v *= 2          # the narrator quotes English inside Russian; nobody quotes Russian inside English
        v += {"en": 2.5, "ru": -1.0}.get(kind, 0)
        if kind == "mixed":
            first = not n or owner[n - 1] != o
            if quotes(t) and whole[o] < 0:
                v = min(v, 0) - 4
            elif COMMAND.match(t) and not first:
                v = -8 if x < 0 else v - 1                      # "Say, <Russian phrase>"
            elif COMMAND.match(t) and x > 1 and n + 1 < len(P) and owner[n + 1] == o and raw[n + 1] < 0:
                v += 4                                          # the command in front of it
        out.append(v)
    return out


def label(P, score):
    """Viterbi over the phrases: switching language is dear when there is no gap."""
    best, back = [(0.0, 0.0)], []
    for i, x in enumerate(score):
        gap = P[i][0] - P[i - 1][1] if i else 9
        cost = 3 if gap < 0.25 else 1.5 if gap < 0.5 else 0.3
        row, bk = [], []
        for l, v in ((0, -x / 2), (1, x / 2)):
            stay, move = best[-1][l], best[-1][1 - l] - cost
            row.append(max(stay, move) + v)
            bk.append(l if stay >= move else 1 - l)
        best.append(tuple(row)); back.append(bk)
    l, lab = int(np.argmax(best[-1])), []
    for bk in reversed(back):
        lab.append("en" if l else "ru")
        l = bk[l]
    return lab[::-1]


def repair(segments, P, ear, raw):
    """Returns (segments, phrases, log). [raw] is ear.hear(P); [P] starts after the jingle."""
    log = []
    cut = jingle_end(segments)
    S = []
    for s in segments:
        if junk(s["text"]) or s["start"] < cut - 0.5:
            log.append(dict(action="dropped", **s))
        else:
            S.append(s)
    P, raw = list(P), list(raw)
    owner = owners(P, S)

    # A phrase that sounds like neither may be two languages with almost no gap: cut it at a breath.
    for i in reversed(range(len(P))):
        a, b = P[i]
        if abs(raw[i]) > 2 or b - a < 0.8:
            continue
        c = round(ear.breath(a, b), 2)
        u, v = ear.hear([(a, c), (c, b)])
        if u * v < 0 and min(abs(u), abs(v)) > 1:
            log.append(dict(action="two languages", start=a, end=b, at=c))
            P[i:i + 1], raw[i:i + 1], owner[i:i + 1] = [(a, c), (c, b)], [u, v], [owner[i]] * 2

    def tie(a, b):
        en, ru = ear.transcribe(a, b, "en")[1], ear.transcribe(a, b, "ru")[1]
        log.append(dict(action="tie", start=a, end=b, en=round(en, 2), ru=round(ru, 2)))
        return 2.5 if en > ru else -2.5

    lab = label(P, scores(P, S, owner, raw, tie))
    out = []

    def emit(ix, t=None, why=None, was=None):
        a, b, lang = P[ix[0]][0], P[ix[-1]][1], lab[ix[0]]
        if t is None:
            t = ear.transcribe(a, b, lang)[0]
            if junk(t) or LOOP.search(t):               # Whisper lost its way: once more with a little more around it
                t = ear.transcribe(a, b, lang, pad=0.3)[0]
            if b - a < 0.45 and junk(t):
                log.append(dict(action="noise", start=a, end=b, text=t)); return
            wrong = junk(t) or LOOP.search(t) or script(t) == ("en" if lang == "ru" else "ru")
            log.append(dict(action="check" if wrong else why, start=a, end=b, lang=lang, text=t, was=was))
            if junk(t) or LOOP.search(t):
                t = was or ""
        if not t:
            log.append(dict(action="unsure", start=a, end=b, lang=lang, text="(speech without text)"))
            if lang == "en":
                return          # the sound stays in the lesson, there is just nothing to show for it
        out.append(dict(start=a, end=b, text=t or "…", lang=lang, _ix=ix))

    def groups(ix):
        g = [[ix[0]]]
        for i in ix[1:]:
            if lab[i] != lab[g[-1][-1]] or P[i][0] - P[g[-1][-1]][1] > PAUSE:
                g.append([i])
            else:
                g[-1].append(i)
        return g

    for i, o in enumerate(owner):           # a stray phrase right beside a line of its language is that line's edge
        if o is None:
            for j in (i - 1, i + 1):
                if 0 <= j < len(P) and owner[j] is not None and lab[j] == lab[i] \
                        and max(P[i][0] - P[j][1], P[j][0] - P[i][1]) < NEAR:
                    owner[i] = owner[j]; break
    for i in range(1, len(P)):              # the end of a Russian line lying under an invented English one
        o, q = owner[i], owner[i - 1]
        if o is not None and q is not None and o != q and lab[i] == lab[i - 1] == "ru" and P[i][0] - P[i - 1][1] < 0.45 \
                and script(S[o]["text"]) == "en" and script(S[q]["text"]) != "en":
            owner[i] = q
    own = collections.defaultdict(list)
    for i, o in enumerate(owner):
        own[o].append(i)
    for o, s in enumerate(S):
        ix = own.get(o)
        if not ix:
            log.append(dict(action="phantom", **s)); continue
        g, kind, lang = groups(ix), script(s["text"]), lab[ix[0]]
        pace = len(s["text"]) / sum(P[i][1] - P[i][0] for i in ix)
        if len(g) == 1 and lang == "ru" and not 5 < pace < 32 and not re.search(r"\d", s["text"]):
            emit(ix, None, "misfit", s["text"])         # far too much or too little text for the sound
        elif len(g) == 1 and (kind in (lang, "none") or kind == "mixed" and lang == "ru"):
            emit(ix, s["text"])
        else:
            two = split_command(s["text"])
            if two and [lab[x[0]] for x in g] == ["en", "ru"] and P[g[1][-1]][1] - P[g[1][0]][0] < 0.8:
                emit(g[0], two[0]); emit(g[1], two[1])  # too short to transcribe alone: the text splits itself
            else:
                for x in g:
                    emit(x, None, "split" if len(g) > 1 else "relabelled", s["text"])
    stray = own.get(None, [])
    while stray:
        x = [stray.pop(0)]
        while stray and stray[0] == x[-1] + 1 and lab[stray[0]] == lab[x[0]] and P[stray[0]][0] - P[x[-1]][1] < 0.7:
            x.append(stray.pop(0))
        emit(x, None, "added")

    for i, ((a, b), x) in enumerate(zip(P, raw)):       # what the rules cannot settle is listed
        before, after = a - P[i - 1][1] if i else 9, P[i + 1][0] - b if i + 1 < len(P) else 9
        if (x < 0 and lab[i] == "en") or (abs(x) < 1.5 and min(before, after) > 0.5) \
                or (x > 2 and lab[i] == "ru" and after > 1.5):
            log.append(dict(action="unsure", start=a, end=b, lang=lab[i],
                            text=next((s["text"] for s in out if i in s["_ix"]), "")))
    for s in out:
        if s["lang"] == "ru" and script(s["text"]) == "mixed" and COMMAND.match(s["text"]) and LAT.match(s["text"]):
            log.append(dict(action="unsure", start=s["start"], end=s["end"], lang="ru", text=s["text"]))
    out.sort(key=lambda s: s["start"])
    for s in out:
        s.pop("_ix")
    heard = [dict(start=a, end=b, lang=l, raw=x) for (a, b), l, x in zip(P, lab, raw)]
    return out, heard, log


def apply_fixes(segments, heard, log, fixes):
    """A person's corrections (fixes.json): {"start", and "lang"/"text" to change, or "ok" to accept}.
    With "end", only the stretch start..end of the line changes: the line is split around it, and
    "before"/"after" give the text of what is left on either side (otherwise it keeps the old text)."""
    for f in fixes:
        s = next((s for s in segments if s["start"] - 0.05 <= f["start"] < s["end"]), None)
        if s is None:
            raise SystemExit(f"fixes.json: no line at {f['start']}")
        if "end" in f and f["end"] < s["end"] - 0.05:
            rest = next(x["start"] for x in heard if x["start"] >= f["end"] - 0.05)
            segments.insert(segments.index(s) + 1, {**s, "start": rest, "text": f.get("after", s["text"])})
            s["end"] = f["end"]
        if f["start"] > s["start"] + 0.05:
            stop = max(x["end"] for x in heard if x["end"] <= f["start"] + 0.05)
            segments.insert(segments.index(s), {**s, "end": stop, "text": f.get("before", s["text"])})
            s["start"] = f["start"]
        s.update({k: f[k] for k in ("lang", "text") if k in f})
    settled = lambda x: any(x["start"] - 0.05 <= f["start"] < x["end"] for f in fixes)
    return [x for x in log if x["action"] == "unsure" and not settled(x)]
