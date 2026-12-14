"""Ask Whisper which language is spoken in a sample of transcript segments
(uzbek-lessons ticket 03). The text alone cannot tell: in the Russian pass
Whisper sometimes writes spoken English down as a Russian translation.

Samples per lesson: N Cyrillic-only `ru` segments, N mixed ones, every
digits-only one. Prints a summary, writes every verdict to OUT.

Usage: tools/.venv/bin/python tools/label_audio_check.py SOURCES_DIR OUT.json [N]
"""
import collections, glob, json, random, re, sys

import mlx.core as mx
import numpy as np
from mlx_whisper.audio import N_FRAMES, SAMPLE_RATE, load_audio, log_mel_spectrogram, pad_or_trim
from mlx_whisper.decoding import detect_language
from mlx_whisper.load_models import load_model
from mlx_whisper.tokenizer import get_tokenizer

CYR = re.compile(r"[А-Яа-яЁё]")
LAT = re.compile(r"[A-Za-z]")


def kind(s):
    c, l = bool(CYR.search(s["text"])), bool(LAT.search(s["text"]))
    return "mixed" if c and l else "cyr" if c else "lat" if l else "none"


def main(sources, out, n=20):
    model = load_model("mlx-community/whisper-large-v3-mlx")
    tok = get_tokenizer(True, num_languages=model.num_languages)
    random.seed(3)
    rows = []
    for path in sorted(glob.glob("transcripts/*.json")):
        d = json.load(open(path))
        part, num = d["id"].split("_")
        mp3 = glob.glob(f"{sources}/*/*/Pimsleur_{part}_{num}.mp3")
        if not mp3:
            continue
        audio = np.array(load_audio(mp3[0]))
        groups = collections.defaultdict(list)
        for s in d["segments"]:
            if s.get("lang") == "ru" and kind(s) != "lat":
                groups[kind(s)].append(s)
        for k, ss in groups.items():
            for s in ss if k == "none" else random.sample(ss, min(n, len(ss))):
                clip = audio[int(max(0, s["start"] - 0.1) * SAMPLE_RATE):int((s["end"] + 0.1) * SAMPLE_RATE)]
                if len(clip) < 1600:
                    continue
                mel = log_mel_spectrogram(clip, n_mels=model.dims.n_mels, padding=480000)
                mel = pad_or_trim(mel, N_FRAMES, axis=-2).astype(mx.float16)
                _, probs = detect_language(model, mel[None], tok)
                p = probs[0]
                rows.append(dict(id=d["id"], start=s["start"], dur=round(s["end"] - s["start"], 2),
                                 kind=k, text=s["text"], ru=round(p.get("ru", 0), 3), en=round(p.get("en", 0), 3)))
    json.dump(rows, open(out, "w"), ensure_ascii=False, indent=0)
    for k in ("cyr", "mixed", "none"):
        v = [r for r in rows if r["kind"] == k]
        en = [r for r in v if r["en"] > r["ru"]]
        unsure = [r for r in v if max(r["en"], r["ru"]) < 0.6]
        print(f"{k}: sampled {len(v)}, audio English {len(en)} ({100 * len(en) / max(1, len(v)):.1f}%), unsure {len(unsure)}")
        for p in ("I", "II", "III"):
            vp = [r for r in v if r["id"].split("_")[0] == p]
            ep = [r for r in vp if r["en"] > r["ru"]]
            print(f"   part {p}: {len(ep)}/{len(vp)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 20)
