"""Synthetic tests for download_holdout_20.py: invented prices, stubbed git, no network."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

import download_holdout_20 as dh

TICKERS = [f"T{chr(65 + i)}{chr(65 + i)}" for i in range(20)]
COMMIT = "a" * 40


def fake_fetch(symbol):
    idx = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2025-12-31"], tz="America/New_York")
    return pd.DataFrame({"Open": [10.0, 10.5, 11.0], "High": [10.6, 10.9, 11.2], "Low": [9.9, 10.2, 10.8],
                         "Close": [10.4, 10.8, 11.1], "Adj Close": [9.0, 9.1, 9.2], "Volume": [100, 120, 90],
                         "Dividends": [0.0, 0.0, 0.1], "Stock Splits": [0.0, 0.0, 0.0]}, index=idx)


def git_ok(*args):
    return {"rev-list": COMMIT, "rev-parse": COMMIT, "status": ""}[args[0]]


class HoldoutGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.dev = base / "dev"
        self.dev.mkdir()
        (self.dev / "TAA_2006_2023.csv").write_text("date,Close\n2006-01-03,1\n")
        self.record = {"freeze_tag": "final-freeze-test", "freeze_commit": COMMIT, "setup_version": "v4-test",
                       "universe": TICKERS, "approved_by": ["M1", "M3"],
                       "development_raw_sha256": {"TAA_2006_2023.csv": hashlib.sha256((self.dev / "TAA_2006_2023.csv").read_bytes()).hexdigest()}}
        self.freeze = base / "freeze_record.json"
        self.freeze.write_text(json.dumps(self.record))
        self.access = base / "access.json"
        self.out = base / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def args(self, confirm=dh.CONFIRM_TEXT):
        return ["--freeze-record", str(self.freeze), "--dev-raw-dir", str(self.dev), "--confirm", confirm,
                "--access-record", str(self.access), "--output-dir", str(self.out)]

    def no_network(self, symbol):
        raise AssertionError("network must not be reached")

    def test_missing_freeze_record_blocks_before_network(self):
        self.freeze.unlink()
        with self.assertRaises(dh.GateError):
            dh.main(self.args(), fetch=self.no_network, git=git_ok)
        self.assertFalse(self.access.exists())

    def test_wrong_confirmation_blocks(self):
        with self.assertRaises(dh.GateError):
            dh.main(self.args("yes"), fetch=self.no_network, git=git_ok)

    def test_unfrozen_checkout_blocks(self):
        def git_dirty(*args):
            return " M setup.yaml" if args[0] == "status" else COMMIT
        with self.assertRaises(dh.GateError):
            dh.main(self.args(), fetch=self.no_network, git=git_dirty)
        self.assertFalse(self.access.exists())

    def test_changed_development_data_blocks(self):
        (self.dev / "TAA_2006_2023.csv").write_text("date,Close\n2006-01-03,2\n")
        with self.assertRaises(dh.GateError):
            dh.main(self.args(), fetch=self.no_network, git=git_ok)

    def test_missing_m3_approval_blocks(self):
        self.record["approved_by"] = ["M1"]
        self.freeze.write_text(json.dumps(self.record))
        with self.assertRaises(dh.GateError):
            dh.main(self.args(), fetch=self.no_network, git=git_ok)

    def test_single_use_and_adj_close_dropped(self):
        self.assertEqual(dh.main(self.args(), fetch=fake_fetch, git=git_ok), 0)
        receipt = json.loads(self.access.read_text())
        self.assertEqual(receipt["status"], "COMPLETE")
        self.assertEqual(receipt["success_count"], 20)
        saved = pd.read_csv(self.out / "TAA_2024_2025.csv")
        self.assertNotIn("Adj Close", saved.columns)
        with self.assertRaises(dh.GateError):
            dh.main(self.args(), fetch=self.no_network, git=git_ok)

    def test_dates_outside_window_are_recorded_as_errors(self):
        def late(symbol):
            frame = fake_fetch(symbol)
            frame.index = pd.DatetimeIndex(["2024-01-02", "2025-12-31", "2026-01-02"], tz="America/New_York")
            return frame
        self.assertEqual(dh.main(self.args(), fetch=late, git=git_ok), 1)
        receipt = json.loads(self.access.read_text())
        self.assertEqual(receipt["success_count"], 0)
        self.assertTrue(receipt["status"].startswith("INCOMPLETE"))


if __name__ == "__main__":
    unittest.main()
