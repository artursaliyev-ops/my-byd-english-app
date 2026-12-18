"""Reads English lines aloud with Kokoro. Runs inside Kokoro's own environment (tools/out/kokoro_venv).

Usage: kokoro_venv/bin/python kokoro_say.py < jobs.json      jobs: [{"text", "path", "voice", "speed"}, ...]
"""
import json
import os
import sys

import numpy as np
import soundfile as sf
from kokoro import KPipeline

pipes = {}
for job in json.load(sys.stdin):
    lang = job["voice"][0]
    p = pipes.get(lang) or pipes.setdefault(lang, KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M"))
    audio = np.concatenate([np.asarray(a) for _, _, a in p(job["text"], voice=job["voice"], speed=job.get("speed", 1.0))])
    tmp = job["path"] + ".tmp.wav"
    sf.write(tmp, audio, 24000)
    os.replace(tmp, job["path"])
