"""Reads Uzbek lines aloud with Piper. Runs inside Piper's own environment (tools/out/piper_venv).

Usage: piper_venv/bin/python voice.py MODEL.onnx < jobs.json      jobs: [{"text", "path"}, ...]
"""
import json
import os
import sys
import wave

from piper_tts import PiperVoice

voice = PiperVoice.load(sys.argv[1])
for job in json.load(sys.stdin):
    tmp = job["path"] + ".tmp"
    with wave.open(tmp, "wb") as f:
        voice.synthesize_wav(job["text"], f)
    os.replace(tmp, job["path"])
