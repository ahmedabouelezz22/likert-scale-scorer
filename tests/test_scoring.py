import os
import tempfile
import unittest

from likert_scale_scorer import (
    cronbach_alpha,
    item_stats,
    read_responses,
    recode_reverse,
    subscale_mean,
)
from likert_scale_scorer.scoring import to_number

CSV_TEXT = """المشارك,سهولة,صعوبة,ثقة
1,5,2,4
2,4,2,5
3,5,1,4
4,3,3,3
"""


class ReadingTests(unittest.TestCase):
    def test_reads_numeric_columns(self):
        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(CSV_TEXT)
        try:
            rows = read_responses(path, ["سهولة", "صعوبة", "ثقة"])
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["سهولة"], 5.0)
        finally:
            os.unlink(path)

    def test_unknown_column_raises(self):
        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(CSV_TEXT)
        try:
            with self.assertRaises(ValueError):
                read_responses(path, ["غير موجود"])
        finally:
            os.unlink(path)

    def test_arabic_words_become_numbers(self):
        self.assertEqual(to_number("أوافق بشدة"), 5.0)
        self.assertEqual(to_number("محايد"), 3.0)

    def test_arabic_digits(self):
        self.assertEqual(to_number("٤"), 4.0)

    def test_out_of_range_is_missing(self):
        self.assertIsNone(to_number("9"))

    def test_blank_is_missing(self):
        self.assertIsNone(to_number(""))


class ReverseTests(unittest.TestCase):
    def test_reverse_five_point(self):
        self.assertEqual(recode_reverse([1, 2, 3, 4, 5]), [5, 4, 3, 2, 1])

    def test_reverse_keeps_missing(self):
        self.assertEqual(recode_reverse([1, None]), [5, None])

    def test_reverse_seven_point(self):
        self.assertEqual(recode_reverse([1, 7], 7), [7, 1])


class StatsTests(unittest.TestCase):
    def test_item_mean_and_sd(self):
        stats = item_stats([1, 2, 3])
        self.assertEqual(stats["n"], 3)
        self.assertEqual(stats["mean"], 2.0)
        self.assertEqual(stats["sd"], 1.0)

    def test_item_missing(self):
        stats = item_stats([1, None, 3])
        self.assertEqual(stats["n"], 2)
        self.assertEqual(stats["missing"], 1)

    def test_subscale_mean(self):
        rows = [{"a": 4.0, "b": 2.0}, {"a": 5.0, "b": 3.0}]
        stats = subscale_mean(rows, ["a", "b"])
        self.assertEqual(stats["mean"], 3.5)
        self.assertEqual(stats["n"], 2)

    def test_subscale_skips_incomplete_rows(self):
        rows = [{"a": 4.0, "b": 2.0}, {"a": 5.0, "b": None}]
        self.assertEqual(subscale_mean(rows, ["a", "b"])["n"], 1)


class AlphaTests(unittest.TestCase):
    def test_perfect_consistency(self):
        rows = [{"a": 1.0, "b": 2.0}, {"a": 2.0, "b": 3.0}, {"a": 3.0, "b": 4.0}]
        self.assertEqual(cronbach_alpha(rows, ["a", "b"]), 1.0)

    def test_no_variance_in_total(self):
        rows = [{"a": 3.0, "b": 3.0}, {"a": 3.0, "b": 3.0}]
        self.assertIsNone(cronbach_alpha(rows, ["a", "b"]))

    def test_needs_two_items(self):
        rows = [{"a": 1.0}, {"a": 2.0}]
        self.assertIsNone(cronbach_alpha(rows, ["a"]))

    def test_listwise_deletion(self):
        rows = [{"a": 1.0, "b": 2.0}, {"a": 2.0, "b": None}, {"a": 3.0, "b": 4.0}]
        self.assertEqual(cronbach_alpha(rows, ["a", "b"]), 1.0)


class CliTests(unittest.TestCase):
    def test_runs(self):
        from likert_scale_scorer.cli import main

        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(CSV_TEXT)
        try:
            code = main([path, "--items", "سهولة,صعوبة,ثقة", "--reverse", "صعوبة",
                         "--subscale", "الكل=سهولة,صعوبة,ثقة"])
            self.assertEqual(code, 0)
        finally:
            os.unlink(path)

    def test_reverse_item_must_be_an_item(self):
        from likert_scale_scorer.cli import main

        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(CSV_TEXT)
        try:
            self.assertEqual(main([path, "--items", "سهولة", "--reverse", "ثقة"]), 2)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
