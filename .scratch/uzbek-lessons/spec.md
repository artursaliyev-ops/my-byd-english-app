# Uzbek lessons — spec

Turn the 90 Pimsleur lessons into Uzbek lessons: the Russian **Narrator** replaced by an Uzbek voice, the English untouched, the transcript in Uzbek and English, and the app able to play either version.

Every decision here comes from the map `.scratch/uzbek-lessons/map.md`; each section names the ticket that holds the detail and the reasoning. Terms (**Narrator**, **Speaking pause**, **Attempt**) are in `GLOSSARY.md`.

## 1. Scope

In:
- The production pipeline, its automatic checks, and the run over all 90 lessons.
- The app changes that let it find, choose and play Uzbek lessons.

Out:
- The 21 Reading Lessons, the `.doc` texts, and translating the app's interface.
- Any change to the Russian mp3 files.

## 2. Time and cost

*From "Make the repair run without hand fixes", "Build one Uzbek trial lesson and judge it" and "Measure and choose how 90 lessons get translated". Apple M4 Max.*

| Step | Per lesson | 90 lessons |
|---|---|---|
| Repair | 2.2–2.9 min (seven lessons) | about 4 h |
| Translation | 33 s (one lesson) | about 1 h |
| Voice, assembly and mp3 | 15–19 s (three lessons) | about 0.5 h |
| Checks | 2 s | a few minutes |
| **Total** | **3–4 min** | **5–6 h** |

No money is spent: the voice runs offline, and translation uses the user's Claude plan. Not included: fixing what the checks find, and the user's listening. (The voice took 62–81 s in the prototype, which loaded the model for every line.) Output is about 14 MB a lesson, 1.3 GB for 90.

## 3. Repair

*From "Decide how the transcripts are repaired" and "Make the repair run without hand fixes". Code: `tools/uzbek/repair.py`.*

- Cut the audio into phrases at every 160 ms hush. Give each phrase a spoken language from audio detection, the script of the text over it and its neighbours together.
- Rebuild the segments on the phrases: no speech under a segment means it is dropped; matching phrases keep the text and move its edges to the speech; mixed ones are split by language and by pauses over 1.2 s and re-transcribed; speech under no segment is transcribed and added.
- A Russian sentence quoting a few English words stays one line. A phrase that sounds like neither language is cut at a breath and both halves are judged again.
- The spyenglish.ru opening of parts II and III is recorded as `cut_start`.
- `lang` becomes the spoken language. The result replaces `transcripts/<id>.json`, marked `repaired`; `cut_start` and the unsure lines are kept with the translation. The Whisper original is copied to the gitignored `tools/out/uzbek/original/` and stays in git history.
- What the rules cannot settle is listed as unsure, never guessed silently.

## 4. Translation

*From "Decide how the Uzbek narrator speaks" and "Measure and choose how 90 lessons get translated".*

- Done by Claude in sessions, several lessons per session, with each line shown next to the English before and after it.
- The wording rules and the fixed command list are in "Decide how the Uzbek narrator speaks" and bind every lesson. In short: "siz"; Latin script with ʻ; natural Uzbek that leads to exactly one English answer; gender named where "u" hides it and the answer needs it; Russian-grammar notes re-explained; the learner stays a Russian.
- Learned in the trials: numbers are written as words, for the voice; "as in Russian" becomes "as in Uzbek" only where that is true.

## 5. Voice and assembly

*From "Decide how an Uzbek lesson's audio is put together" and "Build one Uzbek trial lesson and judge it". Code: `tools/uzbek/lesson.py`.*

- **Voice:** Piper 1.9.1, model `uz_UZ-cv30fd02-medium` (CC0, female), for the whole course. `ʻ` is sent as `'`.
- English stretches and silences are copied from the original. Each Russian stretch is replaced by its Uzbek recording, matched in loudness, with 20 ms fades.
- A cut follows the speech to where it really starts and stops, never past half of a kept English neighbour. A narrator's click or breath under 0.3 s right after a cut goes with the line. Speaking pauses keep their length.
- An English word inside a narrator sentence is spoken by the Uzbek voice. Commands the narrator gives in English ("Say, …", common in later lessons) stay English.
- Output: mp3, mono, 22.05 kHz, 64 kbps.

## 6. Files

*From "Decide how the app carries Uzbek lessons".*

- Audio: `Pimsleur_I_01.uz.mp3`. Transcript: `transcripts/I_01.uz.json`, bundled in the APK.
- Transcript segment: `start`, `end`, `text`, `lang` (`uz` or `en`); Uzbek ones also carry `src_text`, `src_start`, `src_end` from the Russian original.

## 7. Checks

*From "Measure and choose how 90 lessons get translated".*

A lesson that fails one of these is not finished:
- every Russian line has a translation;
- no kept sound outside the known lines is Russian, and no kept English phrase sounds Russian;
- no cut runs through speech;
- retimed segments are in order and do not overlap.

Listed for a look: unsure lines, and lines over 1.5 times their Russian length. Each lesson's change in duration is reported.

The user listens to six more lessons, two from each part, those with the most unsure lines. The rest are heard while learning, and a lesson with a mistake is rebuilt.

## 8. App

*From "Decide how the app carries Uzbek lessons".*

- **Library:** also recognise `Pimsleur_<level>_<nn>.uz.mp3` under the picked folder. Each lesson is listed once; the two versions are not duplicates.
- **Setting:** "Narrator: Uzbek / Russian", one for the whole course. Uzbek is the default when Uzbek files are found.
- **Fallback:** a lesson without an Uzbek file plays in Russian and carries a small "RU" mark.
- **Transcript panel:** Uzbek and English lines, looking as today; the Russian source text is not shown.
- **Progress:** the completed mark is shared. Switching language inside a lesson carries on at the same line, mapped through `src_start` and `src_end`.
- **Attempts:** stored per language version; each version counts as one of the last 5 lessons.
- **Speaking pauses:** a line is the narrator's when it has any Cyrillic letter **or** `lang` is `uz`. This replaces the Cyrillic-only rule in `.scratch/voice-practice/spec.md` §4. Expected for the Uzbek I_01: 94 echoes among about 310 pauses, not zero (counted on the build before the last repair; recount on the final file).
- A repaired Russian transcript has a new fingerprint, so Attempts recorded for that lesson are dropped once.

## 9. Order of work

1. **Pipeline:** done. `tools/.venv/bin/python tools/uzbek` lists its commands (repair, lines, fill, build, check, status); translations are kept in `translations/uz/`, a person's corrections in `tools/uzbek/fixes.json`. I_01, I_13 and III_23 are built and pass the checks; II_17 and III_25 are repaired and wait for translation.
2. **App changes** of §8, tested with I_01, I_13 and III_23. Independent of step 3.
3. **The run:** repair all 90, translate, voice, assemble, check; then the user's six lessons.

Known limits: single syllables in pronunciation drills are sometimes misspelt in the transcript (audio unaffected); an English "Say" spoken with no gap before a Russian phrase can be lost with it.
