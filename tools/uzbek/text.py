"""What a transcript line's text says about its language. Pure functions."""
from __future__ import annotations

import re

CYR, LAT = re.compile(r"[А-Яа-яЁё]"), re.compile(r"[A-Za-z]")
# Phrases Whisper invents over music or silence, and the pirate site's jingle.
INVENTED = re.compile(r"(?i)продолжение следует|субтитр|редактор|new thinking allowed|spyenglish|игорь серов|dimatorzok")
ODD = re.compile(r"[^\x00-\x7fА-Яа-яЁё«»—–…’“”‘№°éñ]")
LOOP = re.compile(r"(?i)\b(\w+)\W+(\1\W+){2,}\1\b")
COMMAND = re.compile(r"(?i)^\W*(now|say|ask|answer|try|tell|how|listen|and|again|he|she|they|you|your|here|what|"
                     r"repeat|do|i|we)\b")


def script(t: str) -> str:
    c, l = bool(CYR.search(t)), bool(LAT.search(t))
    return "mixed" if c and l else "ru" if c else "en" if l else "none"


def junk(t: str) -> bool:
    return not t or bool(INVENTED.search(t) or ODD.search(t))


def quotes(t: str) -> bool:
    """A Russian sentence that only quotes a few English words, at whichever end."""
    if script(t) != "mixed":
        return False
    w = t.split()
    c = [i for i, x in enumerate(w) if script(x) in ("ru", "mixed")]
    head, tail = c[0], len(w) - 1 - c[-1]
    if head and (head > 2 or COMMAND.match(t) or re.search(r"[.?!,]$", w[head - 1])):
        return False
    return tail <= 3 and not (tail and re.search(r"[.?!]$", w[c[-1]]))


def split_command(t: str) -> tuple[str, str] | None:
    """"Say, на шоссе." -> ("Say,", "на шоссе."); None if the text does not switch exactly once."""
    w = t.split()
    at = next((i for i, x in enumerate(w) if script(x) == "ru"), 0)
    if not at or any(script(x) == "en" for x in w[at:]):
        return None
    return " ".join(w[:at]), " ".join(w[at:])
