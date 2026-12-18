"""Reads Uzbek lines aloud with Piper. Runs inside Piper's own environment (tools/out/piper_venv).

Usage: piper_venv/bin/python piper_say.py < jobs.json      jobs: [{"text", "path", "model", "length_scale"}, ...]
"""
import json
import os
import sys
import wave

from piper_tts import PiperVoice, SynthesisConfig

voices = {}
for job in json.load(sys.stdin):
    v = voices.get(job["model"]) or voices.setdefault(job["model"], PiperVoice.load(job["model"]))
    tmp = job["path"] + ".tmp"
    with wave.open(tmp, "wb") as f:
        v.synthesize_wav(job["text"], f, syn_config=SynthesisConfig(length_scale=job.get("length_scale", 1.0)))
    os.replace(tmp, job["path"])
