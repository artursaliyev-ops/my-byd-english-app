"""Record the owner's voice for the talk partner test set, one WAV per line (16 kHz mono).

Usage: .venv/bin/python -I record.py        (records all missing lines)
       .venv/bin/python -I record.py 3      (re-records line 3)
Press Enter to start, say the line, press Enter to stop.
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from cases import CASES  # noqa: E402

OUT = pathlib.Path(__file__).parent / "voice"
OUT.mkdir(exist_ok=True)


def record(i, line):
    raw = OUT / f"case_{i:02d}.raw.wav"
    wav = OUT / f"case_{i:02d}.wav"
    input(f"\n[{i}] Say: «{line}»\n    Enter to start...")
    p = subprocess.Popen(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "avfoundation",
         "-i", ":0", "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(raw)],
        stdin=subprocess.PIPE,
    )
    input("    Recording... Enter to stop.")
    p.communicate(b"q")
    # Trim silence at both ends, so timing starts where the app's VAD would close the Turn.
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw), "-af",
         "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
         "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
         "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(wav)],
        check=True,
    )
    raw.unlink()
    subprocess.run(["afplay", str(wav)])
    if input("    Keep it? [Y/n] ").strip().lower() == "n":
        record(i, line)


only = int(sys.argv[1]) if len(sys.argv) > 1 else None
for i, (line, _) in enumerate(CASES, 1):
    if only is not None and i != only:
        continue
    if only is None and (OUT / f"case_{i:02d}.wav").exists():
        continue
    record(i, line)
print("\nDone:", sorted(p.name for p in OUT.glob("case_*.wav")))
