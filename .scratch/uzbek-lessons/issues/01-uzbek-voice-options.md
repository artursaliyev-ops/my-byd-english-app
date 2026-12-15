# Find the Uzbek voices worth trying
Type: research
Status: resolved
Blocked by: 

## Question

AFK. Which text-to-speech services or local models can speak Uzbek (Latin script) well enough to replace a lesson narrator? From primary sources (official docs, model cards, pricing pages), compare candidates such as Azure Speech (uz-UZ), Google Cloud TTS, Yandex SpeechKit, ElevenLabs, OpenAI TTS, Meta MMS-TTS (uzb), Piper and any Uzbek-specific service: whether Uzbek is officially supported, voices (male/female), sample rate, price per million characters (our volume is about 600,000 characters), rate limits, whether SSML or speed control exists, how each handles an English word inside an Uzbek sentence, and licence terms for the generated audio. End with a shortlist of two or three to try by ear.

## Answer

Six options officially speak Uzbek: Azure Speech (`uz-UZ-MadinaNeural` female, `uz-UZ-SardorNeural` male), Google Gemini 3.8 Flash TTS through the Gemini API ("Northern Uzbek"), ElevenLabs v3/v4, Yandex SpeechKit (three female voices), Aisha AI (one female voice) and the free local Piper and MMS models. Google Cloud TTS's own voices and OpenAI TTS do not list Uzbek, and OpenAI's speech models shut down on 2027-01-06.

The whole job (about 600,000 characters) costs from nothing to about 50 USD on any of them: Azure about 9 USD, Gemini about 12 to 24 USD, Yandex about 29 USD, ElevenLabs about 48 USD, Aisha about 600,000 UZS.

Shortlist to try by ear: Azure Sardor/Madina, Gemini 3.8 Flash TTS, ElevenLabs Eleven v3. Only Azure has a documented male Uzbek voice with SSML speed control and 48 kHz output. How each says an English word inside an Uzbek sentence is not documented by anyone except Azure's multilingual voices; the listening test has to answer it.

Full comparison, sources and the list of unconfirmed points: [research/uzbek-voice-options.md](../research/uzbek-voice-options.md)
