# Find how to translate the Russian lines to Uzbek
Type: research
Status: resolved
Blocked by: 

## Question

AFK. Which engine should translate about 21,900 short Russian lesson lines (594,000 characters) into Uzbek (Latin script)? From primary sources, compare an LLM (Claude, with the batch API and prompt caching; others if clearly better at Uzbek) against machine translation services (Google Translate, Yandex Translate, Azure Translator, DeepL if it has Uzbek): official Uzbek support, any published ru→uz quality evidence, price for our volume, batch limits, and how each can be told to keep quoted English words untouched and keep one consistent wording for the phrases repeated across lessons ('Listen', 'Say', 'Ask'). End with a recommendation and an expected cost and run time.

## Answer

Use Claude Opus 5.5 through the Message Batches API: one request per lesson (so each short line is translated with its dialogue around it), with the rules and a fixed glossary of the repeated cues in the system prompt. Expected cost for all 90 lessons is about $10 (plan for up to $25; token counts are estimated, not measured) and the run takes about an hour, 24 hours at worst. Google, Azure and Yandex all support Uzbek and cost $0 to $12, but translate each line alone and have no "leave all English alone" control; Azure's and Yandex's term features do not cover Russian → Uzbek, and Google's glossary for that pair is unconfirmed. DeepL's Uzbek support could not be confirmed. No published Russian → Uzbek evaluation exists for any engine, so the trial lesson should be translated by both Claude and Google Translate (free at that size) for the user to compare.

Found on the way: 8,211 of the 21,873 segments labelled `ru` (160,000 of 594,000 characters) contain no Cyrillic; they are English text and must be sorted out before translation.

Details and sources: [research/translation-engine.md](../research/translation-engine.md)
