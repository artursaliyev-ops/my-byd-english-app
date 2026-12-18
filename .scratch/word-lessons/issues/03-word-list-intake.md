# Decide how a Word list is taken in
Type: grilling
Status: resolved
Blocked by: 

## Question

HITL. What does a Word list look like once normalised, and what decides what goes into it? Settle: the fields per word (English, Uzbek meaning, part of speech, the owner's own note); what happens when the owner sends only English words, or gives an Uzbek meaning that is off; how a long list is split and how each Word lesson is titled and numbered; what to do with a word already taught in an earlier Word lesson; and where the normalised Word lists are kept in the repo so a Word lesson can be rebuilt later.

## Answer

Agreed with the owner on 2026-12-18.

1. **Fields per word**: from the owner, the English word (required), the Uzbek meaning (optional) and the owner's note (optional, e.g. "the work meaning"). Written by Claude: the other word forms (point 9), the Narrator's explanation, and the three example sentences with their Uzbek translations. All of it sits in one file so the Word lesson can be rebuilt exactly.
2. **Only English given**: Claude picks the most common meaning without asking first; the owner hears it in the lesson.
3. **An owner's Uzbek meaning that looks wrong** is never changed silently: Claude asks in chat before building ("`fair` uchun 'yarmarka' deb yozilgan, 'adolatli' maʼnosini nazarda tutdingizmi?") and the owner decides. Nothing doubtful, nothing asked.
4. **Photos**: the list read from a photo is shown back to the owner and built only after they confirm it. Typed lists and tables go straight through.
5. **Splitting** (changed after the trial, see [Build one trial Word lesson and judge it](05-trial-word-lesson.md)): at most 15 words a Word lesson. A list from a book is split by its sections; a section over 15 words is split evenly, short sections stay on their own, owner's order kept (24 → 12 + 12). Originally: over 25 words, equal parts of 12–20.
6. **Title and number**: a running number plus a short English title, the owner's or else Claude's from the words: "07 · Car parts"; parts of a split list: "07 · Car parts 1", "08 · Car parts 2"; a book section keeps its name: "12 · 1.5 Grammar 1".
7. **A word taught before**: in the same meaning it is left out, and Claude says so in chat ("`borrow` 03-darsda bor edi, qoʻshmadim"); in another meaning it is taught as new. The owner can still ask for it to be added.
8. **Where kept**: one JSON file per Word lesson under `words/` at the repo root (`words/07-car-parts.json`), holding the owner's list as given and everything above. Audio stays out of git, like `sources/`.
9. **Other word forms** (owner's addition, amends point 3 of [Write the Word lesson script](02-word-lesson-script.md)): after the meaning, the Narrator briefly names the word's forms in other word classes where common ones exist: for a verb its noun and adjective, and so on. At most two forms, each said by the English voice after an Uzbek label ("Ot shakli:" → "decision", "Sifat shakli:" → "decisive"), with no examples. Short: it fits inside the explanation's budget, which is still cut first if the lesson runs long.
