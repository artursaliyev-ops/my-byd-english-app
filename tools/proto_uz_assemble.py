"""PROTOTYPE (uzbek-lessons trial lesson): build an Uzbek lesson from a repaired
transcript, a translation and a voice.

English stretches and silences are copied from the original; each Russian
stretch is cut out at the quietest point near Whisper's edge and replaced by the
Uzbek recording, loudness-matched. Writes the mp3 and a retimed transcript.

Usage: tools/.venv/bin/python tools/proto_uz_assemble.py LESSON_ID VOICE
  VOICE: piper:<model name> | say:<macOS voice> (placeholder, not Uzbek) | dir:<folder of <index>.wav>
"""
import glob, hashlib, json, os, subprocess, sys, time

import numpy as np

SR = 22050
OUT = "tools/out/uz_trial"


def ff_read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def quietest(audio, t, lo, hi):
    """Sample index of the quietest 20 ms window with its centre in [lo, hi] seconds."""
    lo, hi = max(0.0, lo), min(len(audio) / SR, hi)
    if hi <= lo:
        return int(t * SR)
    w = int(0.02 * SR)
    best, at = None, int(t * SR)
    for c in range(int(lo * SR), int(hi * SR), w // 2):
        e = rms(audio[max(0, c - w // 2):c + w // 2]) + 0.002 * abs(c / SR - t)  # prefer the nearer of equals
        if best is None or e < best:
            best, at = e, c
    return at


FR = int(0.02 * SR)      # 20 ms frames
HUSH = 8                 # 160 ms below the threshold = speech really stopped
REACH = 1.0              # Whisper's edges are off by up to this much


def quiet_frames(audio):
    """Per 20 ms frame: is it below this lesson's own speech threshold?"""
    e = np.sqrt((audio[:len(audio) // FR * FR].reshape(-1, FR) ** 2).mean(1))
    db = 20 * np.log10(e + 1e-6)
    return db < max(np.percentile(db, 20) + 6, np.percentile(db, 95) - 35)


def speech_stop(quiet, t, limit):
    """First moment at or after t where speech stops for HUSH frames, or None before limit."""
    for k in range(int(t * SR / FR), min(int(limit * SR / FR), len(quiet) - HUSH)):
        if quiet[k:k + HUSH].all():
            return (k + 2) * FR
    return None


def speech_onset(quiet, t, limit):
    """Last moment at or before t preceded by HUSH quiet frames, or None after limit."""
    for k in range(int(t * SR / FR), max(int(limit * SR / FR), HUSH), -1):
        if quiet[k - HUSH:k].all():
            return (k - 2) * FR
    return None


def trim(x, thr=0.01):
    idx = np.where(np.abs(x) > thr * max(1e-9, np.abs(x).max()) * 3)[0]
    return x[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.05 * SR)] if len(idx) else x


def fade(x, n=int(0.02 * SR)):
    x = x.copy()
    n = min(n, len(x) // 2)
    if n:
        x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


def synth(voice, idx, text):
    kind, name = voice.split(":", 1)
    if kind == "dir":
        return ff_read(f"{name}/{idx}.wav")
    cache = f"{OUT}/clips_{name}"
    os.makedirs(cache, exist_ok=True)
    plain = text.replace("ʻ", "'").replace("ʼ", "'").replace("«", "").replace("»", "")
    f = f"{cache}/{hashlib.sha1(text.encode()).hexdigest()[:12]}.{'wav' if kind == 'piper' else 'aiff'}"
    if not os.path.exists(f):
        if kind == "piper":     # piper:<model name>, model in tools/out/piper_voices, Piper in its own venv
            subprocess.run(["tools/out/piper_venv/bin/python", "-m", "piper", "-m",
                            f"tools/out/piper_voices/{name}.onnx", "-f", f],
                           input=plain.encode(), check=True, capture_output=True)
        else:
            subprocess.run(["say", "-v", name, "-o", f, plain], check=True)
    return ff_read(f)


def main(lid, voice):
    t0 = time.time()
    part, num = lid.split("_")
    audio = ff_read(glob.glob(f"sources/*/*/Pimsleur_{part}_{num}.mp3")[0])
    d = json.load(open(f"{OUT}/{lid}.repaired.json"))
    ns = {}
    exec(open(f"{OUT}/{lid}.uz_claude.py").read(), ns)
    uz, S = ns["UZ"], d["segments"]
    t_load = time.time()

    clips = {i: trim(synth(voice, i, t)) for i, t in uz.items()}
    t_voice = time.time()

    quiet = quiet_frames(audio)
    cut = d.get("cut_start", 0.0)              # the pirate site's jingle in parts II and III
    out, segs, long_lines, pos = [], [], [], int(cut * SR)     # pos: samples of the original consumed
    written = 0
    for i, s in enumerate(S):
        if i not in uz:
            continue
        prev_end = S[i - 1]["end"] if i else 0.0
        next_start = S[i + 1]["start"] if i + 1 < len(S) else len(audio) / SR
        # Whisper may start a Russian line inside the English word or the pause before it: step past those.
        ks, ke = int(s["start"] * SR / FR), int(s["end"] * SR / FR)
        if i and i - 1 not in uz and not quiet[ks]:
            k0 = ks
            while k0 > 0 and not quiet[k0 - HUSH:k0].all():
                k0 -= 1
            k1 = ks
            while k1 < ke and not quiet[k1:k1 + 25].all():
                k1 += 1
            if k0 * FR / SR < prev_end and k1 - ks < 30 and k1 < ke:
                print(f"  line {i}: start {s['start']} was inside the English before it")
                ks = k1
        while ks < ke and quiet[ks]:
            ks += 1
        while ke > ks and quiet[min(ke, len(quiet)) - 1]:
            ke -= 1
        if ks < ke:
            s["start"], s["end"] = max(s["start"], (ks - 2) * FR / SR), min(s["end"], (ke + 3) * FR / SR)
        a = quietest(audio, s["start"], max(prev_end, s["start"] - 0.25), s["start"] + 0.1)
        b = quietest(audio, s["end"], s["end"] - 0.1, min(next_start, s["end"] + 0.25))
        # Follow the Russian speech to where it really starts and stops.
        onset = speech_onset(quiet, s["start"], max(prev_end, s["start"] - REACH))
        if onset is not None:
            a = min(a, onset)
        next_kept = i + 1 < len(S) and i + 1 not in uz
        limit = s["end"] + REACH
        if i + 1 < len(S):
            # A kept neighbour may be marked too early; look past its start, but never eat most of it.
            limit = min(limit, next_start + (0.5 * (S[i + 1]["end"] - next_start) if next_kept else 0))
        stop = speech_stop(quiet, s["end"], limit)
        if stop is not None:
            b = max(b, stop)
        elif not next_kept and i + 1 < len(S) and next_start - s["end"] < REACH:
            b = max(b, int(next_start * SR))     # two Russian lines run together: no gap to keep
        if i and i - 1 in uz and a - pos < REACH * SR and not quiet[pos // FR:a // FR].all() and onset is None:
            a = pos
        a = max(a, pos)
        b = max(b, a)
        # A last click or breath of the narrator just after the cut goes with the line.
        end_at = (next_start if i + 1 < len(S) else len(audio) / SR) - 0.05
        k = b // FR
        while True:
            j = k
            while j < len(quiet) and quiet[j] and j - k < 20:
                j += 1
            e = j
            while e < len(quiet) and not quiet[e]:
                e += 1
            if j - k >= 20 or e - j > 15 or e * FR / SR > end_at:
                break
            k = e + 1; b = k * FR
        keep = audio[pos:a]
        out.append(keep); written += len(keep)
        clip = clips[i]
        level = rms(audio[a:b])
        if rms(clip) > 0 and level > 0:
            clip = clip * (level / rms(clip))
        clip = fade(np.clip(clip, -1, 1))
        s["_new"] = (written / SR, (written + len(clip)) / SR)
        s["_cut"] = (a, b)
        if len(clip) > 1.5 * (b - a) and len(clip) - (b - a) > SR:
            long_lines.append(dict(index=i, ru=s["text"], uz=uz[i], ru_s=round((b - a) / SR, 2), uz_s=round(len(clip) / SR, 2)))
        out.append(clip); written += len(clip)
        pos = b
    out.append(audio[pos:])

    # Retime: a kept segment shifts by the growth of everything replaced before it.
    shift, cuts = -cut, []
    for i, s in enumerate(S):
        if "_new" in s:
            a, b = s["_cut"]
            segs.append(dict(start=round(s["_new"][0], 2), end=round(s["_new"][1], 2), text=uz[i], lang="uz",
                             src_text=s["text"], src_start=s["start"], src_end=s["end"],
                             src_cut=[round(a / SR, 2), round(b / SR, 2)]))
            shift = s["_new"][1] - b / SR
        else:
            floor = segs[-1]["end"] if segs and segs[-1]["lang"] == "uz" else 0.0   # Whisper marked it too early
            segs.append(dict(start=max(floor, round(s["start"] + shift, 2)), end=round(s["end"] + shift, 2), text=s["text"], lang=s["lang"]))
    full = np.concatenate(out)
    tag = voice.split(":", 1)[1].split("/")[-1]
    mp3 = f"{OUT}/Pimsleur_{part}_{num}.uz.{tag}.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "libmp3lame", "-b:a", "64k", mp3], input=full.astype(np.float32).tobytes(), check=True)
    json.dump(dict(id=lid, source=os.path.basename(mp3), duration=round(len(full) / SR, 2), voice=voice, segments=segs),
              open(f"{OUT}/{lid}.uz.{tag}.json", "w"), ensure_ascii=False, indent=1)
    json.dump(long_lines, open(f"{OUT}/{lid}.long_lines.{tag}.json", "w"), ensure_ascii=False, indent=1)
    ru_s = sum((s["_cut"][1] - s["_cut"][0]) / SR for s in S if "_new" in s)
    uz_s = sum(len(c) / SR for c in clips.values())
    print(f"original {len(audio)/SR:.0f}s -> uzbek {len(full)/SR:.0f}s | russian speech {ru_s:.0f}s -> uzbek {uz_s:.0f}s | "
          f"long lines {len(long_lines)} | load {t_load-t0:.1f}s voice {t_voice-t_load:.1f}s assemble+encode {time.time()-t_voice:.1f}s")
    print(mp3)


main(sys.argv[1], sys.argv[2])
