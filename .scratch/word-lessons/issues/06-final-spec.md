# Write the Word lessons spec and estimate
Type: task
Status: resolved
Blocked by: 04, 05, 07

## Question

AFK. Write `spec.md` here: the Mac pipeline from Word list to Word lesson, the app's "Words" list, how files reach the car, and the measured time and cost per Word lesson, as the hand-off for building it.

## Answer

Written 2026-12-18: [spec.md](../spec.md). It gathers every decision on the map into the hand-off for building: the Word list intake (≤ 15 words a lesson, split by book section), the JSON file per Word lesson, the script and timing (pauses 1.5× + 1 s, at least 2.5 s; other gaps under 1 s), the voices (Kokoro `am_michael` and the Piper Uzbek Narrator), the `tools/words` command (`build`, `check`, `car`), the app's "Words" segment, and the order of work. Estimate: about 1 min of audio a word, about 35 s of machine time per Word lesson, a few minutes of Claude's writing, no money; Unit 1 is 16 Word lessons, about 2 h 50 min of audio, about 10 min of machine time and an hour of writing.
