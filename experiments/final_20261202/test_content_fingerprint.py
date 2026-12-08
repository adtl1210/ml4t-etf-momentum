"""Synthetic tests for content_fingerprint.py (invented data only)."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

import content_fingerprint as cf


def frame():
    return pd.DataFrame({
        "date": pd.to_datetime(["2020-01-02", "2020-01-02", "2020-01-03", "2020-01-03"]),
        "symbol": ["AAA", "BBB", "AAA", "BBB"],
        "close": [100.1, 50.25, 101.3, 49.75],
        "volume": [1000, 2000, 1500, 2500],
    })


class FingerprintTests(unittest.TestCase):
    def write(self, df, name):
        path = Path(self.tmp.name) / name
        df.to_parquet(path, index=False) if name.endswith(".parquet") else df.to_csv(path, index=False)
        return path

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_row_and_column_order_do_not_matter(self):
        a = cf.fingerprint(self.write(frame(), "a.parquet"))
        shuffled = frame().iloc[[3, 1, 0, 2]][["volume", "close", "symbol", "date"]]
        b = cf.fingerprint(self.write(shuffled, "b.parquet"))
        self.assertEqual(a["content_sha256_exact"], b["content_sha256_exact"])

    def test_parquet_and_csv_with_same_values_match(self):
        a = cf.fingerprint(self.write(frame(), "a.parquet"))
        b = cf.fingerprint(self.write(frame(), "b.csv"))
        self.assertEqual(a["content_sha256_rounded12"], b["content_sha256_rounded12"])

    def test_tiny_float_noise_is_absorbed_only_by_rounded_hash(self):
        noisy = frame()
        noisy.loc[0, "close"] += 6e-14
        a = cf.fingerprint(self.write(frame(), "a.parquet"))
        b = cf.fingerprint(self.write(noisy, "b.parquet"))
        self.assertNotEqual(a["content_sha256_exact"], b["content_sha256_exact"])
        self.assertEqual(a["content_sha256_rounded12"], b["content_sha256_rounded12"])

    def test_real_change_is_detected_and_named(self):
        changed = frame()
        changed.loc[2, "close"] = 101.31
        a = {"environment": {}, "tables": [cf.fingerprint(self.write(frame(), "x.parquet"))]}
        b_path = Path(self.tmp.name) / "other"
        b_path.mkdir()
        changed.to_parquet(b_path / "x.parquet", index=False)
        b = {"environment": {}, "tables": [cf.fingerprint(b_path / "x.parquet")]}
        report = cf.compare(a, b)
        self.assertEqual(report["tables"][0]["status"], "DIFFERENT")
        self.assertEqual(report["tables"][0]["columns_differing_at_12_digits"], ["close"])

    def test_refuses_holdout_dates(self):
        late = frame()
        late.loc[3, "date"] = pd.Timestamp("2024-01-02")
        with self.assertRaises(ValueError):
            cf.fingerprint(self.write(late, "late.parquet"))


if __name__ == "__main__":
    unittest.main()
