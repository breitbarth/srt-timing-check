from pathlib import Path
import unittest
from srt_check import check, stamp


class Tests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list(check(Path("examples/clean.srt").read_text())), [])
        self.assertEqual(list(check(Path("examples/overlap.srt").read_text())),
                         [{"block": 2, "issue": "overlap", "with": 1}])

    def test_range(self):
        self.assertEqual(stamp("01:01:01,010"), 3661010)
        with self.assertRaises(ValueError):
            stamp("00:60:00,000")

    def test_timings(self):
        def issues(*pairs):
            text = "\n\n".join(f"{i}\n00:00:0{a},000 --> 00:00:0{b},000\nCaption"
                               for i, (a, b) in enumerate(pairs, 1))
            return list(check(text))
        self.assertEqual(issues((1, 8), (2, 3), (4, 5))[-1]["with"], 1)
        self.assertEqual(issues((2, 3), (1, 2))[0]["issue"], "out-of-order")
        self.assertEqual(issues((1, 1))[0]["issue"], "nonpositive-duration")

    def test_unsorted_disjoint_cues(self):
        text = "1\n00:00:08,000 --> 00:00:09,000\nA\n\n2\n00:00:01,000 --> 00:00:02,000\nB\n\n3\n00:00:03,000 --> 00:00:04,000\nC"
        self.assertEqual(list(check(text)), [{"block": 2, "issue": "out-of-order"}])

    def test_invalid(self):
        for text in ("", "1\nbad\nhello", "x\n1\n2"):
            with self.assertRaises(ValueError):
                list(check(text))
