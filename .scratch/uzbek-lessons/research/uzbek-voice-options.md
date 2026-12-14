# Uzbek voice options

Researched 2026-12-14 from vendors' own docs, pricing pages and model cards. Each claim carries its source. "Unconfirmed" means I could not find or read a primary source for it.

Our volume: about 600,000 characters in about 21,900 short lines (about 27 characters per line), about 15 hours of narrator speech.

## Summary

- Six options officially speak Uzbek: Azure Speech, Google Gemini TTS (through the Gemini API only), ElevenLabs (v3 and v4 models), Yandex SpeechKit, Aisha AI (an Uzbek vendor) and two free local models (Piper, Meta MMS).
- Three do not: Google Cloud Text-to-Speech's classic and Chirp 3 HD voices, OpenAI TTS (Uzbek not listed, and the speech models shut down on 2027-01-06), and ElevenLabs' older models.
- The whole job costs between nothing and about 100 USD on any of them. Price does not decide this; the ear does.
- Only Azure offers a documented male Uzbek voice alongside a female one, full SSML speed control and 48 kHz output.

## Comparison

| Option | Uzbek official? | Voices | Sample rate | Price for 600k chars | Limits | Speed / SSML | English word inside Uzbek | Licence of audio |
|---|---|---|---|---|---|---|---|---|
| Azure Speech, `uz-UZ` standard voices | Yes, "Uzbek (Latin, Uzbekistan)" | `uz-UZ-MadinaNeural` (F), `uz-UZ-SardorNeural` (M) | 24 or 48 kHz | about 9 USD (15 USD per 1M); free tier 0.5M chars per month | Paid: 30 requests/s. Free: 20 requests per 60 s. 10 min audio per request | Full SSML; `prosody rate` 0.5x to 2x; `break` | `<lang>` tag not supported on these voices; no phoneme or custom lexicon for them | Unconfirmed |
| Azure multilingual voices (`en-US-Andrew/Ava/Brian/EmmaMultilingualNeural`) | Yes, `uz-UZ` is in their auto-detected languages | 2 M, 2 F (English-native personas) | 24 or 48 kHz | Same standard rate (unconfirmed that no surcharge applies) | Same | Full SSML | Built for it: auto-detects language, `<lang>` tag at word level | Unconfirmed |
| Google Gemini TTS via Gemini API (`gemini-3.8-flash-tts`, `-flash-lite-tts`) | Yes, listed as "Northern Uzbek" | 30 voices, genders not stated on that page | 24 kHz mono 16-bit | about 12 USD until 2026-12-31, about 24 USD from 2027-01-01 (Flash); Lite about 8 / 16 USD; batch half; free tier exists | Rate limits unconfirmed | Pace by style text ("speaking slowly"), `<short pause>` / `<long pause>` tags; no SSML | Language auto-detected; mixed-language behaviour not documented | Unconfirmed |
| ElevenLabs Eleven v3 (also v4, v4 Turbo) | Yes, "Uzbek (uz)". Not in Multilingual v2, Flash v2.5, Turbo v2.5 | Any library voice; no Uzbek-native voice list confirmed | MP3 up to 44.1 kHz; PCM 44.1 kHz needs Pro plan | 48 USD at 0.08 USD per 1k chars (v3, v4); 24 USD on v4 Turbo; or Pro plan 99 USD/month (1.24M chars) | 5,000 chars per request (v3); concurrency unconfirmed | `voice_settings.speed`; no SSML documented for v3 | `language_code` can force a language; mixed text not documented | User keeps rights in output; free plan is non-commercial only |
| Yandex SpeechKit | Yes, `uz-UZ` voices | `nigora` (F), `zamira` (F), `yulduz` (F); no male | LPCM up to 48 kHz on API v1; v3 unconfirmed | API v3: about 29 USD (one billing unit per request, 21,900 requests). API v1: about 6.60 USD (11 USD per 1M), `nigora` only | 40 requests/s; v3: 250 chars per request | `speed` 0.1 to 3.0; SSML only on API v1; roles (`friendly`, `strict`, `whisper`) on v3 | Each voice is tied to one language; behaviour on English words unconfirmed | Unconfirmed |
| Aisha AI (Uzbek vendor, voicelab.uz) | Yes | One Uzbek voice, `Gulnoza`, four moods | WAV; 16 kHz on the realtime stream, unary rate not stated | 600,000 UZS (1 UZS per char; roughly 50 USD, exchange rate unconfirmed) | 1,000 chars per request with a key; rate limit not stated | `speed` 0.5 to 2.0; moods; no SSML documented | Vendor claims Uzbek text with English and Russian words is read correctly | Unconfirmed |
| Piper `uz_UZ-cv30fd02-medium` (local) | Yes, community voice | One speaker (gender not stated) | 22.05 kHz | Free, runs on the dev machine | None | Length scale (speed) in Piper; no SSML | Uzbek-only model; English words would be read with Uzbek rules (my inference) | Trained on Common Voice, CC0 |
| Meta MMS-TTS `uzb` (local) | Yes, Latin and Cyrillic checkpoints listed | One voice per checkpoint | Unconfirmed (16 kHz from memory) | Free | None | Speaking-rate parameter unconfirmed | Uzbek-only model (my inference) | CC-BY-NC 4.0: non-commercial only |
| Google Cloud TTS (Chirp 3 HD, Neural2, WaveNet, Cloud Gemini-TTS) | No | none | n/a | n/a | n/a | n/a | n/a | n/a |
| OpenAI TTS (`tts-1`, `tts-1-hd`, `gpt-4o-mini-tts`) | No, Uzbek not in the language list | 13 voices, tuned for English | 24 kHz | 9 to 18 USD if it worked | n/a | n/a | n/a | Must disclose AI voice to listeners |

