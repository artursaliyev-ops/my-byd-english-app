# Translation engine for the Russian lines (ru → uz, Latin script)

Researched 2026-12-14 for [issue 02](../issues/02-translation-engine.md). All prices are list prices in USD read on that date. Anything marked **unconfirmed** could not be verified from a primary source.

## Short answer

Use **Claude Opus 5.5 through the Message Batches API**, one request per lesson, with a fixed glossary of the repeated cues in the system prompt. Expected cost for all 90 lessons is about **$10** (plan for up to $25); expected run time is **about an hour, at most 24 hours**. Translate the trial lesson a second time with **Google Cloud Translation** (free at that size) so the user can compare the two by ear and eye, because no published evaluation of Russian → Uzbek exists for any of these engines.

## What the job looks like (measured from `transcripts/*.json`)

- 21,873 segments are labelled `ru`, 593,513 characters. 16,237 of them are distinct texts.
- **8,211 of those segments (159,696 characters) contain no Cyrillic at all.** They are English text under a `ru` label: "Listen and repeat." (167 times), "Say." (111), "Ask." (49), and many English practice phrases. They are spread over all three parts (I: 3,019, II: 2,085, III: 3,107). This is far larger than the "some lines" in the map's known risk, and the pipeline must decide what these are before translating (true English audio, or Russian speech that Whisper wrote down in English).
- The segments that do contain Cyrillic: 13,662 segments, 433,817 characters, 11,319 distinct texts.
- 896 segments mix Cyrillic with Latin-script words (Russian narration quoting English).
- 12,397 segments are labelled `en`, 253,026 characters. They are not translated but are useful as context.
- Median `ru` line length is 24 characters. A machine translation engine sees each such line alone, with no lesson context.

The cost figures below use the full 594,000 characters as an upper bound.

## Comparison

| | Claude (Opus 5.5, batch) | Google Cloud Translation | Azure Translator | Yandex Translate | DeepL API |
|---|---|---|---|---|---|
| Uzbek officially supported | No per-language list. Docs say Claude works in "most world languages"; Uzbek is not in the published benchmark table [1] | Yes: `uz` for NMT and for the Translation LLM; any listed language to any other [2] | Yes: "Uzbek (Latin)" `uz` for text translation. Not for Custom Translator, not for LLM translation [3] | Yes: `uz` and `uzbcyr` (Cyrillic) [4] | **Unconfirmed.** Not in the published OpenAPI language enums [5]; the live language table would not load [6] |
| Published ru → uz quality | None found | None found | None found | None found | None found |
| Price for 594k chars | about $10 (estimate, see below) [7] | NMT: about $1.90 after the 500k free characters ($11.90 without). Translation LLM: about $12 ($10/M in + $10/M out) [8] | $0 on the free tier (2M chars/month); $5.94 on S1 at $10/M [9][10] | about $2.44 + VAT ($4.10/M) [11] | unconfirmed |
| Limits that matter | 100,000 requests or 256 MB per batch; results kept 29 days [12] | 30K code points per request (5K recommended); 6M chars/minute for NMT [13] | 50,000 chars and 1,000 array elements per request; free tier 2M chars/hour, S1 40M/hour [10] | 1M chars/hour, 20 calls/second (**unconfirmed**: read from a search result of the official limits page, the page itself returned 404) | unconfirmed |
| Run time for our volume | Most batches finish within 1 hour; hard limit 24 hours [12] | minutes | about 20 minutes on the free tier's even-rate rule, minutes on S1 [10] | about 40 minutes at the hourly quota (unconfirmed, as above) | unconfirmed |
| Keep quoted English untouched | By instruction, and it sees which neighbouring lines are English | Glossary entry mapping a term to itself [14]; no way to say "leave all English alone" | `notranslate` / `translate="no"` tags, HTML mode only, and we must tag the English spans ourselves [15] | No documented mechanism found | unconfirmed |
| One fixed wording for repeated cues | Glossary in the system prompt, same for every lesson | Glossaries work with NMT and the Translation LLM; "contextual glossary" only with the Translation LLM [14]. ru → uz glossary pair **unconfirmed** | Dynamic dictionary requires English as one side of the pair, so not ru → uz [16]. Custom Translator does not list Uzbek [3] | Glossaries passed per request (max 50 pairs), only for some language pairs; the list of word-form-aware glossary languages has `kk`, `tr`, `tt`, not `uz` [17]. ru → uz **unconfirmed** | Beta languages have no glossary (search result of the DeepL changelog, **unconfirmed**) |

