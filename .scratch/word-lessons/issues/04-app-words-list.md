# Decide how the app shows Word lessons
Type: grilling
Status: resolved
Blocked by: 02

## Question

HITL. How do Word lessons live in the app? Settle: the file names and folder next to the course lessons (today `LESSON_FILE` in `Library.kt` decides what counts as a lesson); where the "Words" list sits in the interface and how one opens it; order (newest first?) and what each row shows (title, word count, done mark); whether completed marks, the place in a lesson and Attempts work as for course lessons; what the Media buttons do inside a Word lesson; whether the Narrator setting touches Word lessons (they are Uzbek only); and that Speaking pause detection by `lang` works on a Word lesson's transcript.

## Answer

Agreed with the owner on 2026-12-18. Facts from the code that shaped it: the lesson screen has a segmented I · II · III row over numbered tiles (`LibraryScreen.kt`); course transcripts are bundled as app assets (`Transcript.kt`), so a Word lesson's transcript must be read from the folder instead; a course lesson is known by its 1–90 number (media id, completed set, Attempts folder), so Word lessons need ids of their own.

1. **Files**: `Words_07.mp3` with its transcript `Words_07.json` beside it, anywhere under the one lesson folder the owner already picks (a `Words` subfolder recommended). The title comes from the JSON. An mp3 without its JSON is not listed.
2. **Place in the app**: a fourth segment in the level row: **I · II · III · Words 3/7** (done / total). With no Word lessons in the folder it shows "No Word lessons yet".
3. **The list**: rows, not number tiles: "07 · Car parts", word count, length, ✓ when done. Newest first.
4. **Like course lessons**: marked completed when played to the end, long-press toggles it; the place in the lesson is remembered; Attempts are kept per Word lesson. When a Word lesson is rebuilt, its old Attempts are dropped, since they no longer match the lines.
5. **Media buttons** follow Button mode as today; "switch lesson" moves only among Word lessons inside a Word lesson, and only among course lessons inside a course lesson.
6. **Narrator setting**: does not touch Word lessons; they are always Uzbek.
