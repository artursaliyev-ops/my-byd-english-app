"""PROTOTYPE (uzbek-lessons trial lesson): repair one transcript.

For every `ru` segment that is not Latin-only, detect the spoken language from
the audio; re-transcribe English ones in English; split segments that merge two
languages; drop invented lines. `lang` becomes the spoken language.

Usage: tools/.venv/bin/python tools/proto_uz_repair.py LESSON_ID  (e.g. I_01)
Writes tools/out/uz_trial/<id>.repaired.json and <id>.repair_log.json
"""
import glob, json, re, sys, time

import mlx.core as mx
import mlx_whisper
import numpy as np
from mlx_whisper.audio import N_FRAMES, SAMPLE_RATE, load_audio, log_mel_spectrogram, pad_or_trim
from mlx_whisper.decoding import detect_language
from mlx_whisper.load_models import load_model
from mlx_whisper.tokenizer import get_tokenizer

MODEL = "mlx-community/whisper-large-v3-mlx"
CYR, LAT = re.compile(r"[А-Яа-яЁё]"), re.compile(r"[A-Za-z]")
INVENTED = re.compile(r"(?i)продолжение следует|субтитр|редактор|new thinking allowed|spyenglish|игорь серов")
ODD = re.compile(r"[^\x00-\x7fА-Яа-яЁё«»—–…’“”‘№°]")


def main(lid):
    t0 = time.time()
    part, num = lid.split("_")
    audio = np.array(load_audio(glob.glob(f"sources/*/*/Pimsleur_{part}_{num}.mp3")[0]))
    d = json.load(open(f"transcripts/{lid}.json"))
    model = load_model(MODEL)
    tok = get_tokenizer(True, num_languages=model.num_languages)

    def clip(a, b):
        return audio[int(max(0, a - 0.12) * SAMPLE_RATE):int((b + 0.12) * SAMPLE_RATE)]

    def spoken(a, b):
        mel = log_mel_spectrogram(clip(a, b), n_mels=model.dims.n_mels, padding=480000)
        mel = pad_or_trim(mel, N_FRAMES, axis=-2).astype(mx.float16)
        p = detect_language(model, mel[None], tok)[1][0]
        return round(p.get("ru", 0), 3), round(p.get("en", 0), 3)

    def words(a, b, lang):
        r = mlx_whisper.transcribe(clip(a, b), path_or_hf_repo=MODEL, language=lang, word_timestamps=True,
                                   condition_on_previous_text=False)
        off = max(0, a - 0.12)
        return [dict(w=w["word"].strip(), start=round(off + w["start"], 2), end=round(off + w["end"], 2))
                for s in r["segments"] for w in s.get("words", []) if w["word"].strip()]

    out, log = [], []
    for s in d["segments"]:
        t = s["text"]
        c, l = bool(CYR.search(t)), bool(LAT.search(t))
        if INVENTED.search(t) or ODD.search(t):
            log.append(dict(action="dropped", **s)); continue
        if l and not c:
            out.append(dict(s, lang="en")); continue
        ru, en = spoken(s["start"], s["end"])
        if c and l:
            ws = words(s["start"], s["end"], "ru")
            kinds = ["c" if CYR.search(w["w"]) else "l" if LAT.search(w["w"]) else None for w in ws]
            for i in range(len(kinds)):                      # digits/punctuation follow their neighbour
                if kinds[i] is None:
                    kinds[i] = kinds[i - 1] if i else next((k for k in kinds if k), "c")
            switches = [i for i in range(1, len(kinds)) if kinds[i] != kinds[i - 1]]
            if len(switches) == 1 and ws:
                i = switches[0]
                a = dict(start=s["start"], end=ws[i - 1]["end"], text=" ".join(w["w"] for w in ws[:i]),
                         lang="ru" if kinds[0] == "c" else "en")
                b = dict(start=ws[i]["start"], end=s["end"], text=" ".join(w["w"] for w in ws[i:]),
                         lang="ru" if kinds[i] == "c" else "en")
                out += [a, b]
                log.append(dict(action="split", was=t, start=s["start"], into=[a["text"], b["text"]])); continue
            out.append(dict(s, lang="ru"))                   # a Russian sentence quoting English
            continue
        if max(ru, en) < 0.6:
            out.append(dict(s, lang="ru"))
            log.append(dict(action="unsure", ru=ru, en=en, **s)); continue
        if en > ru:
            ws = words(s["start"], s["end"], "en")
            new = " ".join(w["w"] for w in ws) or t
            out.append(dict(start=s["start"], end=s["end"], text=new, lang="en"))
            log.append(dict(action="retranscribed", was=t, now=new, start=s["start"], ru=ru, en=en)); continue
        out.append(dict(s, lang="ru"))
    d["segments"] = out
    d["repaired"] = True
    json.dump(d, open(f"tools/out/uz_trial/{lid}.repaired.json", "w"), ensure_ascii=False, indent=1)
    json.dump(log, open(f"tools/out/uz_trial/{lid}.repair_log.json", "w"), ensure_ascii=False, indent=1)
    import collections
    print("actions", dict(collections.Counter(x["action"] for x in log)), "segments", len(out),
          "ru", sum(x["lang"] == "ru" for x in out), "seconds", round(time.time() - t0, 1))


main(sys.argv[1])
