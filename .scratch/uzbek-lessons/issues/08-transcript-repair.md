# Decide how the transcripts are repaired
Type: grilling
Status: resolved
Blocked by:

## Question

HITL. The label measurement showed that `lang` is unreliable, about 15% of Russian-looking segments are spoken English written as a Russian translation, 699 segments merge two languages, and some lines are invented. How is this repaired before translation? Check every segment by audio and re-transcribe only the wrong ones, or re-transcribe whole lessons a better way; how merged segments are split and timed; how invented lines and the spyenglish.ru intro are found and whether the intro is dropped; what the repaired transcript records per segment (spoken language, speaker role); and whether the repair replaces `transcripts/*.json` so the Russian player gets it too, or lives in a separate set.

## Answer

Agreed with the user on 2026-12-14.

1. **Patch, do not redo.** Whole lessons are not transcribed again. Every `ru` segment that is not Latin-only (about 13,800) gets its spoken language detected from the audio; the ones found to be English (about 2,000) are transcribed again in English mode, that clip only. Expected machine time 1.5 to 2 hours for all 90 lessons.
2. **Merged segments are split.** A segment holding two utterances in two languages becomes two segments, each with its own language and times; the split point comes from word-level timestamps.
3. **Unsure cases stay Russian and are listed.** Segments where the detector is not confident (2 to 4% of the sample, mostly clips under a second) keep their text and go to a review list. The user reads the list for the trial lesson only.
4. **Invented lines are dropped by rule** (a list of known phrases, characters that are neither Cyrillic nor Latin, no speech at that spot), and every drop is logged.
5. **The spyenglish.ru intro is cut** from the Uzbek lesson, audio and text. Pimsleur's own opening line stays and is translated.
6. **`lang` means the spoken language** (`ru` or `en`) after the repair, no longer the Whisper pass. The app reads it only to show English lines bright and Russian dimmed (`Transcript.kt`), so no app change is needed.
7. **Repaired in place.** The repaired transcript replaces `transcripts/<id>.json`, so the Russian player shows the right text too; git history keeps the old one. Inside this map only the trial lesson I_01 is repaired; the other 89 belong to the 90-lesson run.