## Details and sources

### Azure Speech

- The voice table has two `uz-UZ` rows, "Uzbek (Latin, Uzbekistan)": `uz-UZ-MadinaNeural` (Female) and `uz-UZ-SardorNeural`. One read of the page showed Sardor as "(Female)", a second read as Male; the name is male. Check the `Gender` field from the voices list API when trying it. Footnote 3 on both: phonemes, custom lexicon and visemes are not supported. Source: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts
- Four multilingual voices (`en-US-AndrewMultilingualNeural`, `AvaMultilingualNeural`, `BrianMultilingualNeural`, `EmmaMultilingualNeural`) list Uzbek (`uz-UZ`) among 77 auto-detected languages and 91 locales settable with `<lang xml:lang>` at sentence or word level. "Non-multilingual voices don't support the `<lang xml:lang>` element by design." Source: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-voice
- `prosody rate` accepts 0.5 to 2 times the original rate, at word or sentence level. Same source.
- Output: 8, 16, 24 and 48 kHz; "each standard voice model is available at 24kHz and high-fidelity 48kHz"; formats include `riff-48khz-16bit-mono-pcm`. Audio longer than 10 minutes per request is cut. Source: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech
- Limits: free tier 20 transactions per 60 seconds; standard tier 30 transactions per second by default. Batch synthesis takes up to 10,000 text inputs per job (standard tier only). Source: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits
- Price: the same quotas page says "the unit price of $15 per million characters". The pricing page states 0.5 million characters free per month for neural voices, but its dollar figures did not render for me. Source: https://azure.microsoft.com/en-us/pricing/details/speech/
- HD voices: "Dragon HD Omni" is described as covering 700+ voices including most earlier ones, with the name pattern `<locale>-<name>:DragonHDOmniLatestNeural`, and as the choice when a locale has no HD model yet. HD voices do not support `<prosody>`, so no SSML speed control. Whether `uz-UZ-Madina:DragonHDOmniLatestNeural` exists, and the HD price, are unconfirmed. Source: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices
- Licence terms for generated audio: unconfirmed (not looked up in the Microsoft product terms).

### Google

