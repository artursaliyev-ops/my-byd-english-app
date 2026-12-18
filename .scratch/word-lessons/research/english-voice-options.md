# English voice options for Word lessons

Researched 2026-12-18 from model cards, official repos, PyPI metadata and licences. Each claim carries its source. "Unconfirmed" means I found no primary source for it. "My inference" means it is my reading, not a documented fact. Nothing was installed or run except listing the Mac's built-in voices (`say -v '?'`) and the Python versions on disk.

What the voice has to do: say one English word slowly and clearly (twice), then short everyday sentences (5 to 10 words), next to the Uzbek Piper Narrator (`uz_UZ-cv30fd02-medium`, 22,050 Hz). Volume is tiny: about 10 to 25 words and 30 to 75 sentences per Word lesson, so a few thousand characters. Speed and price barely matter; the ear decides.

## Summary

- **Two free local options fit well: Kokoro-82M and Piper's English voices.** Both are small, run offline, and have a real speed knob, so one word can be said slower without a pitch change.
- **Kokoro sounds better on paper but is weak on short input.** Its own voice notes say utterances under about 10 to 20 tokens "tend to degrade"; a lone word is that short. Its best voice is female (`af_heart`, grade A); its best male voices are only C+.
- **Piper fits with zero new setup.** It already runs in `tools/out/piper_venv` (piper-tts 1.9.1, Python 3.9). An English voice is just another `.onnx` file next to the Uzbek one, and `voice.py` already takes the model path.
- **Kokoro needs a new Python.** Every Kokoro package needs Python 3.10 or later; the Mac has only Python 3.9.6 (`tools/.venv` and `piper_venv` are both 3.9.6). It would need its own venv on a newer Python (for example from Homebrew), as Piper has its own.
- **Licences of the audio are fine for personal use, murky for anything public.** Kokoro's weights are Apache-2.0. Piper voices carry their dataset's licence, and many good English ones are non-commercial or research-only; `en_GB-cori-high` is public domain.
- **Paid fallback, briefly:** Azure Speech about 15 USD per million characters, ElevenLabs about 80 USD per million (0.08 USD per 1,000); a whole Word lesson is a few cents either way.

## Comparison

| Option | Quality (documented) | Voices (M/F) | Speed control | Lone word vs sentence | Sample rate | Fit with `tools/` | Licence of model / audio |
|---|---|---|---|---|---|---|---|
| Kokoro-82M v1.0 (`kokoro` PyTorch, or `kokoro-onnx`) | Author grades per voice; `af_heart` A, `af_bella` A-, `bf_emma` B-, `af_nicole` B- | US: 11 F, 9 M. UK: 4 F, 4 M. Best male: `am_michael`, `am_fenrir`, `am_puck` (C+) | `speed` argument per call (range not documented) | Short input under about 10 to 20 tokens "tend to degrade"; author suggests bundling short utterances | 24 kHz | Needs Python 3.10+ (none on the Mac); own venv; espeak-ng optional (out-of-dictionary fallback) | Apache-2.0 weights, trained on permissive or non-copyrighted audio |
| Piper English voices (piper-tts, VITS) | Quality tiers x_low / low / medium / high; no per-voice grade | en_US 29 voices, en_GB 11 (several multi-speaker) | `length_scale` (above 1 is slower, usual 0.5 to 2.0) | Not documented; phonemes from espeak-ng, so a lone word is pronounced by rule (my inference) | 22,050 Hz (medium and high) | Already installed: same `piper_venv`, same `voice.py`, just a new `.onnx` | Engine GPL-3.0; each voice has its dataset's licence (see below) |
| macOS `say` (built-in voices) | Not graded; compact system voices | Samantha, Daniel, Kathy, Fred, Ralph, Eddy, Flo, Reed and others | `-r` words per minute | Not documented | Unconfirmed | Already on the Mac, nothing to install | Older public macOS licences: personal, non-commercial use only |
| Chatterbox (Resemble AI), Turbo 350M English | Not graded | Voice cloning from a reference clip; no built-in list | No speed parameter; pace only indirectly via `cfg_weight` / `exaggeration` | Not documented | Read from `model.sr` at runtime | Python 3.10+, PyTorch, many pinned deps | MIT; every file carries an imperceptible Perth watermark |
| Kitten TTS 2 | Not graded | 115 voices, genders not listed on the repo page | Not mentioned | Not documented | 24 kHz | Python 3.10+ | Code Apache-2.0; models under a separate "Stellon Labs Community License" |
| Qwen3-TTS (0.6B / 1.7B CustomVoice) | Not graded | Preset timbres (9 on the 0.6B card), style by text instruction | No speaking-rate parameter found | Not documented | Unconfirmed | Python 3.10+, PyTorch or `mlx-audio` (3.11+) | Apache-2.0 |

