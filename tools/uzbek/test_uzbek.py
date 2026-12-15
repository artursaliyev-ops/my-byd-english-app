"""Run: tools/.venv/bin/python -m unittest discover tools/uzbek"""
import unittest

import numpy as np

import check
import lesson
import repair
import sound
import text

RATE = lesson.RATE


def tone(seconds, level=0.3):
    return (level * np.sin(np.arange(int(seconds * RATE)) * 0.1)).astype(np.float32)


def hush(seconds):
    return np.zeros(int(seconds * RATE), np.float32)


def line(start, end, lang, t="x"):
    return dict(start=start, end=end, text=t, lang=lang)


class FakeEar:
    """Says what it is told: [langs] maps a start time to log odds, every transcription is [t]."""

    def __init__(self, t="Русский текст"):
        self.t = t

    def transcribe(self, a, b, lang, pad=0.1):
        return (self.t if lang == "ru" else "English text"), -0.5

    def breath(self, a, b):
        return (a + b) / 2

    def hear(self, spans):
        return [4.0, -4.0]


class Text(unittest.TestCase):
    def test_quotes(self):
        self.assertTrue(text.quotes("Отрицательным эту фразу делает слово don't."))
        self.assertTrue(text.quotes("Back означает назад."))
        self.assertTrue(text.quotes("В дальнейшем употребляйте going back."))
        self.assertFalse(text.quotes("Say, на шоссе."))
        self.assertFalse(text.quotes("Слушайте. Can I get you"))
        self.assertFalse(text.quotes("Слушайте"))

    def test_split_command(self):
        self.assertEqual(text.split_command("Say, на шоссе."), ("Say,", "на шоссе."))
        self.assertIsNone(text.split_command("How do you say слово in English?"))
        self.assertIsNone(text.split_command("Слушайте."))


class Phrases(unittest.TestCase):
    def test_split_at_hushes_and_without_clicks(self):
        audio = np.concatenate([hush(1), tone(1), hush(.5), tone(1), hush(.1), tone(1), hush(.5), tone(.04), hush(2)])
        got = sound.phrases(sound.quiet_frames(audio, RATE))
        self.assertEqual(len(got), 2)
        self.assertAlmostEqual(got[0][0], 1, delta=.03)
        self.assertAlmostEqual(got[1][1], 4.6, delta=.03)


class Repair(unittest.TestCase):
    def run_repair(self, segments, P, raw, ear=None):
        return repair.repair(segments, P, ear or FakeEar(), raw)

    def test_phantom_is_dropped_and_missed_speech_added(self):
        S = [line(0, 1, "en", "Hello there"), line(3, 4, "en", "See you next time")]
        out, _, log = self.run_repair(S, [(0, 1), (6, 7)], [4, -4])
        self.assertEqual([(s["start"], s["lang"]) for s in out], [(0, "en"), (6, "ru")])
        self.assertIn("phantom", [x["action"] for x in log])

    def test_english_swallowed_by_a_russian_line_comes_back(self):
        S = [line(0, 5, "ru", "Как сказать, у меня нет денег?")]
        out, _, _ = self.run_repair(S, [(0.2, 1.2), (3, 5)], [4, -4])
        self.assertEqual([(s["start"], s["lang"]) for s in out], [(0.2, "en"), (3, "ru")])

    def test_russian_after_an_english_command(self):
        S = [line(0, 1.3, "ru", "Say, на шоссе.")]
        out, _, _ = self.run_repair(S, [(0, .44), (.68, 1.3)], [4, -.9])
        self.assertEqual([(s["lang"], s["text"]) for s in out], [("en", "Say,"), ("ru", "на шоссе.")])

    def test_quoted_english_stays_in_the_russian_line(self):
        S = [line(0, 3, "ru", "Отрицательным эту фразу делает слово don't.")]
        out, _, _ = self.run_repair(S, [(0, 2.2), (2.5, 3)], [-4, 4])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["end"], 3)

    def test_pause_inside_a_line_survives(self):
        S = [line(0, 6, "ru", "Отвечайте. У меня есть")]
        out, _, _ = self.run_repair(S, [(0, 1), (4, 6)], [-4, -4])
        self.assertEqual([(s["start"], s["end"]) for s in out], [(0, 1), (4, 6)])

    def test_jingle_goes(self):
        S = [line(0, 19, "ru", "Школа разведчика spyenglish.ru"), line(21, 24, "ru", "Семнадцатый урок курса")]
        self.assertEqual(repair.jingle_end(S), 19)
        out, _, _ = self.run_repair(S, [(21, 24)], [-4])
        self.assertEqual(len(out), 1)

    def test_fix_changes_the_line_and_settles_the_doubt(self):
        S, log = [line(5, 6, "ru", "Русский.")], [dict(action="unsure", start=5, end=6, lang="ru", text="Русский.")]
        left = repair.apply_fixes(S, [], log, [dict(start=5.0, lang="en", text="Russian.")])
        self.assertEqual((left, S[0]["lang"], S[0]["text"]), ([], "en", "Russian."))

    def test_fix_splits_a_line(self):
        S = [line(5, 7, "en", "Thanks."), line(8, 9, "en", "Yes.")]
        heard = [dict(start=5, end=5.5), dict(start=6, end=7), dict(start=8, end=9)]
        repair.apply_fixes(S, heard, [], [dict(start=5, end=5.5, lang="ru", text="а не")])
        self.assertEqual([(s["start"], s["end"], s["lang"], s["text"]) for s in S],
                         [(5, 5.5, "ru", "а не"), (6, 7, "en", "Thanks."), (8, 9, "en", "Yes.")])


    def test_fix_takes_a_piece_out_of_the_middle(self):
        S = [line(1, 4, "en", "Hello. Вместо. Thank you.")]
        heard = [dict(start=1, end=1.5), dict(start=2, end=2.5), dict(start=3, end=4)]
        repair.apply_fixes(S, heard, [], [dict(start=2, end=2.5, lang="ru", text="вместо", before="Hello.", after="Thank you.")])
        self.assertEqual([(s["start"], s["end"], s["lang"], s["text"]) for s in S],
                         [(1, 1.5, "en", "Hello."), (2, 2.5, "ru", "вместо"), (3, 4, "en", "Thank you.")])

