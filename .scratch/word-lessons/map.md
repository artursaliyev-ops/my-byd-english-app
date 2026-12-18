# Word lessons — map

Label: wayfinder:map

## Destination

A decision and a spec: a pipeline, proven on one Word list the owner accepts by ear, that turns a Word list into a Word lesson (audio plus synced transcript the existing player can play), and how the app shows Word lessons in a new "Words" list; with a measured time and cost per Word lesson. Building the pipeline and the menu comes after the map.

## Notes

- Domain: `GLOSSARY.md` (Word list, Word lesson, Speaking pause, Attempt, Narrator). Talk to the owner in Uzbek.
- Agreed with the owner while charting (2026-12-18):
  - Word lessons are made on the Mac (by Claude, from a Word list the owner sends), not on the car; the owner copies the finished files to the car and the app lists them.
  - A Word list may come in any form; it is normalised first. A Word lesson holds at most 15 words; a longer list is split (see Decisions so far).
  - Each word: English word said twice slowly; the Narrator gives the Uzbek meaning and a short explanation; three example sentences, each English → Uzbek → Speaking pause → English again. Ticket "Write the Word lesson script" fixes the details.
  - Example sentences are written by Claude: short (5–10 words), everyday, simple grammar, a different situation each. The owner judges a trial Word lesson by ear, not every sentence.
  - Free first for voices, as in the Uzbek lessons: the Uzbek Narrator is the existing Piper voice; a free English voice is tried before any paid one.
  - A Word lesson has the same shape as a course lesson (mp3 + synced transcript with `lang`, Speaking pauses, Attempts), so the existing player plays it unchanged; the new part is the "Words" list. The interface stays in English.
- Reuse what the Uzbek lessons built: `tools/uzbek/` (voice, sound, check) and [the Uzbek lessons spec](../uzbek-lessons/spec.md).
- Research notes go in `research/` here (no research branches), as in the Uzbek lessons.
- Dev machine: Apple M4 Max, ffmpeg, `tools/.venv`.

## Decisions so far

- [Find the free English voices worth trying](issues/01-english-voice-options.md): try Kokoro-82M (af_heart, am_michael; needs a Python 3.10+ venv, weak on very short input) and Piper English (ryan-high, cori-high; drops into the existing piper_venv) by ear; Azure (~15 USD per 1M chars) as paid fallback.
- [Write the Word lesson script](issues/02-word-lesson-script.md): per word: "Yangi soʻz", word normal / slow / Speaking pause / normal, 15 s Uzbek explanation of one meaning, three examples (English → Uzbek → pause → English); pauses 1.5× + 1 s, at least 2.5 s; a recall review of all words at the end; about 1 min a word.
- [Decide how a Word list is taken in](issues/03-word-list-intake.md): per word the owner's English, optional Uzbek meaning and note, plus Claude's forms, explanation and examples, one JSON per Word lesson in `words/`; doubtful meanings and photo reads are checked with the owner, over 25 words split into 12–20, titles like "07 · Car parts", repeats left out; the Narrator also names up to two other word forms, said in English.
- [Decide how the app shows Word lessons](issues/04-app-words-list.md): `Words_07.mp3` + `Words_07.json` in the same lesson folder (the transcript read from the folder, not app assets), a fourth "Words 3/7" segment beside I · II · III, a newest-first list of titled rows; completed marks, place and Attempts as for course lessons (Attempts dropped on rebuild); Media buttons stay among Word lessons; Narrator setting not applied.
- [Build one trial Word lesson and judge it](issues/05-trial-word-lesson.md): accepted by the owner; English voice Kokoro `am_michael`, Uzbek Piper Narrator; 24 words gave 22.7 min and 120 Speaking pauses the app finds, in under a minute of machine time and no cost; after hearing it the owner capped a Word lesson at 15 words.
- [Decide how Word lessons reach the car](issues/07-reach-the-car.md): Claude builds them in a session with one `tools/words` command (`build`, `check`, `car`); the owner copies the whole `tools/out/car/Words/` folder by USB into `Pimsleur/` on the car each time, rebuilt lessons overwrite by name.
- [Write the Word lessons spec and estimate](issues/06-final-spec.md): [spec.md](spec.md); about 1 min of audio a word, about 35 s of machine time and a few minutes of writing per Word lesson, no cost; Unit 1 is 16 Word lessons.

## Not yet specified

Nothing. The way is clear: the map is finished and [spec.md](spec.md) is the hand-off.

## Out of scope

- Building the pipeline, the app changes and Unit 1's 16 Word lessons: they follow the spec, as their own piece of work.
- Making Word lessons on the car or in the cloud from the app itself: ruled out while charting (made on the Mac instead).
- Reviewing old words (spaced repetition, quizzes, word tests): not asked for; a separate effort if ever wanted.
- Translating the app's interface: stays in English.
