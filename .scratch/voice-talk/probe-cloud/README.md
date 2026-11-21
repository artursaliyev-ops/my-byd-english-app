# Cloud Turn probe (throwaway, never merge)

For the wayfinder ticket "Measure a cloud Turn on the car over the hotspot". Plays the talk partner
test set into a Gemini Live session as one Talk and logs per Turn: activityEnd → first answer audio,
what the model heard, what Anna said, bytes up/down.

- `cases.py`: the prompt and the 10 cases (same as the offline probe on `probe/talk-turn`).
- `record.py`: records the owner's voice, one trimmed 16 kHz WAV per case (not run yet).
- `live_turns.py <model> [label] [--voices voice|voice_tts]`: runs one Talk. Key from `android/local.properties`.
- `results/tts-*.json`: runs on the Mac (home Wi-Fi) with macOS `say` voices, 2026-11-21.

Setup lives outside the repo in `~/talk-probe/cloud/` (Python 3.12 venv, google-genai 3.6.1).
