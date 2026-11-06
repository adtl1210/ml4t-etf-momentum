"""Synthetic-only rehearsals for the existing development engine.

The fabricated years 2018–2020 are analogues, not ETF history. No file or
network data source is used and the real 2024–2025 holdout is never opened.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from etfmom.labels import compute_labels
from etfmom.backtest import MonthlyCashEngine
from etfmom.kill_switch import StrictKillSwitch
from etfmom.volatility_gate import fit_threshold, exposure_multiplier


def fake_monthly_panel():
    dates = pd.bdate_range('2018-01-01', '2020-12-31')
    panels = []
    for sym in ['FAKE_A', 'FAKE_B']:
        g = pd.DataFrame({'date': dates, 'symbol': sym, 'open': 100.0,
                          'dividend': 0.0, 'capital_gain': 0.0, 'cash_rate': 0.0})
        g.loc[g.date.eq(pd.Timestamp('2019-02-01')), 'dividend'] = 5.0
        g.loc[g.date.eq(pd.Timestamp('2019-02-15')), 'dividend'] = 2.0
        g.loc[g.date.eq(pd.Timestamp('2019-03-01')), 'dividend'] = 3.0
        panels.append(g)
    return pd.concat(panels, ignore_index=True)


def test_monthly_execution_and_ex_date_bounds():
    labels = compute_labels(fake_monthly_panel())
    row = labels[(labels.date == pd.Timestamp('2019-01-31')) & labels.symbol.eq('FAKE_A')].iloc[0]
    assert row.entry_date == pd.Timestamp('2019-02-01')
    assert row.label_end == pd.Timestamp('2019-03-01')
    assert row.target == pytest.approx(0.05)  # entry-date excluded; exit-date included


def test_strict_purge_and_end_boundary_on_fake_dates():
    labels = compute_labels(fake_monthly_panel())
    cutoff = pd.Timestamp('2020-01-01')
    train = labels[(labels.date < cutoff) & (labels.label_end < cutoff)]
    assert train.label_end.max() < cutoff
    assert not ((labels.date < cutoff) & (labels.label_end >= cutoff) & labels.index.isin(train.index)).any()
    last = labels[labels.date.dt.year.eq(2020)]
    assert last.label_end.max() <= pd.Timestamp('2020-12-31')
    assert last.date.max() == pd.Timestamp('2020-10-30')


def test_fake_year_first_open_uses_previous_year_decision():
    labels = compute_labels(fake_monthly_panel())
    row = labels[(labels.date == pd.Timestamp('2019-12-31')) & labels.symbol.eq('FAKE_A')].iloc[0]
    # The synthetic weekday calendar includes Jan 1; this is not an exchange calendar.
    assert row.entry_date == pd.Timestamp('2020-01-01')
    assert row.label_end == pd.Timestamp('2020-02-03')


def test_frozen_vol_gate_and_cash_assumption():
    q = fit_threshold([.10, .20, .30, .40, .50])
    assert q == pytest.approx(.42)
    assert exposure_multiplier(q, q) == 1.0
    assert exposure_multiplier(q + .01, q) == .5
    panel = fake_monthly_panel(); panel.loc[0, 'cash_rate'] = .01
    with pytest.raises(ValueError, match='cash0'):
        compute_labels(panel)


def test_development_labels_refuse_real_holdout_calendar():
    panel = fake_monthly_panel()
    panel.loc[0, 'date'] = pd.Timestamp('2024-01-02')
    with pytest.raises(ValueError, match='Holdout input refused'):
        compute_labels(panel)


def test_risk_state_latches_and_engine_blocks_buys_across_fake_year():
    check = StrictKillSwitch(100)
    assert check.observe_previous_close(85).stage == 3
    assert check.observe_previous_close(100).stage == 3
    dates = pd.bdate_range('2019-12-02', '2020-01-31')
    opening = np.where(dates >= pd.Timestamp('2019-12-23'), 65.0, 100.0)
    closing = np.where(dates >= pd.Timestamp('2019-12-20'), 65.0, 100.0)
    opening = np.where(dates >= pd.Timestamp('2020-01-06'), 100.0, opening)
    closing = np.where(dates >= pd.Timestamp('2020-01-06'), 100.0, closing)
    data = pd.DataFrame({'date': dates, 'ticker': 'FAKE_A', 'open': opening,
                         'close': closing, 'distribution': 0., 'adv20_shares': 1_000_000.})
    out = MonthlyCashEngine(data, dates[0], dates[-1]).run(
        {pd.Timestamp('2019-12-03'): {'FAKE_A': .5},
         pd.Timestamp('2020-01-07'): {'FAKE_A': .5}}, per_leg_bps=5., kill_switch=True)
    nav, trades = out['nav'], out['trades']
    reached = nav.loc[nav.risk_stage.eq(3), 'date'].min()
    assert reached < pd.Timestamp('2020-01-01')
    assert nav.loc[nav.date.eq('2020-01-07'), 'risk_stage'].iloc[0] == 3
    assert not ((trades.date >= reached) & trades.side.eq('BUY')).any()
    assert nav.loc[nav.date.eq('2020-01-07'), 'shares_FAKE_A'].iloc[0] > 0


def test_new_synthetic_account_starts_in_cash_without_carried_state():
    dates = pd.bdate_range('2019-01-02', periods=8)
    data = pd.DataFrame({'date': dates, 'ticker': 'FAKE_A', 'open': 100.,
                         'close': 100., 'distribution': 0., 'adv20_shares': 1_000_000.})
    out = MonthlyCashEngine(data, dates[0], dates[-1]).run({}, per_leg_bps=5., kill_switch=True)
    first = out['nav'].iloc[0]
    assert first['cash'] == 100000 and first['nav'] == 100000
    assert first['shares_FAKE_A'] == 0 and first['distribution_receivables'] == 0
    assert first['sale_receivables'] == 0 and first['risk_stage'] == 0


def test_existing_engine_needs_prior_close_seed_and_forces_last_open_exit():
    dates = pd.bdate_range('2019-12-30', '2020-01-15')
    seed, first_open, last = pd.Timestamp('2019-12-31'), pd.Timestamp('2020-01-01'), dates[-1]
    data = pd.DataFrame({'date': dates, 'ticker': 'FAKE_A', 'open': 100.,
                         'close': 100., 'distribution': 0., 'adv20_shares': 1_000_000.})
    signals = {first_open: {'FAKE_A': .5}}
    unseeded = MonthlyCashEngine(data, first_open, last).run(signals, per_leg_bps=5., kill_switch=True)
    # With no prior close in the engine, the first desired quantity is zero.
    assert len(unseeded['trades']) == 0
    seeded = MonthlyCashEngine(data, seed, last).run(signals, per_leg_bps=5., kill_switch=True)
    trades, nav = seeded['trades'], seeded['nav']
    assert ((trades.date == first_open) & trades.side.eq('BUY')).any()
    assert nav.loc[nav.date.eq(last - pd.offsets.BDay(1)), 'shares_FAKE_A'].iloc[0] > 0
    # Existing engine requests liquidation at the final session's open.
    assert ((trades.date == last) & trades.side.eq('SELL')).any()
    assert nav.loc[nav.date.eq(last), 'shares_FAKE_A'].iloc[0] == 0


def test_synthetic_seeded_first_open_and_no_forced_final_sale():
    dates = pd.bdate_range('2019-12-30', '2020-12-31')
    entry, end = pd.Timestamp('2020-01-01'), dates[-1]
    data = pd.DataFrame({'date': dates, 'ticker': 'FAKE_A', 'open': 100.,
                         'close': 100., 'distribution': 0., 'adv20_shares': 1_000_000.})
    data.loc[data.date.eq(end), 'close'] = 110.
    out = MonthlyCashEngine(data, entry, end).run(
        {entry: {'FAKE_A': .5}}, per_leg_bps=5., kill_switch=True,
        seed_previous_close=True, liquidate_at_end=False,
        expected_prior_session=pd.Timestamp('2019-12-31'))
    trades, nav = out['trades'], out['nav']
    assert nav.iloc[0]['prior_close_nav'] == 100000
    assert ((trades.date == entry) & trades.side.eq('BUY')).any()
    assert not ((trades.date == end) & trades.side.eq('SELL')).any()
    assert nav.iloc[-1]['shares_FAKE_A'] > 0
    assert nav.iloc[-1]['position_value'] == nav.iloc[-1]['shares_FAKE_A'] * 110.
    assert nav.iloc[-1]['nav'] == pytest.approx(nav.iloc[-1]['cash'] + nav.iloc[-1]['position_value'])


def test_seed_requires_a_complete_positive_prior_close():
    dates = pd.bdate_range('2019-12-30', '2020-01-03')
    data = pd.DataFrame({'date': dates, 'ticker': 'FAKE_A', 'open': 100.,
                         'close': 100., 'distribution': 0., 'adv20_shares': 1_000_000.})
    with pytest.raises(ValueError, match='prior-session'):
        MonthlyCashEngine(data, dates[0], dates[-1]).run({}, seed_previous_close=True)
    data.loc[data.date.eq(pd.Timestamp('2019-12-31')), 'close'] = np.nan
    with pytest.raises(ValueError, match='prior-session'):
        MonthlyCashEngine(data, pd.Timestamp('2020-01-01'), dates[-1]).run(
            {}, seed_previous_close=True, expected_prior_session='2019-12-31')
    data.loc[data.date.eq(pd.Timestamp('2019-12-31')), 'close'] = 100.
    with pytest.raises(ValueError, match='prior-session'):
        MonthlyCashEngine(data, pd.Timestamp('2020-01-01'), dates[-1]).run(
            {}, seed_previous_close=True, expected_prior_session='2019-12-30')