- Chirp 3 HD: Uzbek is not in the supported-language table. Source: https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd
- Cloud TTS voice list: no Uzbek row between Urdu and Vietnamese. Source: https://docs.cloud.google.com/text-to-speech/docs/list-voices-and-types
- Gemini-TTS through the Cloud Text-to-Speech API: Uzbek is in neither the GA nor the Preview language table; 30 voices (14 female, 16 male). Source: https://docs.cloud.google.com/text-to-speech/docs/gemini-tts
- Gemini TTS through the Gemini API: the language table lists "Northern Uzbek" for Gemini 3.8 Flash TTS and 3.8 Flash-Lite TTS; "The TTS models detect the input language automatically"; 30 voices; output WAV 24 kHz mono 16-bit; pace set by style text, pauses by `<short pause>` / `<long pause>`. Source: https://aistudio.google.com/docs/speech-generation
- Price per 1M tokens: 3.8 Flash TTS text in 0.50 USD and audio out 9.00 USD until 2026-12-31, then 1.00 and 18.00; Flash-Lite 0.50 / 6.00, then 1.00 / 12.00; batch is half; a free tier exists; audio is 25 tokens per second. Source: https://aistudio.google.com/docs/pricing
- My arithmetic: 15 hours is 54,000 seconds, 1.35M audio tokens, so about 12 USD now or 24 USD from January on Flash, plus under 1 USD of text input. This assumes the Uzbek speech runs about as long as the Russian.
- Unconfirmed: rate limits, per-request input limit on the Gemini API, licence terms for the audio, and whether a voice stays consistent across 21,900 separate requests (the model is generative, so tone can drift between calls).

### ElevenLabs

- Eleven v3 lists "Uzbek (uz)" among 70+ languages; the v4 and v4 Turbo family (90+ languages) also lists it. Multilingual v2 (29 languages), Flash v2.5 and Turbo v2.5 do not. v3 takes 5,000 characters per request. Source: https://elevenlabs.io/docs/overview/models
- API price: v3, v4 and Multilingual v2 at 0.08 USD per 1,000 characters; v4 Turbo and Flash at 0.04 USD. Plans: Creator 22 USD/month (275,000 characters), Pro 99 USD/month (1,238,000). Source: https://elevenlabs.io/pricing/api. Whether the per-character rate can be bought without a plan is unconfirmed.
- Request options: `language_code` forces a language; `voice_settings.speed`; `previous_text` / `next_text` for continuity between short clips; `seed`; `pcm_44100` and `wav_44100` need Pro or above, `mp3_44100_192` needs Creator or above. Source: https://elevenlabs.io/docs/api-reference/text-to-speech/convert
- Commercial rights only on paid plans. Source: https://elevenlabs.io/docs/overview/capabilities/text-to-speech. "You retain all rights in and to your Output"; free users non-commercial only. Source: https://elevenlabs.io/terms-of-use
- Unconfirmed: concurrency limits per plan (help page refused the fetch), speed range, and how v3 says an English word inside Uzbek.

### Yandex SpeechKit

- Uzbek voices: `nigora` (F; API v1, v3), `zamira` (F; v3; roles neutral, strict, friendly), `yulduz` (F; v3; roles neutral, strict, friendly, whisper). Source: https://aistudio.yandex.ru/docs/en/speechkit/tts/voices
- Price in USD without VAT: API v1 10.99999824 per 1M characters; API v3 0.0013327867 per request of up to 250 characters. Source: https://aistudio.yandex.ru/docs/en/speechkit/pricing
- Limits: 40 synthesis requests per second; v1 5,000 characters per request; v3 250 characters. Source: https://aistudio.yandex.ru/docs/en/speechkit/concepts/limits
- API v1: `speed` 0.1 to 3.0; formats `lpcm` (48,000, 16,000 or 8,000 Hz), `oggopus`, `mp3`. The `lang` parameter on that page lists only `ru-RU`, which conflicts with the voices page listing `nigora` under v1; treat v1 Uzbek as unconfirmed. Source: https://aistudio.yandex.ru/docs/en/speechkit/tts/request
- SSML only on API v1; TTS markup on both; in v3 the voice determines the language. Source: https://aistudio.yandex.ru/docs/en/speechkit/tts/
- Unconfirmed: v3 output sample rates, whether an account can be opened and paid from outside Russia, licence terms for the audio.

