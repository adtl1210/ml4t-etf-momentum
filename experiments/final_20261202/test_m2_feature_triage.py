"""Synthetic tests for m2_feature_triage.py (invented data only)."""
import unittest

import numpy as np
import pandas as pd

import m2_feature_triage as tr


def panel_and_features():
    dates = pd.bdate_range("2010-01-01", "2013-06-28")
    rng = np.random.default_rng(0)
    rows = []
    for k, symbol in enumerate(["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]):
        price = 100 * np.cumprod(1 + rng.normal(0.0003 * k, 0.01, len(dates)))
        for d, px in zip(dates, price):
            rows.append(dict(date=d, symbol=symbol, open=px, close=px, dividend=0.0, capital_gain=0.0, cash_rate=0.0))
    panel = pd.DataFrame(rows)
    month_ends = panel.groupby(panel.date.dt.to_period("M")).date.max().tolist()
    feats = panel[panel.date.isin(month_ends)][["date", "symbol"]].copy()
    feats["signal"] = feats.symbol.map({"AAA": 0, "BBB": 1, "CCC": 2, "DDD": 3, "EEE": 4, "FFF": 5}).astype(float)
    feats["market_state"] = 1.0
    return panel, feats


class TriageTests(unittest.TestCase):
    def test_uses_only_pre_2013_labels_and_flags_constant_features(self):
        panel, feats = panel_and_features()
        rows = {r["feature"]: r for r in tr.triage(panel, feats)}
        self.assertEqual(rows["market_state"]["verdict"], "NOT_RANKABLE_SAME_FOR_ALL_ETFS")
        self.assertLess(pd.Timestamp(rows["signal"]["last_decision"]), tr.FIRST_OUTER_DECISION)
        self.assertIn(rows["signal"]["verdict"], {"POSITIVE_CI_EXCLUDES_0", "NEGATIVE_CI_EXCLUDES_0", "INCONCLUSIVE_CI_INCLUDES_0"})

    def test_refuses_holdout_dates(self):
        panel, feats = panel_and_features()
        late = feats.iloc[[0]].copy()
        late["date"] = pd.Timestamp("2024-01-31")
        with self.assertRaises(ValueError):
            tr.triage(panel, pd.concat([feats, late]))


if __name__ == "__main__":
    unittest.main()
