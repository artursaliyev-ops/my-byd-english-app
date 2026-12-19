"""Run: tools/.venv/bin/python -m unittest tools.words.test_words"""
import copy
import unittest

import numpy as np

from . import check, script
from .script import RATE, Line, Pause


def word(en="avoid", **kw):
    return dict(en=en, uz="qochmoq", note="", explain="Biror narsadan qochmoq: [[avoid driving]].",
                forms=[dict(label="Ot shakli", en="avoidance")],
                examples=[dict(en=f"I {en} it {k}.", uz=f"Men bundan qochaman {k}.") for k in range(3)], **kw)


def lesson(n=3):
    return dict(number=7, title="Test", source="test", words=[word(f"word{k}") for k in range(n)])


def built(d):
    """Assemble with silent-free fake recordings: 0.1 s a character."""
    steps = script.plan(d)
    clips = {s: np.full(int(len(s.text) * 0.1 * RATE), 0.1, np.float32) for s in steps if isinstance(s, Line)}
    audio, segments = script.assemble(steps, clips)
    return steps, dict(duration=round(len(audio) / RATE, 2), segments=segments)


class Text(unittest.TestCase):
    def test_english_inside_uzbek(self):
        lines = script.uzbek("Keyingi feʼl ing oladi: [[avoid driving]].")
        self.assertEqual([(l.lang, l.text) for l in lines], [("uz", "Keyingi feʼl ing oladi:"), ("en", "avoid driving")])
        self.assertEqual(lines[0].gap, script.TIGHT)
        self.assertEqual(lines[-1].gap, script.GAP)

    def test_punctuation_between_english_parts_is_dropped(self):
        lines = script.uzbek("Bu [[hate]], [[dislike]] soʻzlaridan kuchli.")
        self.assertEqual([l.text for l in lines], ["Bu", "hate", "dislike", "soʻzlaridan kuchli."])

    def test_sth_and_sb_are_written_out(self):
        self.assertEqual(script.spoken(dict(en="follow sb on Twitter")), "follow somebody on Twitter")
        self.assertEqual(script.spoken(dict(en="be passionate about sth")), "be passionate about something")
        self.assertEqual(script.spoken(dict(en="look cheerful/tired", say="look cheerful, look tired")),
                         "look cheerful, look tired")


class Plan(unittest.TestCase):
    def test_five_pauses_a_word_each_before_english(self):
        steps = script.plan(lesson(4))
        self.assertEqual(sum(isinstance(s, Pause) for s in steps), 20)
        for a, b in zip(steps, steps[1:]):
            if isinstance(a, Pause):
                self.assertEqual((b.lang, b.text), ("en", a.repeat))

    def test_pause_length(self):
        self.assertEqual(script.pause_seconds(0.5), 3.5)
        self.assertEqual(script.pause_seconds(2.0), 5.0)

    def test_breath_before_new_word_and_example_is_heard_but_is_no_pause(self):
        steps = script.plan(lesson(2))
        clips = {s: np.full(int(len(s.text) * 0.1 * RATE), 0.1, np.float32) for s in steps if isinstance(s, Line)}
        audio, segments = script.assemble(steps, clips)
        lines = [s for s in steps if isinstance(s, Line)]
        for n, (line, seg) in enumerate(zip(lines, segments)):
            voice_start = seg["end"] - len(line.text) * 0.1
            if line.rest:
                self.assertEqual(line.lang, "uz")
                silent = audio[int((segments[n - 1]["end"] + 0.02) * RATE): int((voice_start - 0.02) * RATE)]
                self.assertFalse(silent.any())
                self.assertAlmostEqual(voice_start - segments[n - 1]["end"], line.rest, delta=0.03)
                self.assertLess(seg["start"] - segments[n - 1]["end"], 1.0)
        rests = {l.text: l.rest for l in lines}
        self.assertEqual((rests["Yangi soʻz."], rests["Misol."]), (script.WORD_BREAK, script.BREAK))


class Checks(unittest.TestCase):
    def test_built_lesson_passes(self):
        steps, t = built(lesson())
        self.assertEqual(check.lesson_failures(steps, t, t["duration"]), [])
        self.assertEqual(len(check.app_pauses(t["segments"])), 15)

    def test_changed_list_is_caught(self):
        d = lesson()
        steps, t = built(d)
        d2 = copy.deepcopy(d)
        d2["words"][0]["examples"][0]["en"] = "Something else."
        self.assertIn("the Word list changed after the build: run build again",
                      check.lesson_failures(script.plan(d2), t, t["duration"]))

    def test_long_gap_that_is_not_a_pause(self):
        steps, t = built(lesson(1))
        S = t["segments"]
        for s in S[1:]:
            s["start"] += 1.5
            s["end"] += 1.5
        t["duration"] += 1.5
        self.assertTrue(any("not Speaking pauses" in f for f in check.lesson_failures(steps, t, t["duration"])))

    def test_list_rules(self):
        d = lesson(16)
        d["words"][0]["uz"] = "o'rganmoq"
        del d["words"][1]["note"]
        d["words"][2]["examples"] = d["words"][2]["examples"][:2]
        bad = check.list_failures(d, 7)
        self.assertTrue(any("16 words" in b for b in bad))
        self.assertTrue(any("not '" in b for b in bad))
        self.assertTrue(any("no note" in b for b in bad))
        self.assertTrue(any("three examples" in b for b in bad))
        self.assertEqual(check.list_failures(lesson(), 7), [])
        self.assertTrue(check.list_failures(lesson(), 8))


if __name__ == "__main__":
    unittest.main()