### Aisha AI (voicelab.uz)

- One Uzbek model, `Gulnoza`, with moods Neutral, Cheerful, Happy, Sad; `speed` 0.5 to 2.0; 1,000 characters per request with an API key; output is a WAV file; the realtime stream is 16 kHz mono 16-bit. Source: https://aisha.group/en/api-documentation/text-to-speech
- The vendor says mixed Uzbek text with Russian and English words is read correctly. Source: https://aisha.group/en/tts-uzbek
- Price: 1 UZS per character, pay as you go. Source: https://aisha.group/en/pricing
- Unconfirmed: sample rate of the non-realtime output, rate limits, licence terms, payment from a foreign card.

### Local models

- Piper `uz_UZ-cv30fd02`, medium quality: one speaker, 22,050 Hz, trained on 22.4 hours of Common Voice 27.0 Latin-script Uzbek (CC0), needs Piper 1.9.0 or later. Source: https://huggingface.co/rhasspy/piper-voices/raw/main/uz/uz_UZ/cv30fd02/medium/MODEL_CARD
- Meta MMS: code and weights are CC-BY-NC 4.0. Source: https://github.com/facebookresearch/fairseq/blob/main/examples/mms/README.md. The coverage table has an `uzb` row with both Cyrillic and Latin scripts ticked. Source: https://dl.fbaipublicfiles.com/mms/misc/language_coverage_mms.html. The Cyrillic model card (VITS, CC-BY-NC 4.0) is at https://huggingface.co/facebook/mms-tts-uzb-script_cyrillic; the matching Latin card returned an error to me, so the Latin checkpoint on Hugging Face is unconfirmed.

### Ruled out

- OpenAI: Uzbek is not in the TTS language list, voices are "optimized for English", and `tts-1`, `tts-1-hd` and `gpt-4o-mini-tts` shut down on 2027-01-06. Source: https://developers.openai.com/api/docs/guides/text-to-speech. Prices: https://developers.openai.com/api/docs/pricing
- Muxlisa AI and UzbekVoice.ai: their sites returned only a title to my fetch and I found no public API docs or prices. Unconfirmed either way.

## Shortlist to try by ear

1. **Azure `uz-UZ-SardorNeural` and `uz-UZ-MadinaNeural`.** A male and a female voice made for Uzbek, 48 kHz, exact speed control, about 9 USD (or free across two months of the free tier). In the same test, feed one line with an English word to `en-US-AndrewMultilingualNeural` to hear whether its Uzbek is good enough to justify the better English.
2. **Google `gemini-3.8-flash-tts` (Gemini API).** Thirty voices, free tier for the trial, about 12 to 24 USD for the job. Listen for voice drift between short clips and for how it handles very short lines.
3. **ElevenLabs Eleven v3.** Likely the most natural delivery, about 48 USD. Listen for Uzbek accent quality from a non-Uzbek library voice.

Runners-up if none satisfies: Yandex `yulduz` (female only, about 29 USD) and Aisha `Gulnoza` (female only, Uzbek-made). Piper is the free offline fallback.

## Unconfirmed

- Azure: price figures on the pricing page itself (the 15 USD per 1M comes from Microsoft's quotas doc), HD price, whether a Dragon HD Omni variant of the Uzbek voices exists, licence terms.
- Google Gemini TTS: rate limits, input limits, licence terms, voice genders.
- ElevenLabs: concurrency limits, pay-as-you-go without a plan, speed range.
- Yandex: Uzbek on API v1, v3 sample rates, sign-up from abroad, licence terms.
- Aisha: unary sample rate, rate limits, licence terms, USD equivalent.
- MMS: Latin checkpoint on Hugging Face, output sample rate.
- Muxlisa AI, UzbekVoice.ai: nothing readable.
- How every option pronounces an English word inside an Uzbek sentence. No vendor documents it beyond Azure's multilingual voices and Aisha's own claim; only a listening test answers it.