## Quality evidence

No primary source evaluates Russian → Uzbek for any current engine. The nearest evidence:

- **WMT24++** (Google, 2025) compared Google Translate, DeepL, Microsoft and Yandex against LLMs on 55 English → X languages. It found that "LLMs are the best-performing MT systems in all 55 languages", with OpenAI o1, Claude 3.5 Sonnet and Gemini 1.5 Pro on top for every language. Uzbek is not one of the 55 (Turkish is); the source language is English, not Russian; the models are two generations old; the authors note the comparison may be unfair to the smaller, faster MT services [18].
- A WMT 2025 paper on **Southern Uzbek** found Gemini 2.0 Flash and Claude Sonnet 4 far ahead of Google Translate and NLLB when writing standard (Northern) Uzbek, but from a sister dialect, not from Russian [19].
- Anthropic's own multilingual table has no Uzbek or other Turkic language. Lower-resource languages there (Swahili, Yoruba) score 96 to 98% of English on Opus 5.5 and noticeably lower on Haiku 5.5 (94%, 87%), which argues against the cheapest model for a lower-resource language [1].

So the direction of the evidence favours a frontier LLM, but for our pair it is an inference. The trial lesson judged by the user is the real test.

Other LLMs: nothing found shows Gemini or GPT to be clearly better at Uzbek than Claude, so they were not costed.

## Why an LLM fits this job beyond raw quality

- **Context.** Lines are short (median 24 characters) and depend on the dialogue around them. One request can carry the whole lesson, English lines included, so "Спросите её" is translated knowing who "her" is. MT engines translate each line alone.
- **The mislabelled lines.** 8,211 `ru` segments are English. An MT engine told "Russian → Uzbek" will translate or mangle them. Claude can be told to return a line unchanged when it is English, though the pipeline should filter these by script first rather than rely on that.
- **Rules.** "Keep Latin-script English words exactly as written", "always translate Слушайте as Tinglang", "write Uzbek in Latin script with oʻ and gʻ" are instructions an LLM follows and an MT engine has no slot for. Azure's and Yandex's term features do not cover ru → uz [16][17].

## How to run it on Claude

- Model `claude-opus-5-5`: $4 / $20 per million tokens, half that in a batch ($2 / $10) [7].
- One batch of 90 requests, one per lesson (far below the 100,000-request limit) [12]. Each request: the shared system prompt (rules + glossary), then the lesson's segments in order with id, language label and text; ask for id → Uzbek text for the Russian segments only.
- Keep the glossary of repeated cues ("Слушайте", "Скажите", "Спросите", "Повторите", "Попробуйте сказать", lesson intro and outro lines) in the system prompt, fixed after the user approves the wording on the trial lesson. Translating each distinct text once and reusing it (16,237 distinct of 21,873) also guarantees identical wording for identical lines.
- After the run, check mechanically: every id answered, every Latin-script word of a source line present unchanged in its translation, no Cyrillic left in the output.
- Prompt caching works inside batches and stacks with the batch discount, but hits are best-effort and the docs suggest the 1-hour cache for batches [12]. The minimum cacheable prefix on Opus 5.5 is 512 tokens [20]. For this job the saving is cents, so it is optional.
- Thinking cannot be turned off on Opus 5.5 and is billed as output; set effort explicitly (the skill reference suggests `low` or `medium` for routine work). `fallbacks` and `stream` are not accepted inside a batch [12].
- The Claude API has no free tier; the minimum credit purchase is $5 [7].

### Cost estimate (Claude)

Token counts are **estimates, not measured** with the token counting endpoint.

- Input: 847,000 characters of lesson text (594k `ru` + 253k `en` context) plus per-segment ids and a roughly 2,000-token system prompt per request: about 1.0M tokens.
- Output: about 600,000 characters of Uzbek plus ids, plus thinking: about 0.8M tokens.

