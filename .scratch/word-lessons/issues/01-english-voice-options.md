# Find the free English voices worth trying
Type: research
Status: resolved
Blocked by: 

## Question

AFK. Which free, local text-to-speech models on an Apple M4 Max speak English well enough for a Word lesson: a single word said slowly and clearly, then short everyday sentences, next to the existing Uzbek Piper Narrator? From primary sources (model cards, repos, licences), compare candidates such as Piper English voices, Kokoro, and any other current open model: voice quality, male/female voices, speed control (can one word be said slower), how they handle a lone word versus a sentence, sample rate, speed on the Mac, licence for the generated audio, and how easily each fits `tools/.venv`. Note one or two paid fallbacks only briefly (price per million characters). End with a shortlist of two or three to try by ear.

## Answer

Two free local models fit: Kokoro-82M (Apache-2.0, 24 kHz, `speed` per call) and Piper's English voices (22,050 Hz, `length_scale` to slow a word). Kokoro has the better documented quality but its author warns that very short input (under about 10 to 20 tokens, so a lone word) "tend[s] to degrade", its male voices grade only C+, and it needs Python 3.10+ (the Mac has only 3.9.6, so a new venv). Piper needs nothing new: same `piper_venv` and `voice.py` as the Uzbek Narrator, just another `.onnx`; licences vary per voice (`en_GB-cori-high` is public domain, `ryan-high` is CC BY-NC-SA), which is fine for personal use. Chatterbox, Kitten TTS and Qwen3-TTS lack a plain speed control; macOS `say` is a placeholder only.

Shortlist to try by ear:
1. Kokoro `af_heart` (F) and `am_michael` / `am_fenrir` (M), testing the lone word plainly and as "word... word".
2. Piper `en_US-ryan-high` (M) and `en_GB-cori-high` (F), `length_scale` about 1.3 to 1.5 for the slow word.

Paid fallback: Azure Speech about 15 USD per million characters (ElevenLabs about 80 USD); a Word lesson is a few cents.

Full comparison and sources: [research/english-voice-options.md](../research/english-voice-options.md)
