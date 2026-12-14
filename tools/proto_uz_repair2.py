"""PROTOTYPE (uzbek-lessons, automatic repair): repair one transcript with no hand fixes.

Works from the sound instead of Whisper's segment edges. The audio is cut into
phrases at every 160 ms hush, each phrase gets a spoken language (audio
detection, the script of the text over it and its neighbours decide together),
and the segments are rebuilt on those phrases:
  no phrase under a segment      -> phantom, dropped
  phrases match the text's script -> text kept, edges moved to the speech
  anything else                  -> split per language and pause, re-transcribed
  a phrase under no segment      -> missed speech, transcribed and added

Usage: tools/.venv/bin/python tools/proto_uz_repair2.py LESSON_ID [TRANSCRIPT_JSON]
Writes tools/out/uz_trial/auto/<id>.repaired.json and <id>.repair_log.json
"""
import collections, glob, json, os, re, sys, time

import mlx.core as mx
import mlx_whisper
import numpy as np
from mlx_whisper.audio import N_FRAMES, SAMPLE_RATE as SR, load_audio, log_mel_spectrogram, pad_or_trim
from mlx_whisper.decoding import detect_language
from mlx_whisper.transcribe import ModelHolder
from mlx_whisper.tokenizer import get_tokenizer

MODEL = "mlx-community/whisper-large-v3-mlx"
OUT = "tools/out/uz_trial/auto"
CYR, LAT = re.compile(r"[А-Яа-яЁё]"), re.compile(r"[A-Za-z]")
INVENTED = re.compile(r"(?i)продолжение следует|субтитр|редактор|new thinking allowed|spyenglish|игорь серов|dimatorzok")
ODD = re.compile(r"[^\x00-\x7fА-Яа-яЁё«»—–…’“”‘№°éñ]")
FR = int(0.02 * SR)
HUSH = 8            # 160 ms
PAUSE = 1.2         # a longer silence inside a line is a real pause and must survive
NEAR = 0.35         # phrases closer than this belong to one utterance


