# Make the repair run without hand fixes
Type: prototype
Status: resolved
Blocked by: 06, 08

## Question

Which rules let the transcript repair run over any lesson without hand fixes, and how long does it then take per lesson? The trial needed hand fixes for:

- Russian passages Whisper missed completely (two in I_13): look for speech no line covers;
- phantom lines lying over silence or over the tail of a Russian line (`I'll see you next time.`, `you.`, `$16.`);
- Russian lines that swallowed the English line or the pause before them: duration far too long for the text;
- lines mixing both languages more than once: split by spoken phrase and detect each one's language;
- a lone trailing English word is a quote, not a split ("…слово don't.").

Test on lessons not yet touched, including one with many mixed lines (up to 38 in a lesson) and one from part II or III. Compare the result with the hand-fixed I_01 and I_13. What the rules cannot settle is listed, not guessed.

## Answer

Resolved on 2026-12-14. Yes: the repair now runs with no hand fixes (`tools/proto_uz_repair2.py <lesson>`), tried on seven lessons: I_01, I_13 and five untouched ones (I_30, II_05, II_17, III_23, III_25).

**The rule that replaced the list of special cases**: work from the sound, not from Whisper's edges. The audio is cut into phrases at every 160 ms hush; each phrase gets a spoken language, decided together by the audio detection, the script of the text over it and its neighbours (changing language is dear when there is no gap). The segments are then rebuilt on the phrases: no phrase under a segment means it is a phantom; matching phrases keep the text and move its edges to the speech; mixed ones are split by language and by pauses over 1.2 s and re-transcribed; speech under no segment is transcribed and added. On top of that: a Russian sentence quoting a few English words stays one line, very short contradictory words are settled by which transcription reads better, and the spyenglish.ru opening in parts II and III is cut (`cut_start`).

**Against the hand-fixed lessons**: one phrase out of 1,130 was worse ("Russian" at 155 s in I_01, which the script itself lists as unsure). It was better in three places where the hand repair had erased spoken English without anyone noticing: "Understand." in I_01, "See you tonight." and "with the saleswoman" in I_13. The only hand fix left in the rebuilt trial lessons is that one listed line.

**Untouched lessons**: no truth to compare with, so they were judged by reading the logs, not by ear. 0 to 4 lines a lesson are listed as unsure. English lines that Whisper had written in Russian or misheard ("Учители истории." sixteen times in III_25) come out right. Left over: single syllables from pronunciation drills are sometimes misspelt ("Kiss", "See me."), which affects the transcript only, since English audio is never replaced; an English "Say" spoken with no gap before a Russian phrase can stay inside the Russian line.

**Time**: 134–172 s a lesson, of which about 2 min is language detection; about 4 h for 90. With the voice (62–81 s) and assembly (3 s): 3.5–4.5 min a lesson, 5–7 h of machine time for 90, unattended and free. Translation is extra and not measured.

**Found on the way**: from some point in part I on, the narrator gives the commands in English ("Say, …", "Now ask, …") and only the phrase itself is Russian (I_30, II_05, II_17, III_23, III_25). Those English commands stay English under the agreed principle that English is untouched.

`transcripts/I_01.json` and both trial mp3 files were rebuilt from this repair.

**Amended the same day by [Measure and choose how 90 lessons get translated](10-translate-at-scale.md):** building III_23 showed one Russian phrase left in the audio after an English command; two rules were added for it.
