# Build one trial Word lesson and judge it
Type: prototype
Status: resolved
Blocked by: 01, 02, 03

## Question

HITL. Does the pipeline work on one real Word list the owner sends? Build one Word lesson on the Mac with the chosen English voice, the Piper Uzbek Narrator and Claude's example sentences and explanations, play it in the app, and let the owner judge it by ear (voices, pace, Speaking pause length, explanations, sentences). Measure machine time and Claude effort per Word lesson.

## Answer

Built and accepted by the owner on 2026-12-18 ("hammasi yaxshi").

- **Word list**: the owner's photo of a textbook's Unit 1 (176 words in 8 sections), read and confirmed, kept in [words/source/unit-1.md](../../../words/source/unit-1.md). The trial was section 1.5 Grammar, 24 words.
- **English voice**: the owner chose **Kokoro `am_michael`** (US, male) by ear from six samples (Kokoro `af_heart`, `am_michael`, `bf_emma`, `bm_george`; Piper `en_US-ryan-high`, `en_GB-cori-high`); slow word at Kokoro speed 0.75. Whisper heard Piper Ryan say a lone "avoid" as "avoy". Kokoro needs its own Python 3.12 environment (`tools/out/kokoro_venv`, torch pinned to 2.8 because 2.16 breaks a spaCy dependency) plus `espeak-ng` from Homebrew. The Uzbek Narrator stays the Piper `uz_UZ-cv30fd02-medium` voice.
- **Result**: `Words_09.mp3` + `Words_09.json` in `tools/out/words_trial/` (not in git): 22.7 min for 24 words (about 57 s a word), 524 lines, 120 Speaking pauses. Run through the app's Speaking pause rule, all 120 are found, none extra; every other gap is kept under 1 s on purpose. Lines are levelled to one loudness, mp3 mono 64 kbps.
- **Text**: explanation, word forms, three examples and their Uzbek translations were written by Claude in the session; `[[…]]` inside Uzbek text marks a part said by the English voice. Lone punctuation between such parts must be dropped (the first build spoke a "." line).
- **Time and cost**: about 50 s of machine time for 24 words from scratch, under 20 s on rebuild (recordings cached); no money spent. Writing the text is Claude's session work, a few minutes a lesson.
- **Changed by the owner after hearing it**: a Word lesson holds at most 15 words (about 15 min). A book section over 15 words is split evenly, short sections stay on their own: Unit 1 becomes 16 Word lessons of 5–15 words. This replaces point 5 of [Decide how a Word list is taken in](03-word-list-intake.md); the trial list is already split into `words/12-1-5-grammar-1.json` and `words/13-1-5-grammar-2.json`.
- **Prototype**: [tools/words_proto/](../../../tools/words_proto/) (throwaway; `build.py samples` / `build.py lesson VOICE words.json`), uncommitted.
- Not tried: playing it in the app, which cannot list Word lessons until the "Words" segment is built.