| Model | Batch price (in / out per MTok) [7] | Estimated total |
|---|---|---|
| Claude Haiku 5.5 | $0.05 / $0.25 | about $0.25 |
| Claude Sonnet 5.5 | $1 / $5 | about $5 |
| **Claude Opus 5.5** | $2 / $10 | **about $10** |
| Claude Fable 5.2 | $4 / $20 | about $20 |

Without the batch discount the figures double. Allowing a factor of two for the token estimate and a re-run of some lessons, plan for **up to $25**. Per lesson that is about $0.11 (up to $0.28). Since every option costs less than a single hour of anyone's time, price should not decide the model; the trial lesson should.

### Run time

Anthropic states most batches finish in under 1 hour and expire unfinished after 24 hours [12]. Plan for **about an hour, worst case a day**. The trial lesson can be sent as an ordinary request and returns in a few minutes.

## Recommendation

1. Translate with **Claude Opus 5.5 via the Message Batches API**, one request per lesson, glossary in the system prompt. About **$10** (up to $25) and about **1 hour** (up to 24) for all 90 lessons.
2. For the trial lesson, also run **Google Cloud Translation NMT** on the same lines (6,500 characters, inside the 500,000 free characters per month [8]) and show both versions to the user. If Google reads better to a native ear, the whole job costs about $2 there and takes minutes, at the price of losing context, the English-line rule and a guaranteed glossary.
3. Before any engine runs, resolve the 8,211 Latin-only `ru` segments: they are 27% of the characters we were going to translate.

## Unconfirmed

- Russian → Uzbek quality of every engine: no published evaluation found.
- Claude token counts (and so the $10): estimated from character counts, not measured.
- DeepL: whether the API offers Uzbek at all, its price and its glossary support for Uzbek.
- Yandex: hourly quota and per-request size (official limits page returned 404), whether glossaries cover ru → uz, and whether an account can be opened from the user's country.
- Google: whether a glossary can be created for the ru → uz pair, and whether ru → uz is translated directly or through English (the docs do not say).
- Azure S1 price of $10/M comes from Azure's public retail price API (East US), because the pricing web page renders prices by script.

## Sources

1. Anthropic, Multilingual support: https://platform.claude.com/docs/en/build-with-claude/multilingual-support
2. Google Cloud Translation, Language support: https://docs.cloud.google.com/translate/docs/languages
3. Microsoft, Translator language support: https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support
4. Yandex Translate, Supported languages: https://aistudio.yandex.ru/docs/en/translate/concepts/supported-languages
5. DeepL API OpenAPI specification: https://developers.deepl.com/api-reference/openapi.yaml
6. DeepL, Languages supported: https://developers.deepl.com/docs/getting-started/supported-languages
7. Anthropic, Pricing: https://platform.claude.com/docs/en/about-claude/pricing
8. Google Cloud Translation pricing: https://cloud.google.com/translate/pricing
9. Azure Translator pricing: https://azure.microsoft.com/en-us/pricing/details/translator/ and the retail price API https://prices.azure.com/api/retail/prices
10. Microsoft, Translator service limits: https://learn.microsoft.com/en-us/azure/ai-services/translator/service-limits
11. Yandex Translate pricing: https://aistudio.yandex.ru/docs/en/translate/pricing
12. Anthropic, Batch processing: https://platform.claude.com/docs/en/build-with-claude/batch-processing
13. Google Cloud Translation quotas: https://docs.cloud.google.com/translate/quotas
14. Google Cloud Translation glossaries: https://docs.cloud.google.com/translate/docs/advanced/glossary
15. Microsoft, Prevent content translation: https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/how-to/prevent-translation
16. Microsoft, Dynamic dictionary: https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/how-to/use-dynamic-dictionary
17. Yandex Translate, Glossaries: https://aistudio.yandex.ru/docs/en/translate/concepts/glossary
18. Deutsch et al., "WMT24++: Expanding the Language Coverage of WMT24 to 55 Languages & Dialects": https://arxiv.org/abs/2502.12404
19. "Filling the Gap for Uzbek: Creating Translation Resources for Southern Uzbek": https://arxiv.org/abs/2508.14586
20. Anthropic, Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