Not shortlisted: Chatterbox, Kitten TTS and Qwen3-TTS have no plain speed knob, which a slowly-said word needs, and are larger or newer generative models whose output can vary from run to run (my inference). They are runnable through `mlx-audio` on Apple silicon if a later listening test wants more choice.

## Details and sources

### Kokoro-82M

- 82 million parameters; StyleTTS 2 + ISTFTNet; v1.0 released 2025-01-27, 8 languages, 54 voices; Apache-2.0 weights; "trained exclusively on permissive/non-copyrighted audio data and IPA phoneme labels"; usage example saves audio at 24000 Hz. Source: https://huggingface.co/hexgrad/Kokoro-82M
- Voice grades and genders (American English: `af_heart` F A, `af_bella` F A-, `af_nicole` F B-, `am_michael` M C+, `am_fenrir` M C+, `am_puck` M C+, `am_adam` M F+; British: `bf_emma` F B-, `bm_george` M C, `bm_fable` M C, `bm_daniel` M D). Same page: voices are most reliable at about 100 to 200 tokens; under about 10 to 20 tokens output "tend[s] to degrade"; over 400 tokens it may come out rushed; the suggested fix for short text is to bundle utterances. Source: https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
- Python package `kokoro` 0.9.4 (2025-04-05): `requires_python <3.13,>=3.10`; depends on torch, transformers, `misaki[en]`; Apache-2.0. Source: https://pypi.org/pypi/kokoro/json
- Official repo: `speed` is passed to the pipeline call (examples use `speed=1`, no range stated); `lang_code` `'a'` American, `'b'` British; espeak-ng is used for "English OOD fallback"; on Apple silicon set `PYTORCH_ENABLE_MPS_FALLBACK=1` for GPU. Source: https://github.com/hexgrad/kokoro
- `kokoro-onnx` 0.6.1 (2026-08-19): `requires_python <3.14,>=3.10`; depends on onnxruntime >= 1.20.1, phonemizer, `espeakng-loader` (bundles espeak-ng, so no system install; my inference from the name); MIT wrapper around the Apache-2.0 model. Sources: https://pypi.org/pypi/kokoro-onnx/json, https://github.com/thewh1teagle/kokoro-onnx
- Speed on the Mac: the kokoro-onnx README claims "near real-time on macOS M1", with no numbers. Not measured on the M4 Max. At a few thousand characters per Word lesson, speed is not a concern.
- Lone word: the documented short-input weakness is the main risk. A workaround to test by ear: synthesise the word inside a short carrier ("The word is: apple.") and cut out the word, or say the word twice in one call ("apple... apple") as the lesson needs it twice anyway. Neither is documented by the author; both are my suggestions.

### Piper English voices

- Engine: `piper-tts` 1.9.2 (2026-12-15), `requires_python >=3.9`, GPL-3.0-or-later, core deps onnxruntime and pathvalidate only. The repo moved to OHF-Voice/piper1-gpl and embeds espeak-ng for phonemes. Sources: https://pypi.org/pypi/piper-tts/json, https://github.com/OHF-Voice/piper1-gpl
- Speed: `SynthesisConfig(length_scale=...)`; above 1 slows speech, usual range 0.5 to 2.0; also `noise_scale`, `noise_w_scale` (steadier rhythm), `speaker_id`, `volume`; passed as `voice.synthesize_wav(text, wav_file, syn_config=...)`. Source: https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/main/docs/API_PYTHON.md
- Available English voices: en_US 29 (high quality: `lessac-high`, `libritts-high` 904 speakers, `ljspeech-high`, `ryan-high`; many medium, including `hfc_female`, `hfc_male`, `joe`, `john`, `kristin`, `norman`, `bryce`, `amy`), en_GB 11 (high: `cori-high`; medium: `alan`, `alba`, `jenny_dioco`, `northern_english_male`, `vctk` 109 speakers, and others). Source: https://huggingface.co/rhasspy/piper-voices/blob/main/voices.json
- Licences of the voices checked (all 22,050 Hz):
  - `en_US-ryan-high` (male): RyanSpeech, CC BY-NC-SA 4.0. Source: https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/ryan/high/MODEL_CARD
  - `en_US-lessac-high` (female): Lessac Blizzard 2013, research-only licence that excludes commercial use. Sources: https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/lessac/high/MODEL_CARD, https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html
  - `en_US-hfc_female-medium`, `en_US-hfc_male-medium`: Hi-Fi Captain, CC BY-NC-SA 4.0. Sources: https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/hfc_female/medium/MODEL_CARD, https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/hfc_male/medium/MODEL_CARD
  - `en_GB-cori-high` (female): about 24 hours from LibriVox, public domain, trained from scratch. Source: https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_GB/cori/high/MODEL_CARD
