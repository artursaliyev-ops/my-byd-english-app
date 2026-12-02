"""Play the talk partner test set (the owner's recorded voice) into a Gemini Live session, as one Talk.

The head unit's VAD decides the end of speech, so automatic activity detection is off and each
recorded line is wrapped in activityStart / activityEnd, streamed in real time in 100 ms chunks.
Timing per Turn starts at activityEnd (the app would add the silence window, 1.0-1.5 s, on top).

Usage: .venv/bin/python -I live_turns.py <model> [label] [--voice Aoede] [--no-think]
Key: GEMINI_API_KEY in the repo's android/local.properties (never printed).
"""
import argparse
import asyncio
import json
import pathlib
import re
import sys
import time
import wave

from google import genai
from google.genai import types

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from cases import CASES, SYSTEM  # noqa: E402

REPO = pathlib.Path.home() / "Documents/Apps/my-byd-english-app"
IN_RATE, OUT_RATE, CHUNK_MS = 16000, 24000, 100


def api_key():
    for line in (REPO / "android/local.properties").read_text().splitlines():
        if line.strip().startswith("GEMINI_API_KEY"):
            return line.split("=", 1)[1].strip()
    sys.exit("GEMINI_API_KEY is missing from android/local.properties")


def pcm(path):
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (IN_RATE, 1, 2), path
        return w.readframes(w.getnframes())


def save(path, data):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(OUT_RATE)
        w.writeframes(data)


async def turn(session, stats, audio=None, text=None, wrap_text=False):
    """Send one learner Turn, collect Anna's reply. Returns a timing/transcript record."""
    # Text goes outside activityStart/End: 3.1 Live rejects text inside a manual activity (1007).
    if audio is not None:
        await session.send_realtime_input(activity_start=types.ActivityStart())
        step = IN_RATE * 2 * CHUNK_MS // 1000
        for i in range(0, len(audio), step):
            chunk = audio[i:i + step]
            await session.send_realtime_input(audio=types.Blob(data=chunk, mime_type=f"audio/pcm;rate={IN_RATE}"))
            stats["up"] += len(chunk) * 4 // 3 + 80  # base64 + JSON envelope
            await asyncio.sleep(CHUNK_MS / 1000)
        await session.send_realtime_input(activity_end=types.ActivityEnd())
    if text is not None:
        # 3.1 answers bare realtime text (and rejects text inside a manual activity, 1007).
        # 2.5 native audio ignores bare text and, after text inside an activity, rejects audio (1007),
        # so its opening goes as client content instead.
        if wrap_text:
            await session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part(text=text)]), turn_complete=True)
        else:
            await session.send_realtime_input(text=text)
    t0 = time.monotonic()

    rec = {"first_audio_s": None, "first_text_s": None, "done_s": None, "heard": "", "said": "", "usage": None}
    out = bytearray()
    async for msg in session.receive():
        now = time.monotonic() - t0
        if msg.session_resumption_update and msg.session_resumption_update.new_handle:
            stats["handle"] = True
        if msg.go_away:
            rec["go_away"] = str(msg.go_away.time_left)
        if msg.usage_metadata:
            rec["usage"] = msg.usage_metadata.total_token_count
        sc = msg.server_content
        if not sc:
            continue
        if sc.input_transcription and sc.input_transcription.text:
            rec["heard"] += sc.input_transcription.text
        if sc.output_transcription and sc.output_transcription.text:
            rec["said"] += sc.output_transcription.text
            rec["first_text_s"] = rec["first_text_s"] or round(now, 2)
        if sc.model_turn:
            for part in sc.model_turn.parts or []:
                if part.inline_data and part.inline_data.data:
                    rec["first_audio_s"] = rec["first_audio_s"] or round(now, 2)
                    out += part.inline_data.data
                    stats["down"] += len(part.inline_data.data) * 4 // 3 + 80
        if sc.turn_complete:
            rec["done_s"] = round(now, 2)
            break
    rec["reply_audio_s"] = round(len(out) / (OUT_RATE * 2), 2)
    rec["heard"], rec["said"] = rec["heard"].strip(), re.sub(r"\s+", " ", rec["said"]).strip()
    return rec, bytes(out)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("label", nargs="?")
    ap.add_argument("--voice", default="Aoede")
    ap.add_argument("--voices", default="voice", help="folder of case_NN.wav (voice_tts = macOS say, smoke test)")
    ap.add_argument("--no-think", action="store_true", help="thinking budget 0 (2.5 native audio)")
    a = ap.parse_args()
    label = a.label or a.model
    out_dir = HERE / "out" / label
    out_dir.mkdir(parents=True, exist_ok=True)

    voice_dir = HERE / a.voices
    missing = [i for i in range(1, len(CASES) + 1) if not (voice_dir / f"case_{i:02d}.wav").exists()]
    if missing:
        sys.exit(f"Missing recordings: {missing}. Run record.py first.")

    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=SYSTEM,
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=a.voice))),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)),
        context_window_compression=types.ContextWindowCompressionConfig(sliding_window=types.SlidingWindow()),
        session_resumption=types.SessionResumptionConfig(),
        thinking_config=types.ThinkingConfig(thinking_budget=0) if a.no_think else None,
    )
    # SDK 3.x defaults to API v1, where Live isn't served (HTTP 404 on the WebSocket).
    client = genai.Client(api_key=api_key(), http_options={"api_version": "v1beta"})
    stats = {"up": 0, "down": 0, "handle": False}
    results = []
    t_connect = time.monotonic()
    async with client.aio.live.connect(model=a.model, config=config) as session:
        connect_s = round(time.monotonic() - t_connect, 2)
        print(f"connected in {connect_s} s")
        rec, audio = await turn(session, stats, text="(The learner pressed Talk. Start the Talk.)",
                                 wrap_text="2.5" in a.model)
        save(out_dir / "case_00_opening.wav", audio)
        results.append({"case": 0, "line": "(opening)", "expect": "short hello + one easy question", **rec})
        print(f"[0] {rec['first_audio_s']} s  Anna: {rec['said']}")
        for i, (line, expect) in enumerate(CASES, 1):
            rec, audio = await turn(session, stats, audio=pcm(voice_dir / f"case_{i:02d}.wav"))
            save(out_dir / f"case_{i:02d}.wav", audio)
            results.append({"case": i, "line": line, "expect": expect, **rec})
            print(f"[{i}] {rec['first_audio_s']} s  heard: {rec['heard']!r}\n     Anna: {rec['said']}")
    report = {"model": a.model, "voices": a.voices, "voice": a.voice, "no_think": a.no_think, "connect_s": connect_s,
              "kb_up": stats["up"] // 1024, "kb_down": stats["down"] // 1024,
              "resumption_handle_seen": stats["handle"], "turns": results}
    (out_dir / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    firsts = sorted(r["first_audio_s"] for r in results if r["first_audio_s"])
    if firsts:
        print(f"first audio: min {firsts[0]} / median {firsts[len(firsts) // 2]} / max {firsts[-1]} s;"
              f" data {stats['up'] // 1024} KB up, {stats['down'] // 1024} KB down -> {out_dir}")


asyncio.run(main())
