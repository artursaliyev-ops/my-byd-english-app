# Decide how an Uzbek lesson's audio is put together
Type: grilling
Status: resolved
Blocked by: 01, 03, 08

## Question

HITL. How is the new timeline built? Where exactly the Russian speech is cut (Whisper's segment edges are rough), what happens to English words spoken inside a Russian sentence, how long the gap after an Uzbek line is when it sits before a Speaking pause, one Uzbek voice or two (the original has a narrator), loudness matching against the original English, the output format and bitrate, and how the new segment times are written back to the transcript.

## Answer

Agreed with the user on 2026-12-14. Facts checked first: the originals are mp3, mono, 22.05 kHz, 32 kbps; in I_01 the gap after a Russian line has a median of 0.65 s and is zero for a tenth of them.

1. **Principle**: the lesson is laid out again from start to end. English stretches are taken from the original unchanged, the silence between segments keeps its original length, and only each Russian stretch is replaced by its Uzbek recording.
2. **Cut point**: not at Whisper's timestamp but at the quietest point within ±0.25 s of it, with a 20 ms fade, so no Russian tail is left and no English onset is clipped. To be judged by ear on the trial lesson.
3. **An English word inside a narrator sentence** is spoken by the Uzbek voice as part of the sentence; nothing is spliced in from the original narrator. How a voice says English words is therefore a criterion when choosing it.
4. **Speaking pause**: the silence after an Uzbek line keeps exactly its original length, counted from where the Uzbek line ends.
5. **One voice**: a single male Uzbek narrator for the whole course; which one is chosen at the trial lesson.
6. **Loudness**: Uzbek recordings are matched to the level of the original Russian narrator in that lesson.
7. **Output**: mp3, mono, 22.05 kHz, 64 kbps (the English is encoded a second time, and 32 kbps would hurt it). About 14 MB a lesson, 1.3 GB for 90.
8. **Length**: no cap on speed or duration. An Uzbek recording more than 1.5 times as long as its Russian line is listed so the translation can be shortened, and each lesson's change in duration is reported.
9. **Uzbek transcript**: times follow the new audio and Uzbek lines carry `lang: "uz"`. Each keeps its original Russian text and original times beside it, for tracing errors and fixing translations.

**Amended 2026-12-14 by [Build one Uzbek trial lesson and judge it](06-trial-lesson.md):** point 2 (±0.25 s) left up to 0.7 s of Russian behind; the cut now follows the speech to where it really starts and stops. Point 5: the one voice for the whole course is Piper `uz_UZ-cv30fd02-medium`, almost certainly female; the user confirmed it knowing that.