- Piper's own guidance: "The Piper project grants no license over voice models"; whether audio from a model trained on a dataset is bound by that dataset's licence is "unsettled". Source: https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/main/docs/COMMERCIAL_USE.md. For one person's own lessons in his own car this does not bite (my inference); it would matter only if Word lessons were ever shared or sold.
- Fit: `tools/uzbek/voice.py` loads any Piper model given as `argv[1]`, so an English voice needs only the `.onnx` + `.onnx.json` in `tools/out/piper_voices/` and a `length_scale` option for the slow word (a small change). The Uzbek prototype took 62 to 81 s per full lesson while reloading the model for every line (`.scratch/uzbek-lessons/spec.md`).
- Lone word: not documented. Piper (VITS) has no documented minimum length; whether a single word sounds clipped or rushed at the end must be heard.

### macOS built-in voices (`say`)

- Present on this Mac (from `say -v '?'`): en_US Samantha, Kathy, Fred, Ralph, Albert, Junior and the Eddy / Flo / Reed / Rocko / Sandy / Shelley / Grandma / Grandpa family; en_GB Daniel plus the same family. Zero setup.
- Licence: public macOS licences let you use the "System Voices" "to create your own original content and projects for your personal, non-commercial use" and bar public sharing or commercial use. Source: https://www.apple.com/legal/sla/docs/macOS1012TouchID.pdf (macOS Sierra; the licence on this Mac is a pre-release seed licence that does not repeat the clause, so the current wording is unconfirmed).
- Not shortlisted: the bundled compact voices are older-generation synthesis (my inference); useful only as a placeholder, as it was for the Uzbek assembly prototype.

### Other current open models

- Chatterbox 0.1.7 (2026-03-26): MIT; Turbo 350M English-only; no dedicated speed parameter (pace via `cfg_weight` and `exaggeration`); every output carries a Perth watermark; Python 3.10+, torch 2.6. Source: https://pypi.org/pypi/chatterbox-tts/json
- Kitten TTS 2: code Apache-2.0, models under a separate Stellon Labs Community License; 24 kHz; 115 voices; Python 3.10+; no speed control mentioned. Source: https://github.com/KittenML/KittenTTS
- Qwen3-TTS: Apache-2.0; CustomVoice models with preset timbres and text-instruction style; no speaking-rate parameter found. Sources: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice, https://github.com/QwenLM/Qwen3-TTS
- `mlx-audio` 0.6.12 (MIT, Python 3.11+, mlx >= 0.32.4) runs Kokoro, Kitten, Qwen3-TTS, Chatterbox, Dia, CSM and others natively on Apple silicon. It cannot go into `tools/.venv` as is (Python 3.9, mlx 0.29.3). Source: https://pypi.org/pypi/mlx-audio/json

### Paid fallbacks (brief)

- Azure Speech neural voices: 15 USD per million characters, 0.5M free per month, SSML `prosody rate` 0.5x to 2x, 48 kHz. Sources (from the Uzbek research): https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits, https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice
- ElevenLabs: 0.08 USD per 1,000 characters (80 USD per million) on v3 / Multilingual v2, 0.04 on Flash / v4 Turbo; `voice_settings.speed`. Source: https://elevenlabs.io/pricing/api

## Environment facts (checked on the dev machine)

- `tools/.venv/bin/python` and `tools/out/piper_venv/bin/python` are both Python 3.9.6; no `python3.10` to `python3.13`, no `uv`, no system `espeak-ng`; Homebrew is present.
- `tools/.venv` holds mlx 0.29.3 and mlx-whisper (transcription), not a TTS engine.
- So: Piper English needs nothing new; Kokoro, Chatterbox, Kitten, Qwen3-TTS and mlx-audio all need a newer Python in a separate venv.

## Shortlist to try by ear

1. **Kokoro-82M**: `af_heart` (F, grade A) and `am_michael` or `am_fenrir` (M, C+), maybe `bf_emma` (UK F). Best documented quality; test hard on the lone word (plain, and the "word... word" / carrier tricks). Needs a Python 3.10+ venv.
2. **Piper English**: `en_US-ryan-high` (M) and `en_GB-cori-high` (F, public domain), with `length_scale` about 1.3 to 1.5 for the slow word. Same engine and venv as the Uzbek Narrator, so the cheapest to wire in.
3. Paid only if both fail by ear: Azure Speech (about 15 USD per million characters, SSML rate control), or ElevenLabs (about 80 USD per million).

## Unconfirmed

- Real speed of Kokoro and Piper English on the M4 Max (not run).
- Kokoro's `speed` range, and whether `speed` below 1 keeps a lone word clean.
- How either model sounds on a single word; only Kokoro documents a short-input weakness.
- The current macOS licence wording for system voices.
