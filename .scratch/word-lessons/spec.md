# Word lessons — spec

Turn a **Word list** the owner hands over into **Word lessons**: audio with a synced transcript in which each word is said in English, explained by the Uzbek **Narrator** and used in three example sentences the learner repeats in **Speaking pauses**. The app shows them in a new "Words" list and plays them with the existing player.

Every decision here comes from the map `.scratch/word-lessons/map.md`; each section names the ticket that holds the detail and the reasoning. Terms (**Word list**, **Word lesson**, **Narrator**, **Speaking pause**, **Attempt**, **Media buttons**, **Button mode**) are in `GLOSSARY.md`.

## 1. Scope

In:
- The Mac pipeline `tools/words`: from a normalised Word list to `Words_NN.mp3` + `Words_NN.json`, its checks, and the copy folder for the car.
- The app changes: find Word lessons in the lesson folder, read their transcripts from the folder, show them in a "Words" segment, play them like course lessons.
- Building Unit 1 (16 Word lessons from `words/source/unit-1.md`) as the first run.

Out (see the map): making Word lessons on the car or in the cloud; reviewing old words (spaced repetition, quizzes); translating the app's interface.

## 2. Time and cost

From [Build one trial Word lesson and judge it](issues/05-trial-word-lesson.md), measured on the M4 Max:

| | per Word lesson (≤ 15 words) | Unit 1 (176 words, 16 lessons) |
|---|---|---|
| Audio length | about 1.2 min a word: 6–15 min | about 3 h 30 min |
| Machine time (voices + assembly) | about 35 s from scratch, under 15 s on rebuild | about 10 min |
| Writing the text (Claude, in session) | a few minutes | about an hour |
| Money | none | none |

The 24-word trial gave 22.7 min and 120 Speaking pauses in about 50 s.

## 3. Taking in a Word list

From [Decide how a Word list is taken in](issues/03-word-list-intake.md):

- Any form: typed, a table, a photo. A list read from a photo is shown back to the owner and built only once confirmed; typed lists go straight through. The confirmed list is kept as given in `words/source/<name>.md`.
- At most **15 words a Word lesson**. A list from a book is split by its sections; a section over 15 words is split evenly, short sections stay on their own, the owner's order kept.
- Running number plus a short English title, the owner's or else Claude's: "07 · Car parts", "12 · 1.5 Grammar 1".
- An owner's Uzbek meaning that looks wrong is asked about in chat before building, never changed silently. A word already taught in the same meaning is left out and the owner told; in another meaning it is taught as new.
- `sth`/`sb` are said "something"/"somebody"; variants with `/` (`look cheerful/tired`) are one word with both variants said and used; `(n)` and the like pick the meaning taught. Spelling follows the source ("centre").

## 4. The Word list file

One JSON per Word lesson in `words/NN-<slug>.json` (in git), e.g. `words/12-1-5-grammar-1.json`:

```json
{"number": 12, "title": "1.5 Grammar 1", "source": "words/source/unit-1.md (1.5 Grammar)",
 "words": [{"en": "avoid", "uz": "qochmoq", "note": "",
            "explain": "Biror narsadan qochmoq … feʼl ing qoʻshimchasini oladi: [[avoid driving]].",
            "forms": [{"label": "Ot shakli", "en": "avoidance"}],
            "examples": [{"en": "I avoid driving in the city centre.", "uz": "Men shahar markazida mashina haydashdan qochaman."}, …]}]}
```

