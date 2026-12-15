# Decide how the app carries Uzbek lessons
Type: grilling
Status: resolved
Blocked by: 05

## Question

HITL. How do Uzbek lessons reach the player? File and transcript naming next to the Russian set, whether the app offers a lesson-language choice or simply plays what is in the folder, how the transcript panel shows Uzbek lines, and whether Speaking pause detection and Attempts keep working on the rebuilt audio. Known going in: `SpeakingPauses.kt` tells Russian lines by Cyrillic letters, which Latin-script Uzbek lines will not have, so pause detection must switch to `lang` (`uz`/`ru` versus `en`).

## Answer

Agreed with the user on 2026-12-14. Nothing in the app has been changed yet.

1. **Files**: an Uzbek lesson is `Pimsleur_I_01.uz.mp3`, anywhere under the one lesson folder the user picks. Today's app ignores that name (`LESSON_FILE` in `Library.kt` does not match it), so adding the files breaks nothing.
2. **Choice**: one setting for the whole course, "Narrator: Uzbek / Russian". Uzbek is the default when Uzbek files are found. Each lesson is listed once.
3. **A lesson with no Uzbek file** plays in Russian and carries a small "RU" mark.
4. **Transcript panel**: Uzbek and English lines only, looking as today. The Russian source text stays in the file and is not shown. Uzbek transcripts are bundled in the APK as `transcripts/I_01.uz.json`.
5. **Progress**: the completed mark is shared by both languages. Switching language inside a lesson carries on at the same line, mapped through the original times (`src_start`, `src_end`) kept on each Uzbek line.
6. **Attempts** are stored separately per language, because the pauses fall at different times. Each language version of a lesson counts as one of the last 5 lessons.
7. **App interface** stays in English; translating it would be separate work.

Follows from the code, not a choice:

- `speakingPauses` must treat a line as the narrator's when it is Cyrillic **or** has `lang: "uz"`. With the Cyrillic test alone the Uzbek I_01 has 310 pauses and no echo among them; by `lang` 94 are echoes (I_13: 300 and 98). `lang` alone cannot be used for the Russian set until its transcripts are repaired, because 8,068 of its English lines are marked `ru`.
- `Segment` keeps only `english` today, so it needs the line's language and, for Uzbek lines, the original times.
- The repaired `transcripts/I_01.json` has a new fingerprint, so the next build drops Attempts already recorded for that lesson. The same happens to each lesson whose Russian transcript is repaired.