def phrases(audio):
    e = np.sqrt((audio[:len(audio) // FR * FR].reshape(-1, FR) ** 2).mean(1))
    db = 20 * np.log10(e + 1e-6)
    quiet = db < max(np.percentile(db, 20) + 6, np.percentile(db, 95) - 35)
    out, k = [], 0
    while k < len(quiet):
        if quiet[k]:
            k += 1; continue
        j = last = k
        while j < len(quiet) and j - last < HUSH:
            if not quiet[j]:
                last = j
            j += 1
        if last - k >= 5:
            out.append([k * FR / SR, (last + 1) * FR / SR])
        k = last + 1
    return out


def script(t):
    c, l = bool(CYR.search(t)), bool(LAT.search(t))
    return "mixed" if c and l else "ru" if c else "en" if l else "none"


COMMAND = re.compile(r"(?i)^\W*(now|say|ask|answer|try|tell|how|listen|and|again|he|she|they|you|your|here|what|repeat|do|i|we)\b")


def quotes(t):
    """A Russian sentence that only quotes a few English words, at whichever end."""
    if script(t) != "mixed":
        return False
    w = t.split()
    k = [script(x) for x in w]
    k = [x if x != "none" else None for x in k]
    c = [i for i, x in enumerate(k) if x == "ru"]
    head, tail = c[0], len(w) - 1 - c[-1]
    if head and (head > 2 or COMMAND.match(t) or re.search(r"[.?!,]$", w[head - 1])):
        return False
    return tail <= 3 and not (tail and re.search(r"[.?!]$", w[c[-1]]))


def main(lid, path):
    t0 = time.time()
    part, num = lid.split("_")
    audio = np.array(load_audio(glob.glob(f"sources/*/*/Pimsleur_{part}_{num}.mp3")[0]))
    d = json.load(open(path))
    model = ModelHolder.get_model(MODEL, mx.float16)
    tok = get_tokenizer(True, num_languages=model.num_languages)
    log = []

    def clip(a, b, pad=0.1):
        return audio[int(max(0, a - pad) * SR):int((b + pad) * SR)]

    def text(a, b, lang):
        r = mlx_whisper.transcribe(clip(a, b), path_or_hf_repo=MODEL, language=lang, condition_on_previous_text=False)
        return r["text"].strip()

    # The pirate site's jingle before the lesson (parts II and III) is cut away with its text.
    cut = max([s["end"] for s in d["segments"] if s["start"] < 40 and "spyenglish" in s["text"].lower()] or [0.0])
    S = []
    for s in d["segments"]:
        if INVENTED.search(s["text"]) or ODD.search(s["text"]) or s["start"] < cut - 0.5:
            log.append(dict(action="dropped", **s))
        else:
            S.append(s)
    P = [p for p in phrases(audio) if p[0] >= cut - 0.2]

    # Owner: the segment a phrase overlaps most.
    owner = []
    for a, b in P:
        best, at = 0.0, None
        for i, s in enumerate(S):
            if s["start"] < b and s["end"] > a:
                o = min(b, s["end"]) - max(a, s["start"])
                if o > best:
                    best, at = o, i
        owner.append(at if best >= min(0.25 * (b - a), 0.3) else None)

    # Language of each phrase.
    en, cache = [], f"{OUT}/{lid}.raw.json"
    if os.environ.get("REUSE") and os.path.exists(cache):       # skip detection while tuning the rules
        old = json.load(open(cache))
        en = [old[str(round(a, 2))] for a, b in P]

    def hear(pp):
        got = []
        for k in range(0, len(pp), 16):
            mel = mx.stack([pad_or_trim(log_mel_spectrogram(clip(a, b), n_mels=model.dims.n_mels, padding=480000),
                                        N_FRAMES, axis=-2) for a, b in pp[k:k + 16]]).astype(mx.float16)
            for p in detect_language(model, mel, tok)[1]:
                got.append(float(np.log((p.get("en", 0) + .01) / (p.get("ru", 0) + .01))))
        return got

    if not en:
        en = hear(P)
        os.makedirs(OUT, exist_ok=True)
        json.dump({str(round(a, 2)): x for (a, b), x in zip(P, en)}, open(cache, "w"))
    # A phrase that sounds like neither may be two languages with almost no gap ("Say, <Russian>"): cut it at a breath.
    for i in reversed(range(len(P))):
        a, b = P[i]
        if abs(en[i]) > 2 or b - a < 0.8:
            continue
        e = np.sqrt((audio[int(a * SR):int(b * SR) // FR * FR][:int((b - a) * SR) // FR * FR].reshape(-1, FR) ** 2).mean(1))
        m = np.convolve(e, np.ones(3) / 3, "same"); m[:12] = m[-12:] = 9
        c = a + (int(np.argmin(m)) + .5) * FR / SR
        u, v = hear([[a, c], [c, b]])
        if u * v < 0 and min(abs(u), abs(v)) > 1:
            log.append(dict(action="two languages", start=round(a, 2), end=round(b, 2), at=round(c, 2), raw=[round(u, 1), round(v, 1)]))
            P[i:i + 1] = [[a, c], [c, b]]; en[i:i + 1] = [u, v]; owner[i:i + 1] = [owner[i]] * 2
    t_lang = time.time()
    def sure(a, b, lang):
        g = mlx_whisper.transcribe(clip(a, b), path_or_hf_repo=MODEL, language=lang, condition_on_previous_text=False)["segments"]
        return np.mean([s["avg_logprob"] for s in g]) if g else -9

    ear = collections.defaultdict(float)        # what each segment sounds like as a whole
    for (a, b), o, x in zip(P, owner, en):
        ear[o] += (b - a) * x
    score = []      # > 0: English
    for n, ((a, b), o, x) in enumerate(zip(P, owner, en)):
        if b - a < 0.8 and o is not None and script(S[o]["text"]) == "en" and x < -1:
            e, u = sure(a, b, "en"), sure(a, b, "ru")       # too short to trust one ear: ask which reads better
            log.append(dict(action="tie", start=round(a, 2), end=round(b, 2), raw=round(x, 2), en=round(float(e), 2),
                            ru=round(float(u), 2), text=S[o]["text"]))
            score.append(2.5 if e > u else -2.5); continue
        x = np.clip(x, -4, 4) * min(1, (b - a) / 0.8)
        if x < 0:
            x *= 2          # the narrator quotes English inside Russian; nobody quotes Russian inside English
        if o is not None:
            x += {"en": 2.5, "ru": -1.0}.get(script(S[o]["text"]), 0)
            if quotes(S[o]["text"]) and ear[o] < 0:
                x = min(x, 0) - 4
            elif script(S[o]["text"]) == "mixed" and COMMAND.match(S[o]["text"]) and n and owner[n - 1] == o:
                x = -8 if en[n] < 0 else x - 1      # "Say, <Russian phrase>"
        score.append(x)
    for n, o in enumerate(owner):           # the command itself, in front of the Russian phrase, is English
        if o is not None and (not n or owner[n - 1] != o) and en[n] > 1 and n + 1 < len(P) and owner[n + 1] == o and en[n + 1] < 0 \
                and script(S[o]["text"]) == "mixed" and COMMAND.match(S[o]["text"]):
            score[n] += 4
    best = [[0.0, 0.0]]; back = []
    for i, x in enumerate(score):           # Viterbi: switching language is dear when there is no gap
        gap = P[i][0] - P[i - 1][1] if i else 9
        cost = 3 if gap < 0.25 else 1.5 if gap < 0.5 else 0.3
        row, bk = [], []
        for l, v in ((0, -x / 2), (1, x / 2)):
            stay, move = best[-1][l], best[-1][1 - l] - cost
            row.append(max(stay, move) + v); bk.append(l if stay >= move else 1 - l)
        best.append(row); back.append(bk)
    l = int(np.argmax(best[-1])); lab = []
    for bk in reversed(back):
        lab.append("en" if l else "ru"); l = bk[l]
    lab.reverse()

    out = []

    def emit(ix, t=None, why=None, was=None):
        a, b, lang = P[ix[0]][0], P[ix[-1]][1], lab[ix[0]]
        if t is None:
            t = text(a, b, lang)
            if b - a < 0.45 and (not t or INVENTED.search(t) or ODD.search(t)):
                log.append(dict(action="noise", start=round(a, 2), end=round(b, 2), lang=lang, now=t)); return
            if re.search(r"(?i)\b(\w+)\W+(\1\W+){2,}\1\b", t):     # Whisper stuck in a loop
                log.append(dict(action="check", start=round(a, 2), end=round(b, 2), lang=lang, now=t, was=was)); t = was or ""
            bad = not t or INVENTED.search(t) or ODD.search(t) or script(t) == ("en" if lang == "ru" else "ru")
            log.append(dict(action="check" if bad else why, start=round(a, 2), end=round(b, 2), lang=lang, now=t, was=was,
                            score=[round(score[i], 1) for i in ix]))
            if bad and (not t or INVENTED.search(t) or ODD.search(t)):
                t = was or ""
        out.append(dict(start=round(a, 2), end=round(b, 2), text=t, lang=lang, _ix=ix))

    def groups(ix):
        g = [[ix[0]]]
        for i in ix[1:]:
            if lab[i] != lab[g[-1][-1]] or P[i][0] - P[g[-1][-1]][1] > PAUSE:
                g.append([i])
            else:
                g[-1].append(i)
        return g

    own = collections.defaultdict(list)
    for i, o in enumerate(owner):
        if o is not None:
            own[o].append(i)
    for i, o in enumerate(owner):           # a stray phrase right beside a line of its language is that line's edge
        if o is None:
            for j in (i - 1, i + 1):
                if 0 <= j < len(P) and owner[j] is not None and lab[j] == lab[i] \
                        and max(P[i][0] - P[j][1], P[j][0] - P[i][1]) < NEAR:
                    own[owner[j]].append(i); owner[i] = owner[j]; break
    for i in range(1, len(P)):              # the end of a Russian line lying under an invented English one
        o, q = owner[i], owner[i - 1]
        if o is not None and q is not None and o != q and lab[i] == lab[i - 1] == "ru" and P[i][0] - P[i - 1][1] < 0.45 \
                and script(S[o]["text"]) == "en" and script(S[q]["text"]) != "en":
            own[o].remove(i); own[q].append(i); owner[i] = q
    for o, s in enumerate(S):
        ix = sorted(own.get(o, []))
        if not ix:
            log.append(dict(action="phantom", **s)); continue
        g, k = groups(ix), script(s["text"])
        pace = len(s["text"]) / sum(P[i][1] - P[i][0] for i in ix)
        if len(g) == 1 and lab[ix[0]] == "ru" and not 5 < pace < 32 and not re.search(r"\d", s["text"]):
            emit(ix, None, "misfit", s["text"])     # far too much or too little text for the sound
        elif len(g) == 1 and (k in (lab[ix[0]], "none") or k == "mixed" and lab[ix[0]] == "ru"):
            emit(ix, s["text"])
        else:
            w = s["text"].split()
            at = next((i for i, y in enumerate(w) if script(y) == "ru"), 0)
            if [lab[x[0]] for x in g] == ["en", "ru"] and P[g[1][-1]][1] - P[g[1][0]][0] < 0.8 and at and not any(script(y) == "en" for y in w[at:]):
                emit(g[0], " ".join(w[:at])); emit(g[1], " ".join(w[at:]))     # too short to transcribe alone: the text splits itself
                log.append(dict(action="split by text", start=s["start"], end=s["end"], text=s["text"])); continue
            for x in g:
                emit(x, None, "split" if len(g) > 1 else "relabelled", s["text"])
    stray = [i for i in range(len(P)) if owner[i] is None]
    while stray:
        x = [stray.pop(0)]
        while stray and stray[0] == x[-1] + 1 and lab[stray[0]] == lab[x[0]] and P[stray[0]][0] - P[x[-1]][1] < 0.7:
            x.append(stray.pop(0))
        emit(x, None, "added")
    for i, ((a, b), x) in enumerate(zip(P, en)):     # what the rules cannot settle is listed
        before, after = a - P[i - 1][1] if i else 9, P[i + 1][0] - b if i + 1 < len(P) else 9
        if (x < 0 and lab[i] == "en") or (abs(x) < 1.5 and min(before, after) > 0.5) or (x > 2 and lab[i] == "ru" and after > 1.5):
            log.append(dict(action="unsure", start=round(a, 2), end=round(b, 2), lang=lab[i], raw=round(x, 2),
                            text=next((s["text"] for s in out if i in s["_ix"]), "")))
    for s in out:
        if s["lang"] == "ru" and script(s["text"]) == "mixed" and COMMAND.match(s["text"]) and LAT.match(s["text"]):
            log.append(dict(action="unsure", start=s["start"], end=s["end"], lang="ru", text=s["text"]))
    out.sort(key=lambda s: s["start"])
    out = [s for s in out if s["text"]]
    for s in out:
        s.pop("_ix")
    d["segments"] = out
    d["cut_start"] = round(cut, 2)
    os.makedirs(OUT, exist_ok=True)
    json.dump(d, open(f"{OUT}/{lid}.repaired.json", "w"), ensure_ascii=False, indent=1)
    json.dump(log, open(f"{OUT}/{lid}.repair_log.json", "w"), ensure_ascii=False, indent=1)
    json.dump([dict(a=round(a, 2), b=round(b, 2), lab=l, s=round(x, 2), raw=round(r, 2)) for (a, b), l, x, r in zip(P, lab, score, en)],
              open(f"{OUT}/{lid}.phrases.json", "w"))
    print(lid, dict(collections.Counter(x["action"] for x in log)), "phrases", len(P), "segments", len(out),
          "ru", sum(x["lang"] == "ru" for x in out), f"detect {t_lang-t0:.0f}s total {time.time()-t0:.0f}s")


main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f"transcripts/{sys.argv[1]}.json")