class Lesson(unittest.TestCase):
    def setUp(self):
        # English 0-1, Russian 2-3, pause, English 5-6, Russian 6.1-7, end 8
        self.audio = np.concatenate([tone(1), hush(1), tone(1), hush(2), tone(1), hush(.1), tone(.9), hush(1)])
        self.S = [line(0, 1, "en"), line(2, 3, "ru"), line(5, 6, "en"), line(6.1, 7, "ru")]
        self.quiet = sound.quiet_frames(self.audio, RATE)

    def build(self, **kw):
        return lesson.assemble(self.audio, self.S, {1: "bir", 3: "ikki"}, {1: tone(2), 3: tone(.5)}, self.quiet, **kw)

    def test_cuts_never_touch_english(self):
        c = lesson.cuts(self.S, self.quiet, 8)
        self.assertGreater(c[1][0], 1)
        self.assertLess(c[1][1], 5)
        self.assertGreaterEqual(c[3][0], 6)

    def test_pause_after_the_uzbek_line_keeps_its_length(self):
        _, out, taken, _ = self.build()
        self.assertAlmostEqual(out[2]["start"] - out[1]["end"], 5 - taken[1][1], delta=.02)

    def test_transcript_matches_the_audio(self):
        full, out, _, _ = self.build()
        en = out[2]
        self.assertGreater(sound.rms(full[int((en["start"] + .05) * RATE):int((en["end"] - .05) * RATE)]), .1)
        self.assertLess(sound.rms(full[int((en["start"] - .5) * RATE):int((en["start"] - .05) * RATE)]), .01)
        self.assertEqual(check.order_failures(out, len(full) / RATE), [])
        self.assertEqual((out[1]["lang"], out[1]["src_start"]), ("uz", 2))

    def test_jingle_is_cut(self):
        S = [line(2, 3, "ru"), line(5, 6, "en")]
        full, out, _, _ = lesson.assemble(self.audio, S, {0: "bir"}, {0: tone(1)}, self.quiet, cut_start=1.5)
        self.assertAlmostEqual(out[0]["start"], .46, delta=.03)
        self.assertGreater(sound.rms(full[int((out[1]["start"] + .05) * RATE):int((out[1]["end"] - .05) * RATE)]), .1)

    def test_click_after_the_line_goes_with_it_but_english_does_not(self):
        audio = np.concatenate([hush(1), tone(1), hush(.2), tone(.1), hush(1), tone(1), hush(2)])
        q = sound.quiet_frames(audio, RATE)
        self.assertGreater(lesson.absorb(q, 2.06, 3.2), 2.3)
        self.assertEqual(lesson.absorb(q, 2.06, 2.25), 2.06)


class Checks(unittest.TestCase):
    def test_untranslated_and_stale(self):
        S = [line(1, 2, "ru", "Да")]
        self.assertEqual(check.text_failures([dict(start=1, ru="Да", uz="Ha")], S), [])
        self.assertEqual(len(check.text_failures([dict(start=1, ru="Да", uz=None)], S)), 1)
        self.assertEqual(len(check.text_failures([dict(start=1, ru="Да", uz="Да")], S)), 1)
        self.assertEqual(len(check.text_failures([dict(start=1, ru="Нет", uz="Ha")], S)), 1)

    def test_sentence_kept_whole_in_both_halves(self):
        S = [line(1, 2, "ru", "Мы хотим."), line(2.2, 2.6, "ru", "Мы хотим."), line(9, 10, "ru", "Мы хотим.")]
        self.assertEqual(len(check.repeated_lines(S)), 1)

    def test_cut_through_speech(self):
        q = sound.quiet_frames(np.concatenate([hush(1), tone(2), hush(1)]), RATE)
        self.assertEqual(check.cut_failures({0: (.95, 3.05)}, q, []), [])
        self.assertEqual(len(check.cut_failures({0: (.95, 2.0)}, q, [])), 1)
        self.assertEqual(check.cut_failures({0: (.95, 2.0)}, q, [2.0]), [])

    def test_speech_left_outside_the_lines(self):
        S = [line(0, 1, "en"), line(2, 3, "ru")]
        self.assertEqual(check.uncovered([(0, 1), (2, 3), (4, 5)], {1: (1.9, 3.1)}, S, 0), [(4, 5)])

    def test_phrase_partly_cut_and_partly_english_is_covered(self):
        S = [line(0, 3, "ru"), line(3, 4, "en"), line(5, 5.5, "en")]
        self.assertEqual(check.uncovered([(0, 4), (5, 7)], {0: (0, 3)}, S, 0), [(5.61, 7.0)])

    def test_kept_phrase_that_sounds_russian(self):
        heard = [dict(start=1, end=2, lang="en", raw=-2), dict(start=3, end=4, lang="ru", raw=-4)]
        self.assertEqual(len(check.russian_left(heard, [])), 1)
        self.assertEqual(check.russian_left(heard, [dict(start=1, ok=True)]), [])


if __name__ == "__main__":
    unittest.main()
