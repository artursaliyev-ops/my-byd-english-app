# Build one Uzbek trial lesson and judge it
Type: prototype
Status: resolved
Blocked by: 01, 02, 03, 04, 05, 08

## Question

HITL. Does lesson I_01, built end to end (labels cleaned, lines translated, voiced, audio reassembled, transcript retimed), sound and read well enough to the user? Try the shortlisted voices side by side on a short stretch first. Time every stage and note the cost, so that the per-lesson and 90-lesson figures are measured rather than guessed. Translate it two free ways first (Claude in the session, and a free machine-translation tier) and let the user compare them before any paid run.

## Comments

**2026-12-14, progress (ticket still open, waiting for a real Uzbek voice).** Everything is in `tools/out/uz_trial/` (gitignored) and three prototype scripts in `tools/`.

- **Repair** (`tools/proto_uz_repair.py I_01`): 64 s. 13 segments re-transcribed as English ("Русский." → "Russian", "Вы понимаете." → "You understand."), none dropped, none unsure. 162 of 420 segments are Russian (6,397 characters, 535 s). The single-switch split rule wrongly split "…слово don't." (a quote, not two utterances) and was undone by hand: a lone trailing English word must not trigger a split. Three segments still mix languages after repair (indexes 230, 312, 313: several switches inside one segment, or garbled text) and were left in Russian in the trial.
- **Translation**: done by Claude in the session, all 159 remaining lines, following the wording rules (`I_01.uz_claude.py`). Uzbek text is 7% longer than the Russian in characters. The free machine-translation comparison is not done yet.
- **Assembly** (`tools/proto_uz_assemble.py I_01 <voice>`): works end to end. Run with a placeholder (macOS Turkish voice reading the Uzbek text, not an Uzbek voice) only to test cutting and retiming: 117 s to voice 159 lines, 3 s to assemble and encode. Lesson 1772 s → 1744 s, file 14 MB, no overlapping segments in the retimed transcript, one line over 1.5× its Russian length. Whisper over the first five minutes of the result found no leftover Russian speech. Not yet judged by ear.
- No Uzbek voice is available on this machine: no service keys, no Uzbek system voice.

### 2026-12-14: Piper voice tried (user's choice: Piper first)

- Installed `piper-tts` 1.9.1 in its own environment (`tools/out/piper_venv`) and downloaded `uz_UZ-cv30fd02-medium` (63 MB, CC0, from `rhasspy/piper-voices`) to `tools/out/piper_voices/`. Both are gitignored.
- `tools/proto_uz_assemble.py I_01 piper:uz_UZ-cv30fd02-medium` → `tools/out/uz_trial/Pimsleur_I_01.uz.uz_UZ-cv30fd02-medium.mp3`. Voice step 81 s for 159 lines, assembly and encoding 3 s, no cost.
- Lesson 1772 s → 1620 s; narrator speech 517 s → 365 s, so this voice speaks about 30% faster than the Russian narrator. No long lines. `--length-scale` can slow it down; not tried.
- The model needs ASCII `'` in place of `ʻ`; the script swaps it for the voice only.
- Machine check of clarity is inconclusive: Whisper in Uzbek mode on 20 clips gave rough text (mean similarity 0.72, the short "Tinglang va takrorlang." came back as nonsense), but Whisper's Uzbek is itself weak. Not yet judged by ear.
- Unknown: the voice's gender (one Common Voice contributor; the model card does not say), and how it reads the English words inside narrator sentences.

### 2026-12-14: second lesson, I_13 (user judged the Piper I_01 "very good" by ear and asked for I_13)

- Repair 46 s: 8 lines re-transcribed as English, 1 unsure (`$16.`, kept as original audio), 359 segments, 123 Russian.
- New repair defect found: a Russian segment can swallow the English line (or the pause) before it, so its start is seconds too early and replacing it would delete that English. Five such segments in I_13 (found by "duration far too long for the text", then word timestamps); fixed by hand: start moved, 4 missing English lines inserted. The repair step needs this as a rule. I_01 was not checked for it.
- Translation in session: 122 lines, 4,978 Uzbek characters for 4,518 Russian (×1.10). Numbers written as words for the voice. The "as in Russian, fourteen has two parts" note became "as in Uzbek".
- Piper voice 62 s, assembly and encoding 3 s. Lesson 1798 s → 1662 s; narrator speech 409 s → 274 s. No long lines, no overlapping segments.
- Output: `tools/out/uz_trial/Pimsleur_I_13.uz.uz_UZ-cv30fd02-medium.mp3` and `I_13.uz.uz_UZ-cv30fd02-medium.json`. Not yet judged by ear.

