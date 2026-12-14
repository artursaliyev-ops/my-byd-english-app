# Decide how the Uzbek narrator speaks
Type: grilling
Status: resolved
Blocked by: 

## Question

HITL. What are the rules for the Uzbek text? Address form (siz/sen), Latin script and its apostrophe letters (oʻ, gʻ), names of people and places, the fixed commands repeated in every lesson, and above all the lines where the Russian narrator explains English by comparing it with Russian (grammar notes, 'по-русски это…'): translate literally, or re-explain from an Uzbek speaker's point of view?

## Answer

Agreed with the user on 2026-12-14.

1. **Address**: the narrator says "siz" to the listener ("Ayting", "Soʻrang"), never "sen".
2. **Script**: Latin. The transcript stores oʻ and gʻ with the proper sign (ʻ, U+02BB); it is swapped for another character only in what is sent to a voice service that needs it.
3. **Fixed commands** are translated from one list, to be adjusted after the trial lesson is heard:

   | Russian | Uzbek |
   |---|---|
   | Слушайте | Tinglang |
   | Слушайте и повторяйте | Tinglang va takrorlang |
   | Скажите | Ayting |
   | Спросите | Soʻrang |
   | Попробуйте сказать | Aytib koʻring |
   | Ответьте | Javob bering |
   | Скажите ещё раз | Yana bir marta ayting |
   | Как вы скажете…? | …ni qanday aytasiz? |

4. **He and she**: Uzbek "u" hides the gender the English answer needs. Wherever gender decides the English answer, the prompt names it ("u ayol", "u kishi", "bu ayol", "bu yigit").
5. **Notes that explain English through Russian grammar** are re-explained for an Uzbek listener by meaning, not word for word: the Russian comparison is dropped or replaced by the matching Uzbek notion (a postposition or the "-da" suffix instead of a preposition).
6. **Style**: natural Uzbek, not a calque, on one condition: the prompt must lead to exactly one English answer (tense, number and negation kept exact).
7. **Names and places** are written and spoken the Uzbek way inside Uzbek sentences: "mister Jonson", "missis Borisova", "Nyu-York", "Vashington", "Moskva", "dollar".
8. **An English word inside an Uzbek sentence** keeps its English spelling and takes no suffix; the suffix goes on a following Uzbek word: "shoot soʻzi", "rather soʻzini ishlatib".

Not a choice but a constraint: the learner plays a Russian in the lessons ("I'm Russian", "Do you understand Russian?") and the English audio stays, so the Uzbek prompts keep "rus" and "rus tili"; they are not changed to "oʻzbek".
