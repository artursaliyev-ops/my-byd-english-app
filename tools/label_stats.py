"""Count language-label errors in transcripts/*.json (uzbek-lessons ticket 03).

`lang` records which Whisper pass produced a segment, not the language spoken.
This classifies every segment by its letters instead:
  cyr    only Cyrillic letters     -> Russian narrator
  lat    only Latin letters        -> English
  mixed  both                      -> a Russian sentence quoting English, or two
                                      utterances merged into one segment
  none   no letters (digits, punctuation)

Usage: python3 tools/label_stats.py [TRANSCRIPTS_DIR] > tools/out/label_stats.json
"""
import collections, glob, json, re, sys

CYR = re.compile(r"[А-Яа-яЁё]")
LAT = re.compile(r"[A-Za-z]")
WORD = re.compile(r"[A-Za-zА-Яа-яЁё']+")


def script(text):
    c, l = bool(CYR.search(text)), bool(LAT.search(text))
    return "mixed" if c and l else "cyr" if c else "lat" if l else "none"


def mixed_kind(text):
    """quote: Latin words sit inside a Cyrillic sentence. merged: the segment
    switches script once (e.g. 'Listen. Слушайте.'), so it holds two utterances."""
    kinds = ["c" if CYR.search(w) else "l" for w in WORD.findall(text)]
    switches = sum(a != b for a, b in zip(kinds, kinds[1:]))
    if switches == 1:
        return "merged_lat_first" if kinds[0] == "l" else "merged_cyr_first"
    return "quote"


def main(folder):
    counts = collections.Counter()          # (lang, script) -> segments
    chars = collections.Counter()
    secs = collections.Counter()
    kinds = collections.Counter()
    per_lesson = {}
    examples = collections.defaultdict(list)
    top = collections.defaultdict(collections.Counter)
    for path in sorted(glob.glob(f"{folder}/*.json")):
        d = json.load(open(path))
        row = collections.Counter()
        for s in d["segments"]:
            key = (s.get("lang"), script(s["text"]))
            counts[key] += 1
            chars[key] += len(s["text"])
            secs[key] += s["end"] - s["start"]
            row["/".join(key)] += 1
            top[key][s["text"]] += 1
            if key[1] == "mixed":
                k = mixed_kind(s["text"])
                kinds[(key[0], k)] += 1
                if len(examples[k]) < 15:
                    examples[k].append(f'{d["id"]} {s["start"]}: {s["text"]}')
        per_lesson[d["id"]] = dict(row)
    out = dict(
        segments={"/".join(k): v for k, v in sorted(counts.items())},
        chars={"/".join(k): v for k, v in sorted(chars.items())},
        hours={"/".join(k): round(v / 3600, 2) for k, v in sorted(secs.items())},
        mixed_kinds={"/".join(k): v for k, v in sorted(kinds.items())},
        top_texts={"/".join(k): c.most_common(12) for k, c in sorted(top.items())},
        mixed_examples=examples,
        per_lesson=per_lesson,
    )
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "transcripts")
