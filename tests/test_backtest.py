from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etfmom.backtest import BacktestConfig, run_backtest, top_n_weights
from etfmom.costs import trade_cost

PANEL = Path(__file__).resolve().parents[1] / "data" / "processed" / "panel.parquet"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]
NO_FRICTION = dict(half_spread_bp=0.0, commission_per_share=0.0, vol_gate=False, kill_switch=False)


def panel_from_returns(rets: dict, start="2015-01-01", cash_rate=0.0) -> pd.DataFrame:
    n = len(next(iter(rets.values())))
    dates = pd.bdate_range(start, periods=n)
    rows = []
    for s in SYMBOLS:
        r = np.asarray(rets.get(s, np.zeros(n)), dtype=float).copy()
        r[0] = np.nan
        opens = 100 * np.cumprod(1 + np.nan_to_num(r))
        rows.append(pd.DataFrame({"date": dates, "symbol": s, "ret_oo": r, "open": opens, "cash_rate": cash_rate}))
    return pd.concat(rows, ignore_index=True)


def month_ends(panel):
    d = pd.DatetimeIndex(sorted(panel.date.unique()))
    return pd.DatetimeIndex(pd.Series(d, index=d).groupby(d.to_period("M")).max().to_numpy())


def test_top_n_weights_only_positive_scores():
    w = top_n_weights(pd.Series([0.3, -0.1, 0.2, np.nan, 0.05], index=SYMBOLS))
    assert w.to_dict() == {"SPY": 0.5, "QQQ": 0.0, "IEF": 0.5, "TLT": 0.0, "GLD": 0.0}
    w = top_n_weights(pd.Series([0.3, -0.1, -0.2, -1, -0.5], index=SYMBOLS))
    assert w.sum() == 0.5  # only one positive -> 50% cash


def test_buy_and_hold_matches_compounded_open_returns():
    rng = np.random.default_rng(0)
    rets = {s: rng.normal(0.0005, 0.01, 130) for s in SYMBOLS}
    panel = panel_from_returns(rets)
    me = month_ends(panel)
    scores = pd.DataFrame(0.0, index=me, columns=SYMBOLS)
    scores[["SPY", "TLT"]] = [1.0, 0.5]
    res = run_backtest(panel, scores, BacktestConfig(**NO_FRICTION))
    p = res.periods.iloc[0]
    dates = pd.DatetimeIndex(sorted(panel.date.unique()))
    e, end = dates.get_loc(p.fill), dates.get_loc(p.end)
    spy = np.prod(1 + rets["SPY"][e + 1:end + 1]); tlt = np.prod(1 + rets["TLT"][e + 1:end + 1])
    assert p.gross_ret == pytest.approx(0.5 * spy + 0.5 * tlt - 1, rel=1e-10)
    assert p.fill == dates[dates.get_loc(p.decision) + 1]  # fill at the NEXT session's open


def test_signal_change_on_decision_day_is_not_traded_before_next_open():
    rets = {s: np.zeros(70) for s in SYMBOLS}
    panel = panel_from_returns(rets)
    me = month_ends(panel)
    d0 = me[0]
    dates = pd.DatetimeIndex(sorted(panel.date.unique()))
    i = dates.get_loc(d0)
    rets["QQQ"][i + 1] = 0.10  # jump realised from open(d0) to open(d0+1): before our fill
    panel = panel_from_returns(rets)
    scores = pd.DataFrame(0.0, index=me, columns=SYMBOLS); scores["QQQ"] = 1.0
    res = run_backtest(panel, scores, BacktestConfig(**NO_FRICTION))
    assert res.periods.iloc[0].gross_ret == pytest.approx(0.0, abs=1e-12)


def test_costs_charged_on_turnover():
    rets = {s: np.zeros(90) for s in SYMBOLS}
    panel = panel_from_returns(rets)
    me = month_ends(panel)
    scores = pd.DataFrame(0.0, index=me, columns=SYMBOLS)
    scores.iloc[0, :2] = 1.0
    scores.iloc[1:, 2:4] = 1.0
    res = run_backtest(panel, scores, BacktestConfig(half_spread_bp=5, commission_per_share=0.0,
                                                    vol_gate=False, kill_switch=False))
    assert res.periods.turnover.tolist()[:2] == [1.0, 2.0]
    assert res.periods.cost.tolist()[:2] == pytest.approx([1.0 * 5e-4, 2.0 * 5e-4])
    assert trade_cost({"SPY": 0.5}, {}, {"SPY": 100.0}, half_spread_bp=0) == pytest.approx(0.5 * 0.0035 / 100)


def test_vol_gate_halves_exposure():
    panel = panel_from_returns({s: np.zeros(70) for s in SYMBOLS})
    me = month_ends(panel)
    scores = pd.DataFrame(1.0, index=me, columns=SYMBOLS)
    pct = pd.Series(0.9, index=me)
    cfg = BacktestConfig(half_spread_bp=0, commission_per_share=0, kill_switch=False)
    assert run_backtest(panel, scores, cfg, spy_rvol_pct=pct).periods.exposure.iloc[0] == 0.5
    assert run_backtest(panel, scores, cfg, spy_rvol_pct=pct * 0.5).periods.exposure.iloc[0] == 1.0


def test_kill_switch_uses_only_past_nav_and_exits():
    n = 200
    rets = {s: np.zeros(n) for s in SYMBOLS}
    panel = panel_from_returns(rets)
    me = month_ends(panel)
    dates = pd.DatetimeIndex(sorted(panel.date.unique()))
    # crash spread over the first holding month: -25% on SPY and QQQ
    e = dates.get_loc(me[0]) + 1
    for s in ("SPY", "QQQ"):
        rets[s][e + 2:e + 12] = (0.75 ** 0.1) - 1
    panel = panel_from_returns(rets)
    scores = pd.DataFrame(0.0, index=me, columns=SYMBOLS); scores[["SPY", "QQQ"]] = 1.0
    cfg = BacktestConfig(half_spread_bp=0, commission_per_share=0, vol_gate=False, ks_cooldown=3)
    p = run_backtest(panel, scores, cfg).periods
    assert p.kill_switch.iloc[0] == "normal"
    assert p.kill_switch.iloc[1] == "exit" and p.exposure.iloc[1] == 0
    assert p.kill_switch.iloc[2:4].tolist() == ["cooldown", "cooldown"]
    assert p.exposure.iloc[4] == 1.0  # back in the market after 3 cash rebalances


@pytest.mark.skipif(not PANEL.exists(), reason="run scripts/build_dataset.py first")
def test_real_backtest_never_holds_into_2024():
    panel = pd.read_parquet(PANEL)
    me = month_ends(panel)
    scores = pd.DataFrame(1.0, index=me[me >= "2023-01-01"], columns=SYMBOLS)
    res = run_backtest(panel, scores)
    assert res.periods["end"].max() <= pd.Timestamp("2023-12-29")
    assert res.periods["decision"].max() == pd.Timestamp("2023-10-31")