- `en`, `uz` (short meaning, also used in the review prompt) and `note` come from the owner where given; Claude writes the rest.
- `say` (optional): the English as spoken and shown when it differs from `en`: `/` variants (`"look cheerful/tired"` → `"look cheerful, look tired"`) and markers like `cook (n)` → `cook`. `sth`/`sb` are written out without it.
- `[[…]]` inside Uzbek text is said by the English voice. Punctuation left alone between such parts is dropped, never spoken.
- Uzbek follows the Uzbek lessons' rules ([Decide how the Uzbek narrator speaks](../uzbek-lessons/issues/04-uzbek-wording.md)): "siz", Latin script with ʻ (U+02BB) and ʼ (U+02BC), turned into `'` only in what is sent to the voice; gender named ("bu ayol", "bu yigit") where "u" would hide it; an English word inside Uzbek takes no suffix.
- Text rules from [Write the Word lesson script](issues/02-word-lesson-script.md): one meaning per word (others in at most one sentence); explanation 2–3 sentences, about 15 s, main meaning first, then at most one useful note; then up to two forms in other word classes, each as an Uzbek label and the English word ("Ot shakli:" → "decision", "Sifat shakli:" → "decisive"), no examples; three examples of 5–10 words, everyday, simple grammar, a different situation each, all in the taught meaning.

## 5. Script and assembly

From [Write the Word lesson script](issues/02-word-lesson-script.md):

1. Narrator: "Bu darsda N ta yangi soʻz oʻrganamiz."
2. For each word:
   - Narrator "Yangi soʻz." → word (normal) → Narrator "Tinglang va takrorlang." → word (slow) → **pause** → word (normal).
   - Narrator explanation, then the forms.
   - Three times: Narrator "Misol." → English sentence → Uzbek translation → **pause** → English sentence.
3. Narrator "Endi takrorlaymiz.", then for each word: "<uz>ni inglizcha qanday aytasiz?" → **pause** → word.
4. Narrator "Dars tugadi. Barakalla!"

Timing:
- **Speaking pause**: 1.5 × the length of the English to repeat + 2 s, at least 3.5 s (lengthened by 1 s on 2026-12-19, after the owner listened).
- **Breath** (same date): 2.5 s of silence before each new word and before the review, 1.5 s before each example, each review question and the closing line. In the transcript the breath belongs to the Narrator's line after it, which starts while it is still silent; left as a gap of 1 s or more, the app would take it for a Speaking pause.
- Every other gap in the transcript under 1 s (0.6 s between lines, 0.25 s between the Uzbek and English parts of one sentence), so the app finds exactly the planned pauses (`MIN_PAUSE_MS` = 1 s in `SpeakingPauses.kt`). Each pause is followed by the English line the Attempt is compared with.
- 0.5 s of silence at the start.

Voices (from [Find the free English voices worth trying](issues/01-english-voice-options.md) and the trial):
- English: **Kokoro-82M `am_michael`**, slow word at `speed` 0.75. Runs in `tools/out/kokoro_venv` (Python 3.12 from Homebrew, `kokoro`, `soundfile`, torch pinned to 2.8; `espeak-ng` from Homebrew).
- Uzbek: the Narrator's Piper `uz_UZ-cv30fd02-medium` in `tools/out/piper_venv`.
- Each recording trimmed of leading/trailing silence (30 ms kept) and levelled to one loudness; recordings cached by voice, speed and text.
- Output mp3 mono 24 kHz 64 kbps.

## 6. Files

- `Words_NN.mp3` and `Words_NN.json`, NN = the Word lesson's number.
- The transcript has the course lessons' shape plus a title: `{"id": "Words_12", "title": "12 · 1.5 Grammar 1", "words": 12, "source": "Words_12.mp3", "duration": …, "voice": {"en": …, "uz": …}, "segments": [{"start", "end", "text", "lang": "en"|"uz"}]}` (seconds).
- Built into `tools/out/words/`, gathered for the car into `tools/out/car/Words/` (neither in git).

## 7. The tool

From [Decide how Word lessons reach the car](issues/07-reach-the-car.md). A `tools/words` package shaped like `tools/uzbek`, started from the prototype in `tools/words_proto/`:

- `python -m tools.words build NN|all`: builds Word lessons from `words/*.json`.
- `python -m tools.words check`: for every built Word lesson, the pauses the app's rule finds equal the planned ones (one per word, three per word for the examples, one per word in the review), no empty or punctuation-only lines, every non-pause gap under 1 s, every `words/*.json` field filled and at most 15 words.
- `python -m tools.words car`: copies every built Word lesson into `tools/out/car/Words/`.

Claude runs it in a session; the owner runs nothing. After a build Claude tells the owner in chat which Word lessons are new or changed, their word counts and minutes, and to copy the `Words` folder into `Pimsleur/` on the car.

## 8. App

From [Decide how the app shows Word lessons](issues/04-app-words-list.md):

- **Finding**: the library scan also matches `Words_NN.mp3` anywhere under the picked folder (four levels deep, as now). One is listed only when its `Words_NN.json` sits beside it. The course regex `LESSON_FILE` is unchanged.
- **Transcript from the folder**: course transcripts stay app assets; a Word lesson's transcript is read from its JSON through the same SAF tree. `parseTranscript` already reads its `segments`; `lang` "uz" marks the Narrator, so Speaking pauses and Attempts work unchanged.
- **Identity**: Word lessons need ids apart from the 1–90 course numbers wherever the number is used today: media id (e.g. `w12`), completed set, saved place, Attempts folder (`Words_12`).
- **Lesson screen**: a fourth segment after I · II · III: "Words done/total". It shows rows, newest first: "12 · 1.5 Grammar 1", word count, length, ✓ when done. With none in the folder: "No Word lessons yet".
- **Like course lessons**: tap plays, long-press toggles done; marked done when played to the end; place remembered; Attempts per Word lesson. A rebuilt Word lesson's old Attempts are dropped by the existing transcript fingerprint (`AttemptStore`).
- **Media buttons** follow Button mode; "switch lesson" stays among Word lessons inside a Word lesson, and among course lessons inside a course lesson: a Word lesson plays from a queue of Word lessons only.
- **Narrator setting** does not apply: Word lessons are always Uzbek.
- The interface stays in English. The new app version goes to the car once as an APK on a USB stick, with an `OQING.txt` that says to copy `Words/` into `Pimsleur/`.

## 9. Order of work

1. `tools/words` from the prototype, with `check`; rebuild the two trial halves (`words/12-…`, `words/13-…`) and see `check` pass.
2. Write the text for the other 14 Unit 1 Word lessons and build them; the owner listens to one or two, not all.
3. App: scan, transcript from the folder, ids, the "Words" segment and list, queue and Media buttons; test on the emulator with Unit 1 in a `Words/` folder.
4. Car: APK + `Words/` + `OQING.txt` by USB; the owner checks one Word lesson end to end (pauses, Attempts, done mark, steering-wheel buttons).
