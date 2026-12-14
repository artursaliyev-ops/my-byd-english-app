# Measure and choose how 90 lessons get translated
Type: prototype
Status: resolved
Blocked by: 04, 09

## Question

How are the Russian lines of all 90 lessons translated, and how long does it take? Translate one untouched, automatically repaired lesson from part II or III with the wording rules, time it, and build its audio: this is also the first Uzbek lesson whose narrator gives commands in English ("Say, …"). Then choose between translating in Claude sessions at no extra cost and the paid batch run (about 10 USD, about an hour).

Also settle how quality is checked without listening to 90 lessons: which automatic checks run on every lesson (leftover narrator speech, missing or untranslated lines, long lines, unsure lines) and how many lessons the user samples by ear.

## Comments

**2026-12-14, progress (open: the user still has to listen and choose).** III_23 is the first Uzbek lesson whose narrator gives commands in English.

- **Translation in the session**: 131 lines, 4,400 Russian characters, 33 s by the clock from listing the lines to the saved file; every line covered. The seven repaired lessons average about 4,400 characters, so all 90 hold roughly 400,000 and would take about an hour of model time, spread over several sessions because of context size. No cost beyond the user's plan usage. One lesson is one measurement, so treat this as an estimate.
- **Audio**: `tools/out/uz_trial/Pimsleur_III_23.uz.uz_UZ-cv30fd02-medium.mp3`; voice 66 s, assembly 3 s, 1824 s → 1753 s including the cut site intro, no long lines. Not yet judged by ear.
- **Repair rules added while checking it** (`tools/proto_uz_repair2.py`): a Russian phrase right after an English command could be labelled English and stay in the audio ("Say, на шоссе" at 5:28 of the original); now corrected, and a phrase that sounds like neither language is cut at a breath and both halves judged again (5 splits in seven lessons). English lines that still sound Russian are listed as unsure: 2 in the seven lessons.
- **Assembly**: a click or breath of the narrator under 0.3 s right after a cut now goes with the line.
- **Automatic checks used here, proposed for every lesson**: every Russian line has a translation; no kept sound outside known lines is Russian; no cut runs through speech; no kept English phrase sounds Russian; lines over 1.5 times their length and unsure lines are listed.

## Answer

Agreed with the user on 2026-12-14, after being given III_23 to listen to ("Hammasiga ha").

1. **Translation** is done by Claude in sessions, as in the trial, not by the paid batch. It uses the user's plan and is spread over several sessions. Estimate from one timed lesson (33 s for 131 lines): about an hour of model time for 90.
2. **Checks on every lesson**; one that fails is not finished: every Russian line has a translation; no Russian speech is left in the audio; no cut runs through speech. Lines over 1.5 times their Russian length and unsure lines are listed.
3. **Listening**: the user checks six more lessons, two from each part, chosen from those with the most unsure lines. The rest are heard while learning, and a lesson with a mistake is rebuilt.
