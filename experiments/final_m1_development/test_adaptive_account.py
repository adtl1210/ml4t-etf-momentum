import unittest
import pandas as pd
from adaptive_account import simulate


def fixture(crash=False):
    dates=pd.bdate_range('2020-01-31', periods=9)
    names=['SPY','A','B','C','D']
    rows=[]
    for i,d in enumerate(dates):
        for s in names:
            price=40. if crash and i>=1 else 100.
            rows.append({'date':d,'ticker':s,'open':100. if i==1 else price,
                         'close':price,'distribution':0.,'adv20_shares':1_000_000.})
    bars=pd.DataFrame(rows)
    market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in dates}
    decisions={dates[0]:{s:.2 for s in names}}
    return dates,bars,market,decisions


class AdaptiveAccountTests(unittest.TestCase):
 def test_next_open_and_accounting(self):
    days,bars,market,decisions=fixture()
    result=simulate(bars,decisions,market,synthetic=True)
    self.assertEqual(set(result['trades'].date),{days[1]})
    self.assertTrue((result['trades'].cost-result['trades'].notional*.0005).abs().max()<1e-9)
    nav=result['nav']
    self.assertTrue((nav.nav-nav.cash-nav.receivables-nav.dividend_claim-nav.position_value).abs().max()<1e-6)
    self.assertTrue((nav.cash>=-1e-7).all())
 def test_gap_causes_irreversible_hard_stop_and_no_new_buys(self):
    days,bars,market,decisions=fixture(crash=True)
    result=simulate(bars,decisions,market,synthetic=True)
    events=result['events']; self.assertTrue(events[1]['hard_stop'])
    self.assertTrue(all(e['hard_stop'] for e in events[1:]))
    later=result['trades'][result['trades'].date>days[1]]
    self.assertTrue((later.side=='SELL').all())
    self.assertGreater(len(later),0)
 def test_future_prices_do_not_change_earlier_results(self):
    days,bars,market,decisions=fixture()
    a=simulate(bars,decisions,market,synthetic=True)
    bars.loc[bars.date>=days[4],['open','close']]=150.
    b=simulate(bars,decisions,market,synthetic=True)
    pd.testing.assert_frame_equal(a['nav'].iloc[:4],b['nav'].iloc[:4])
 def test_guards(self):
    days,bars,market,decisions=fixture()
    with self.assertRaises(ValueError):simulate(bars,decisions,market)
    bad=bars.copy();bad.loc[0,'date']=pd.Timestamp('2024-01-01')
    with self.assertRaises(ValueError):simulate(bad,decisions,market,synthetic=True)
    decisions[days[0]]={'SPY':.5}
    with self.assertRaises(ValueError):simulate(bars,decisions,market,synthetic=True)

if __name__=='__main__':unittest.main()

class RecoveryIntegrationTests(unittest.TestCase):
 def test_cooldown_recovery_and_buy_cancellation(self):
    days=pd.bdate_range('2020-01-31','2020-09-30')
    names=['SPY','A','B','C','D']; rows=[]
    for i,d in enumerate(days):
        for s in names:
            price=84. if 1<=i<=5 else 100.
            rows.append({'date':d,'ticker':s,'open':100. if i==1 else price,
                         'close':price,'distribution':0.,'adv20_shares':1_000_000.})
    bars=pd.DataFrame(rows)
    market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in days}
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    decisions={d:{s:.2 for s in names} for d in ends}
    result=simulate(bars,decisions,market,synthetic=True)
    events=result['events']; triggered=[e for e in events if e['triggered']]
    self.assertEqual(len(triggered),1)
    start=[e for e in events if e['reason']=='start_recovery']
    self.assertEqual(len(start),1)
    self.assertGreaterEqual(start[0]['date'],pd.Timestamp('2020-05-03'))
    self.assertEqual(start[0]['recovery_mult'],.25)
    pre_release=result['trades'][(result['trades'].date>triggered[0]['date']) & (result['trades'].date<=start[0]['date'])]
    self.assertTrue((pre_release.side=='SELL').all())
    advances=[e for e in events if e['reason']=='advance_recovery']
    self.assertEqual([e['recovery_mult'] for e in advances],[.5,1.])
    self.assertTrue(any(e['reason']=='recovery_completed' for e in events))

