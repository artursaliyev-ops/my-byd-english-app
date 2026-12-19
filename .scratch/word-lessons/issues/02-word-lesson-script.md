# Write the Word lesson script
Type: grilling
Status: resolved
Blocked by: 

## Question

HITL. What exactly is said, in what order, for one word and for the Word lesson as a whole? Settle: the opening and closing lines; how the word is introduced (said twice slowly, spelled or not); what the Narrator's Uzbek explanation covers and how long it may be; how a word with several meanings, a phrasal verb or a fixed phrase is handled; the three example sentences (English → Uzbek → Speaking pause → English again, or another order); Speaking pause length; whether the word is repeated once more at the end of its block or the lesson ends with a quick review of all words; and the fixed Uzbek wording for repeated commands (reuse the Uzbek lessons' "siz", Latin script, fixed command list).

## Answer

Agreed with the owner on 2026-12-18. The Uzbek lessons' wording rules still hold ("siz", Latin script with proper oʻ/gʻ, fixed command list; see [Decide how the Uzbek narrator speaks](../../uzbek-lessons/issues/04-uzbek-wording.md)).

1. **Opening and closing**: the Narrator opens with one line, "Bu darsda 15 ta yangi soʻz oʻrganamiz." (words not listed), and closes with "Dars tugadi. Barakalla!"
2. **Each word, in order**:
   1. Narrator: "Yangi soʻz."
   2. The English word at normal speed.
   3. Narrator: "Tinglang va takrorlang."
   4. The word said slowly (the voice's speed setting).
   5. Speaking pause.
   6. The word again at normal speed.
   No spelling: the transcript shows how it is written.
3. **Narrator explanation**: 2–3 sentences, about 15 s. First the main meaning, then at most one useful note when there is one (which preposition it takes, which similar word it is confused with, everyday or formal). No grammar lectures. Then, briefly, the word's common forms in other word classes, as decided in point 9 of [Decide how a Word list is taken in](03-word-list-intake.md).
4. **One meaning per word**: the meaning given in the Word list, otherwise the most common one; other meanings get at most one sentence. A phrasal verb (`give up`) or fixed phrase (`by the way`) is taught as one word. All three examples use the taught meaning.
5. **Three examples, same order each time**: Narrator "Misol." → English sentence → Uzbek translation → Speaking pause (the learner repeats the English) → English sentence again.
6. **Speaking pause length**: 1.5 × the time the English being repeated takes to say, plus 1 s; at least 2.5 s for a single word, and never under 1 s so the app's `MIN_PAUSE_MS` sees it and Attempts work.
7. **Review at the end**: Narrator "Endi takrorlaymiz.", then for each word in lesson order: the Uzbek meaning as "…ni qanday aytasiz?" → Speaking pause → the English word. About 8 s a word.
8. **Pace**: sentences at the English voice's natural speed; only the slow word in step 2.4 is slowed.
9. **New fixed commands** added to the list: "Yangi soʻz.", "Misol.", "Endi takrorlaymiz.", "Dars tugadi." To be adjusted after the trial Word lesson is heard.
10. **Length target**: about 1 minute a word, so a 15-word Word lesson runs 15–20 min. If the trial feels long, the Narrator's explanation is cut first, never the examples.

**Changed by the owner on 2026-12-19, after listening**: Speaking pauses a little longer (1.5 × + 2 s, at least 3.5 s), and a breath before each new word (2.5 s) and each example (1.5 s), because the lesson moved on too quickly. This replaces the numbers in point 6; details in [the spec](../spec.md), section 5.
