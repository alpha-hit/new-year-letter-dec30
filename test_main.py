#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main

LETTER_DISTANCE = (
    "My dear son, another year turns and you are still so far "
    "away abroad. I hope that 2027 brings you home to visit us "
    "before my knee gives out entirely. Your mother keeps your "
    "room ready. I miss you every day. Love, Dad"
)
LETTER_HEALTH = (
    "Dear daughter, happy new year. The doctor says my blood "
    "pressure is better if I take my medicine and keep up my "
    "walks. I wish you every success in your new job in 2027. "
    "I am so proud of you. Father"
)
LETTER_GARDEN = (
    "Hello my boy, the garden survived the winter and the "
    "tomatoes are already planned. I pray that this year is "
    "kind to your studies at university. Come for tea when "
    "you can. Dad"
)


class TestCompose(unittest.TestCase):
    def test_echoes_specifics_distance(self):
        out = main.compose(LETTER_DISTANCE)
        self.assertLessEqual(len(out), main.MAX_CHARS)
        self.assertIn("2027", out)
        self.assertTrue("knee" in out or "home" in out)

    def test_echoes_specifics_health(self):
        out = main.compose(LETTER_HEALTH)
        self.assertLessEqual(len(out), main.MAX_CHARS)
        self.assertIn("2027", out)
        self.assertTrue(
            any(k in out for k in
                ("blood pressure", "medicine", "doctor", "proud")))

    def test_echoes_specifics_garden(self):
        out = main.compose(LETTER_GARDEN)
        self.assertLessEqual(len(out), main.MAX_CHARS)
        self.assertTrue(
            any(k in out for k in ("garden", "tomatoes", "tea")))

    def test_different_letters_different_comments(self):
        outs = {main.compose(x) for x in
                (LETTER_DISTANCE, LETTER_HEALTH, LETTER_GARDEN)}
        self.assertEqual(len(outs), 3)

    def test_deterministic(self):
        self.assertEqual(main.compose(LETTER_HEALTH),
                         main.compose(LETTER_HEALTH))

    def test_empty_fallback(self):
        self.assertEqual(main.compose(""), main.FALLBACK)
        self.assertEqual(main.compose("   "), main.FALLBACK)
        self.assertLessEqual(len(main.FALLBACK), main.MAX_CHARS)
        self.assertIn("Dad", main.FALLBACK)

    def test_json_unwrap(self):
        wrapped = json.dumps({"message": LETTER_HEALTH})
        self.assertEqual(main._unwrap(wrapped), LETTER_HEALTH)

    def test_long_letter_stays_in_limit(self):
        long_letter = (LETTER_DISTANCE + " ") * 40
        self.assertLessEqual(len(main.compose(long_letter)),
                             main.MAX_CHARS)


class TestCli(unittest.TestCase):
    def run_main(self, stdin_text, tmp):
        here = os.path.dirname(os.path.abspath(__file__))
        env = dict(os.environ, MAKEFUN_OUTPUT_DIR=tmp)
        env.pop("MAKEFUN_INPUT_DIR", None)
        return subprocess.run(
            [sys.executable, os.path.join(here, "main.py")],
            input=stdin_text, env=env, capture_output=True,
            text=True, check=True)

    def test_stdin_letter_written_and_printed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.run_main(LETTER_DISTANCE, tmp)
            printed = out.stdout.strip()
            self.assertLessEqual(len(printed), main.MAX_CHARS)
            with open(os.path.join(tmp, "entry.txt"),
                      encoding="utf-8") as fh:
                self.assertEqual(fh.read(), printed + "\n")

    def test_empty_stdin_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.run_main("", tmp)
            self.assertEqual(out.stdout.strip(), main.FALLBACK)


if __name__ == "__main__":
    unittest.main()
