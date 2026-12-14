# Uzbek lessons — map

Label: wayfinder:map

## Destination

A decision and a spec: a pipeline, proven on one lesson, that turns a Pimsleur lesson into an Uzbek lesson (the Russian speaker replaced by an Uzbek voice, English untouched, the transcript's Russian lines in Uzbek), with a measured time and cost per lesson and a total for all 90. Running the 90 lessons comes after the map.

## Notes

- Domain: `GLOSSARY.md` (Speaking pause, Attempt). Speaking pauses must keep their original length in an Uzbek lesson.
- Starting facts (measured 2026-12-14 from `transcripts/*.json`): 90 lessons, 45.3 h of audio, about 15 h of Russian speech, 21,873 Russian segments, about 594,000 characters; a median lesson has about 240 Russian segments and 6,500 characters.
- "Written dialogues" means `transcripts/*.json` (Whisper text with `{start,end,text,lang}`), not the `.doc` files.
- Agreed with the user while charting:
  - the lesson audio is rebuilt on a new timeline (Uzbek at natural speed, not squeezed into the Russian slot), so lesson length may change;
  - Uzbek lessons are a separate set of files, the Russian originals stay untouched;
  - paid cloud services are allowed for translation and voice;
  - free comes first for translation (user, 2026-12-14): the trial lesson is translated two free ways, once by Claude in the session with the dialogue in view and once by a free machine-translation tier (Google or Azure), and the user compares them side by side. The paid batch run is used only if the free result is not good enough;
  - the model translates, the user judges one trial lesson by ear and eye; no line-by-line review of 90 lessons.
- The starting facts above overstate the Russian: see the label measurement under Decisions so far (really Russian is roughly 10,800 segments, 350,000 characters).
- Research notes go in `research/` here, as in the other efforts (no research branches).
- Dev machine: Apple M4 Max, ffmpeg, mlx-whisper in `tools/.venv`. `sources/` is gitignored.

## Decisions so far

- [Find the Uzbek voices worth trying](issues/01-uzbek-voice-options.md): try Azure `uz-UZ` Sardor/Madina, Gemini 3.8 Flash TTS and ElevenLabs v3 by ear; any of them voices all 90 lessons for under 50 USD, and Google Cloud's own voices and OpenAI TTS do not support Uzbek.
- [Find how to translate the Russian lines to Uzbek](issues/02-translation-engine.md): translate with Claude Opus 5.5 through the batch API, one request per lesson with a fixed glossary, for about 10 USD and about an hour for all 90 lessons; compare against Google Translate on the trial lesson, and first sort out the 8,211 `ru` segments that are really English.
- [Measure the language-label errors in the transcripts](issues/03-measure-label-errors.md): `lang` cannot be trusted and neither can the text: 8,068 `ru` segments are plain English, 964 mix both languages, and about 15% of the Russian-looking ones are spoken English that Whisper wrote as a Russian translation; a second pass over the audio is needed, a text rule is not enough.
- [Decide how the Uzbek narrator speaks](issues/04-uzbek-wording.md): "siz", Latin script with proper oʻ/gʻ, a fixed list for the repeated commands, natural Uzbek that still leads to one English answer; gender is named where "u" would hide he/she, Russian-grammar notes are re-explained for an Uzbek listener, and the learner stays a Russian because the English audio says so.
- [Decide how the transcripts are repaired](issues/08-transcript-repair.md): patch rather than redo: detect the spoken language of every doubtful segment from the audio, re-transcribe the English ones, split merged segments, drop invented lines and the spyenglish.ru intro; `lang` becomes the spoken language and the repair replaces `transcripts/*.json`, for I_01 only inside this map.
- [Decide how an Uzbek lesson's audio is put together](issues/05-audio-assembly.md): lay the lesson out again with English and silences untouched and each Russian stretch replaced by one male Uzbek voice, cut at the quietest point near Whisper's edge, loudness matched, Speaking pauses kept to the millisecond; output mp3 mono 64 kbps, and the Uzbek transcript keeps the Russian text and old times beside each line.
- [Build one Uzbek trial lesson and judge it](issues/06-trial-lesson.md): the pipeline works on I_01 and I_13 and the user accepts it, with the free offline Piper voice (almost certainly female; confirmed by the user for the whole course in place of the male one planned) and Claude's in-session translation; about 2–2.5 min of machine time a lesson, 3–4 h for 90, but the transcript repair still needed hand fixes.
- [Make the repair run without hand fixes](issues/09-automatic-repair.md): it does, by cutting the audio into phrases and deciding each one's language from sound, text and neighbours; better than the hand repair on the trial lessons, 0–4 lines a lesson listed as unsure, about 2.5 min a lesson; whole pipeline 5–7 h of unattended machine time for 90 lessons, translation not included. Later lessons give their commands in English, which stays.
- [Decide how the app carries Uzbek lessons](issues/07-app-delivery.md): `Pimsleur_I_01.uz.mp3` files in the same folder, one course-wide "Narrator" setting with Uzbek as default, Russian as the fallback for missing lessons; completed marks shared, the place in the lesson carried over by line, Attempts kept apart; the interface stays in English.
- [Measure and choose how 90 lessons get translated](issues/10-translate-at-scale.md): by Claude in sessions, about an hour for 90; three automatic checks must pass on every lesson, and the user listens to six more.
- [Write the spec and the final estimate](issues/11-final-spec.md): [spec.md](spec.md); 4–5 min a lesson, 6–8 h for 90, no cost beyond the Claude plan.

## Not yet specified

Nothing. The way is clear: the map is finished and [spec.md](spec.md) is the hand-off.

## Out of scope

- Running the pipeline over all 90 lessons: it follows the spec, as its own piece of work.
- The 21 Reading Lessons: not transcribed, ruled out by the user for now.
- Translating the `.doc` texts: the app does not use them.
- Translating the app's interface: stays in English, separate work if ever wanted ([decided here](issues/07-app-delivery.md)).
