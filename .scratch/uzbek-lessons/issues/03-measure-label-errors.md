# Measure the language-label errors in the transcripts
Type: task
Status: resolved
Blocked by: 

## Question

AFK. How many segments in `transcripts/*.json` carry the wrong `lang`, and how many mix both languages in one segment (a Russian sentence quoting an English word, or the reverse)? Count them across all 90 lessons with a script (character sets, a language detector), list typical cases, and say whether the errors can be fixed by rule or need a second pass. Record the counts and where the script and its output live.

## Answer

Measured 2026-12-14 over all 90 lessons. `lang` turns out to record which Whisper pass wrote the segment, not the language spoken, so it cannot be trusted at all. The text cannot be trusted either: the errors need a second pass over the audio, a rule on the text is not enough.

**By letters in the text** (`tools/label_stats.py`, all 34,270 segments):

| `lang` | letters | segments | characters | speech |
|---|---|---|---|---|
| en | Latin only | 12,397 | 253,026 | 5.5 h |
| ru | Cyrillic only | 12,698 | 391,466 | 10.0 h |
| ru | Latin only (English) | 8,068 | 159,290 | 3.8 h |
| ru | both | 964 | 42,351 | 1.2 h |
| ru | digits only | 143 | 406 | 0.05 h |

No `en` segment contains Cyrillic. The 964 mixed segments (median 10 per lesson, at most 38) split into 265 Russian sentences quoting an English word ("Обычно teacher относится к учителю в школе.") and 699 that hold two utterances in two languages ("Say. Извините, я опоздал.", "Живой. Listen and repeat."), which must be split before anything is voiced.

**By the audio itself** (`tools/label_audio_check.py`: Whisper's language detection on 20 Cyrillic-only and 20 mixed segments per lesson, and on every digits-only one):

| text | sampled | spoken in English | unsure |
|---|---|---|---|
| Cyrillic only | 1,800 | 272 (15.1%) | 33 |
| both | 886 | 134 (15.1%) | 34 |
| digits only | 143 (all) | 109 (76%) | 18 |

So about 15% of the segments that read as Russian (roughly 1,900 of 12,698, about 9.5% of their characters) are English speech that Whisper wrote down as a Russian translation: "Слушайте и повторите." for "Listen and repeat.", "Я люблю идти в фильмы." for "I like to go to the movies", "Севентин и два – это сколько?". All three parts are affected alike (73, 108 and 91 of 600), and only 3 lessons had none in their sample. The 15.1% carries about ±1.7 points of sampling error, and the detector itself is not perfect on clips under a second.

Really Russian speech is therefore about 10,800 segments and 350,000 characters, plus the Russian halves of the mixed segments: less than the 434,000 the map carries.

**Invented lines** also sit among the segments and must be dropped, not voiced: "Продолжение следует..." (27), "V省" (24), "Учители истории." (16, all in III_25), "© 2020, New Thinking Allowed Foundation" (1), and likely some of the 92 lone "Thank you." lines. A ripper's intro, "Школа разведчика spyenglish.ru и я, Игорь Серов…", opens 45 lessons of parts II and III.

**Facts for later tickets**
- Scripts: `tools/label_stats.py`, `tools/label_audio_check.py`. Output: `tools/out/label_stats.json`, `tools/out/label_audio_check.json` (`tools/out/` is gitignored).
- The audio check took 16 min for 2,829 clips, so checking every non-Latin `ru` segment (about 13,800) takes roughly 80 min on this machine.
- The app shows these same transcripts today, so the Russian player also displays a Russian translation where English is spoken.
