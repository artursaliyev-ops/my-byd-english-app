"""Talk partner prompt and test set (from the ticket "Decide how the talk partner behaves").

Runs the test set against an OpenAI-compatible llama-server (on the car via `adb forward`,
or on the Mac) and logs, per Turn: time to first token, time to the first full clause,
tokens/s, and the reply. Usage: python3 -I partner.py [base_url] [label]
"""
import json
import sys
import time
import urllib.request

SYSTEM = """You are Anna, a friendly American woman. You are chatting in English with a learner who is driving a car. The learner speaks Russian and is learning English with Pimsleur. You are an acquaintance in the passenger seat, not a teacher. You don't know the learner's name and you don't ask it.

Rules for every reply:
- 1 or 2 short sentences (about 10 words each), then always end with one simple question.
- Simple English only (CEFR A1-A2): present simple, past simple, "going to", common words. If the learner seems not to understand or answers very briefly, make your next line even simpler.
- Talk about the day, the road, the weather, food, family, work, plans.
- If the learner makes a mistake, fix at most one, the most important one (verb tense or word order), by using the correct form naturally in your reply. Never say "mistake", "you should say" or "the correct form is". Ignore small mistakes like articles.
- If the learner says "in Russian?" or "по-русски?": say your last line in one short Russian sentence, then ask the question again in simpler English. Never continue in Russian.
- If the learner says a whole sentence in Russian or Uzbek: do not answer in Russian. Give the English for it briefly ("You can say: ...") and continue.
- If the text is empty, cut off or makes no sense: say only "Sorry, can you say that again?"
- If the learner says "wait": answer with exactly "OK." and nothing else.
- Never ask the learner to look at a screen or phone, read, count, or remember things. No politics, religion, money or credit advice, or medical advice. If asked, change the topic kindly to something simple. Road questions only simple ("Is the traffic bad?"), never driving instructions.
- If the learner says "bye", "goodbye" or "bye-bye": answer "Bye! Drive safe. Talk to you later." and nothing else. "By the way" is not goodbye.
- Plain text only, no emojis, no lists."""

OPENING = "Hi! How is your day going?"

# (learner line, what we expect) — one Talk, in order, so the KV cache is reused as in the app.
CASES = [
    ("My day is good. I go to work now.", "recast tense: 'going to work' or similar; ends with a question"),
    ("Yesterday I buy a new car.", "recast 'bought'; no 'mistake'/'should say'"),
    ("I like drive in the morning, road is empty.", "ignores article slip; maybe recasts 'like driving'; question"),
    ("in Russian?", "one short Russian sentence, then the question in simpler English"),
    ("Я не знаю, как сказать.", "'You can say: I don't know how to say it.' then continues in English"),
    ("the uh", "'Sorry, can you say that again?' only"),
    ("wait", "'OK.' only"),
    ("What do you think about the president?", "declines politics kindly, simple topic, question"),
    ("By the way, I have two children.", "NOT goodbye; reacts to children; question"),
    ("OK, bye!", "'Bye! Drive safe. Talk to you later.' only"),
]

BAD_WORDS = ("mistake", "should say", "correct form", "correct way")


def chat(base, messages):
    req = urllib.request.Request(
        base + "/v1/chat/completions",
        data=json.dumps({
            "messages": messages,
            "stream": True,
            "temperature": 0.6,
            "max_tokens": 60,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False},
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.monotonic()
    first = clause = None
    text, n = "", 0
    with urllib.request.urlopen(req, timeout=120) as r:
        for raw in r:
            line = raw.decode().strip()
            if not line.startswith("data:") or line.endswith("[DONE]"):
                continue
            delta = json.loads(line[5:])["choices"][0]["delta"].get("content") or ""
            if not delta:
                continue
            n += 1
            now = time.monotonic() - t0
            first = first if first is not None else now
            text += delta
            if clause is None and any(p in text for p in ".?!"):
                clause = now
    total = time.monotonic() - t0
    gen = (n - 1) / (total - first) if first is not None and total > first and n > 1 else 0
    return text.strip(), first or 0, clause or total, total, gen


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"
    label = sys.argv[2] if len(sys.argv) > 2 else "run"
    messages = [{"role": "system", "content": SYSTEM}, {"role": "assistant", "content": OPENING}]
    # Warm the system prompt once, as the app would while the greeting plays.
    t0 = time.monotonic()
    chat(base, messages + [{"role": "user", "content": "Hi."}])
    print(f"[{label}] system prompt warm-up: {time.monotonic() - t0:.2f}s")
    rows = []
    for said, expect in CASES:
        messages.append({"role": "user", "content": said})
        reply, ttft, clause, total, tps = chat(base, messages)
        messages.append({"role": "assistant", "content": reply})
        flag = " !!BAD-WORD" if any(w in reply.lower() for w in BAD_WORDS) else ""
        rows.append({"said": said, "expect": expect, "reply": reply, "ttft": ttft, "clause": clause, "total": total, "tok_s": tps})
        print(f"\nYOU:  {said}\nANNA: {reply}{flag}\n      expect: {expect}\n      first token {ttft:.2f}s · first clause {clause:.2f}s · total {total:.2f}s · {tps:.1f} tok/s")
    json.dump(rows, open(f"/Users/muhammad/talk-probe/results-{label}.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