class DynamicThresholdTests(unittest.TestCase):
 def test_regime_threshold_falls_without_new_price_drop(self):
    days=pd.bdate_range('2020-01-31',periods=6); names=['SPY','A','B','C','D']; rows=[]
    for i,d in enumerate(days):
        for s in names:
            price=86. if i>=1 else 100.
            rows.append({'date':d,'ticker':s,'open':100. if i==1 else price,'close':price,
                         'distribution':0.,'adv20_shares':1_000_000.})
    market={d:{'vol':(.3 if i==1 else .1),'q80':.2,'above_ma200':True,'mom63_positive':True}
            for i,d in enumerate(days)}
    out=simulate(pd.DataFrame(rows),{days[0]:{s:.2 for s in names}},market,candidate='B',synthetic=True)
    self.assertFalse(out['events'][1]['no_buy'])
    self.assertTrue(out['events'][2]['no_buy'])
    self.assertAlmostEqual(out['events'][1]['dd'],out['events'][2]['dd'])
 def test_missing_quote_rejected(self):
    days,bars,market,decisions=fixture()
    bars.loc[0,'close']=float('nan')
    with self.assertRaises(ValueError):simulate(bars,decisions,market,synthetic=True)

 def test_missing_monthly_decision_rejected(self):
    days,bars,market,decisions=fixture()
    with self.assertRaisesRegex(ValueError,'missing monthly decision'):
        simulate(bars,{},market,synthetic=True)


class ReviewRegressionTests(unittest.TestCase):
 def test_empty_selection_does_not_advance_ramp(self):
    days=pd.bdate_range('2020-01-31','2020-09-30')
    names=['SPY','A','B','C','D']; rows=[]
    for i,d in enumerate(days):
        for s in names:
            p=84. if 1<=i<=5 else 100.
            rows.append({'date':d,'ticker':s,'open':100. if i==1 else p,
                         'close':p,'distribution':0.,'adv20_shares':1_000_000.})
    market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in days}
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    dec={d:{s:.2 for s in names} for d in ends}; dec[pd.Timestamp('2020-06-30')]={}
    result=simulate(pd.DataFrame(rows),dec,market,synthetic=True)
    event=next(e for e in result['events'] if e['date']==pd.Timestamp('2020-06-30'))
    self.assertEqual((event['phase'],event['recovery_mult'],event['reason']),('ACTIVE',.25,'hold_until_target_achieved'))
 def test_exact_nav_boundary_stops_next_session(self):
    days,bars,market,decisions=fixture()
    original=simulate(bars,decisions,market,synthetic=True)
    navrow=original['nav'].iloc[1]; sharecount=sum(int(navrow[f'shares_{s}']) for s in ['SPY','A','B','C','D'])
    boundary=(80000.-float(navrow.cash))/sharecount
    bars.loc[bars.date.eq(days[1]),'close']=boundary
    bars.loc[bars.date.gt(days[1]),['open','close']]=boundary
    result=simulate(bars,decisions,market,synthetic=True)
    self.assertAlmostEqual(float(result['nav'].iloc[1].nav),80000.,places=7)
    self.assertTrue(result['events'][1]['hard_stop'])
    after=result['trades'][result['trades'].date>days[1]]
    self.assertTrue((after.side=='SELL').all())

 def test_unfilled_recovery_refreshes_targets_but_preserves_level(self):
    days=pd.bdate_range('2020-01-31','2020-08-31'); names=['SPY','A','B','C','D','F']; rows=[]
    for i,d in enumerate(days):
        for s in names:
            price=84. if 1<=i<=5 else 100.
            rows.append({'date':d,'ticker':s,'open':100. if i==1 else price,'close':price,
                         'distribution':0.,'adv20_shares':100. if d>=pd.Timestamp('2020-05-29') else 1_000_000.})
    market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in days}
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    dec={d:{s:.2 for s in names if s!='F'} for d in ends}
    dec[pd.Timestamp('2020-05-29')]={s:.2 for s in names if s!='D'}
    result=simulate(pd.DataFrame(rows),dec,market,synthetic=True)
    event=next(e for e in result['events'] if e['date']==pd.Timestamp('2020-06-30'))
    self.assertEqual((event['reason'],event['recovery_mult']),('hold_until_target_achieved',.25))
    self.assertIn('F',event['previous_recovery_target_usd'])
    self.assertNotIn('F',event['new_recovery_target_usd'])
    self.assertEqual(event['desired_shares_next_open']['F'],0)

 def test_conservative_settlement_regime_calendar_only(self):
    from adaptive_account import conservative_settlement_lag
    self.assertEqual(conservative_settlement_lag('2017-09-01'),4)
    self.assertEqual(conservative_settlement_lag('2017-09-05'),3)
    self.assertEqual(conservative_settlement_lag('2024-05-24'),3)
    self.assertEqual(conservative_settlement_lag('2024-05-28'),2)