### 2026-12-14: Russian leftovers after Uzbek lines (user heard them, under 1 s each)

- Cause: Whisper often ends a Russian line 0.3–0.7 s too early (74 of 122 lines in I_13 ran more than 0.2 s past the mark), and the ±0.25 s search around its edge, as decided in "Decide how an Uzbek lesson's audio is put together", could not reach the real end.
- Fix in `tools/proto_uz_assemble.py`: a cut now follows the speech to where it really starts and stops (160 ms below the lesson's own speech threshold, up to 1 s away), never past half of a kept English neighbour. It also moves the edge inward when Whisper starts a line inside the previous English word or the pause; the old version had shortened pauses and clipped an English "Do" in I_01 (5:28 in the original). **This replaces the ±0.25 s rule.**
- Whisper had missed two Russian passages in I_13 completely (8:17 and 17:52 in the original); added as 5 lines. Three English lines were phantoms or mistimed over a Russian tail (`you.` in I_01; `Yes.`, `Fifteen.` in I_13), and `$16.` in I_13 was silence. Fixed by hand.
- The three mixed lines in I_01 that had stayed Russian are now split and translated. Neither lesson has a Russian line left.
- Check: every stretch of speech kept from the original but not covered by a known line was transcribed, and every cut with speech right beside it: no Russian found. Not yet judged by ear.
- For the repair step at scale: look for speech not covered by any line, and for lines lying over silence. Both checks were needed here and can be automated.
- Lengths now: I_01 1772 → 1669 s, I_13 1798 → 1684 s (longer than the earlier builds because pauses are no longer shortened).

### 2026-12-14: user's verdict on the rebuilt audio

- The user was asked whether any Russian leftover can be heard in the new I_01 and I_13 files and answered: "Yo'q, toza" (no, clean). The cutting rule is accepted.
- Measured machine time per lesson (first run, no cache): repair 46–64 s, Piper voice 62–81 s, assembly and encoding 3 s, so about 1.9–2.5 min. For 90 lessons: about 3–4 h, at no cost. The automatic checks for missed and phantom lines would add to this; not measured.
- Not measured: translation time per lesson (done in session). Not included: the hand fixes, which must become rules first.
- Still open here: the user's explicit verdict on the translation itself, and whether the comparison with a free machine translation (needs a Google or Azure account) is still wanted.

## Answer

Resolved with the user on 2026-12-14, on two lessons (I_01 and I_13). The pipeline works and the user accepts the result: Piper's audio was judged very good, the rebuilt files free of Russian leftovers, and the translation good enough to close on.

1. **Voice**: Piper `uz_UZ-cv30fd02-medium`, offline and free. Azure, Gemini and ElevenLabs were not tried. Its median pitch is about 223 Hz, so it is almost certainly a **female** voice; this departs from the "one male voice" point in [Decide how an Uzbek lesson's audio is put together](05-audio-assembly.md). Told this, the user confirmed it on 2026-12-14: this voice is used for the whole course.
2. **Translation**: by Claude in the session, following the wording rules. The comparison with a free machine-translation tier was dropped because the user is satisfied; no paid batch run was needed for the trial.
3. **Cutting**: follow the speech to its real start and stop instead of searching ±0.25 s around Whisper's edge.
4. **Measured machine time**: 1.9–2.5 min a lesson (repair 46–64 s, voice 62–81 s, assembly and encoding 3 s), about 3–4 h for 90, at no cost. Translation time was not measured.
5. **Not ready for 90 lessons yet**: in both lessons Whisper's missed, phantom, swallowed and mixed lines were partly fixed by hand. These have to become automatic rules; see "Make the repair run without hand fixes".
6. `transcripts/I_01.json` is now the repaired transcript (423 segments). I_13's repaired transcript stays in `tools/out/uz_trial/`.

The prototype is `tools/proto_uz_repair.py` and `tools/proto_uz_assemble.py`, uncommitted; its outputs are in the gitignored `tools/out/uz_trial/`.

**Amended 2026-12-14 by [Make the repair run without hand fixes](09-automatic-repair.md):** points 4 to 6 are superseded: repair now takes 134–172 s a lesson and needs no hand fixes, both trial lessons were rebuilt from it (I_01 1675 s, I_13 1687 s), and `transcripts/I_01.json` was replaced again (426 segments).
