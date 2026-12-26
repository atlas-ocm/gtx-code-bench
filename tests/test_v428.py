"""Offline consistency checks for the published GTX Code V4.28 aggregates."""

import csv
import json
import unittest
from decimal import Decimal
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "data" / "v4.28"


class V428Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads(
            (DATA / "results.json").read_text(encoding="utf-8"), parse_float=Decimal
        )
        with (DATA / "economics.csv").open(encoding="utf-8", newline="") as stream:
            cls.comparisons = list(csv.DictReader(stream))

    def test_workloads(self):
        # Each build ran two processes with five measured P3 repeats apiece.
        for arm in ("RA", "RB"):
            with self.subTest(arm=arm):
                run = self.results[arm]
                self.assertEqual(run["n"], 2 * 5)
                self.assertEqual(run["generated"], run["n"] * 256)
                self.assertEqual(run["fresh"], run["n"] * (7094 - 7089))
        for arm in ("LA", "LB"):
            with self.subTest(arm=arm):
                self.assertEqual(self.results[arm]["n"], 122)

    def test_ranges_and_counts(self):
        counts = (
            "n", "generated", "windows", "offered", "accepted",
            "exact", "functional", "fresh",
        )
        for arm, run in self.results.items():
            with self.subTest(arm=arm):
                self.assertGreater(run["wall"], 0)
                self.assertGreater(run["min"], 0)
                self.assertLessEqual(run["min"], run["median"])
                self.assertLessEqual(run["median"], run["peak"])
                for key in counts:
                    self.assertIs(type(run[key]), int, key)
                    self.assertGreaterEqual(run[key], 0, key)
                for key in ("exact", "functional"):
                    self.assertLessEqual(run[key], run["n"], key)
                self.assertLessEqual(run["accepted"], run["offered"])

    def test_draft_acceptance(self):
        for arm, run in self.results.items():
            with self.subTest(arm=arm):
                self.assertGreater(run["offered"], 0)
                percent = Decimal(100) * run["accepted"] / run["offered"]
                self.assertEqual(run["pct"], round(percent, 2))

    def test_tokens_per_window(self):
        for arm, run in self.results.items():
            with self.subTest(arm=arm):
                self.assertGreater(run["windows"], 0)
                tokens = Decimal(run["generated"]) / run["windows"]
                self.assertEqual(run["emitted"], round(tokens, 4))

    def test_throughput_deltas(self):
        rates = {}
        for row in self.comparisons:
            with self.subTest(change=row["change"]):
                before, after = Decimal(row["from"]), Decimal(row["to"])
                for label, rate in ((row["before"], before), (row["after"], after)):
                    # A run group can appear on either side of a comparison.
                    self.assertTrue(label.strip())
                    self.assertGreater(rate, 0)
                    self.assertEqual(rate, rates.setdefault(label, rate), label)
                self.assertEqual(Decimal(row["delta"]), after - before)

    def test_abba_medians_match(self):
        final = [row for row in self.comparisons if row["change"] == "Final ABBA"]
        self.assertEqual(len(final), 1)
        self.assertEqual(Decimal(final[0]["from"]), self.results["RA"]["median"])
        self.assertEqual(Decimal(final[0]["to"]), self.results["RB"]["median"])
