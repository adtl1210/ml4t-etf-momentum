import unittest
from datetime import date
from recovery_ramp import RampState, step, target_achieved

def run(state, d, *, month=True, latched=False, hard=False, released=False, signal=True, achieved=None):
 return step(state,close_date=date.fromisoformat(d),is_month_end=month,no_buy_latched=latched,
             hard_stopped=hard,released_today=released,market_signal=signal,prior_target_achieved=achieved)

class RecoveryRampTests(unittest.TestCase):
 def test_target_achievement_95_percent_and_pending_orders(self):
  targets={'SPY':10000.,'QQQ':5000.}
  self.assertTrue(target_achieved(targets,{'SPY':9500.,'QQQ':4750.},pending_target_buy=False))
  self.assertFalse(target_achieved(targets,{'SPY':9499.,'QQQ':5000.},pending_target_buy=False))
  self.assertFalse(target_achieved(targets,{'SPY':10000.,'QQQ':5000.},pending_target_buy=True))
  self.assertFalse(target_achieved({}, {},pending_target_buy=False))
 def test_target_achievement_rejects_bad_inputs(self):
  for actual in (None, float('nan'), -1., True):
   with self.assertRaises(ValueError):target_achieved({'SPY':100.},{'SPY':actual},pending_target_buy=False)
  with self.assertRaises(ValueError):target_achieved({'SPY':0.},{'SPY':0.},pending_target_buy=False)
  with self.assertRaises(ValueError):target_achieved({'SPY':100.},{},pending_target_buy=False)
  with self.assertRaises(ValueError):target_achieved({'SPY':100.,'QQQ':100.},{'SPY':0.},pending_target_buy=False)
  with self.assertRaises(ValueError):target_achieved({'SPY':100.},{'SPY':100.},pending_target_buy=None)
 def test_recovery_path_and_completion(self):
  a=run(RampState(),'2018-04-30',released=True);self.assertEqual((a.target_multiplier,a.allow_buys),(.25,True))
  b=run(a.state,'2018-05-31',achieved=True);self.assertEqual(b.target_multiplier,.5)
  c=run(b.state,'2018-06-29',achieved=True);self.assertEqual((c.target_multiplier,c.state.phase),(1.,'FULL_PENDING'))
  held=run(c.state,'2018-07-02',month=False);self.assertTrue(held.allow_buys)
  d=run(held.state,'2018-07-31',achieved=True);self.assertEqual(d.state.phase,'NORMAL')
  e=run(d.state,'2018-08-31',signal=False);self.assertEqual((e.state.phase,e.allow_buys),('NORMAL',True))
 def test_target_not_achieved_or_unknown(self):
  a=run(RampState(),'2018-04-30',released=True)
  with self.assertRaises(ValueError):run(a.state,'2018-05-31')
  b=run(a.state,'2018-05-31',achieved=False);self.assertEqual((b.target_multiplier,b.reason),(.25,'hold_until_target_achieved'))
  c=run(b.state,'2018-06-29',achieved=True);self.assertEqual(c.target_multiplier,.5)
 def test_full_pending_stays_until_achieved(self):
  a=run(RampState(),'2018-04-30',released=True)
  b=run(a.state,'2018-05-31',achieved=True)
  c=run(b.state,'2018-06-29',achieved=True)
  d=run(c.state,'2018-07-31',achieved=False);self.assertEqual(d.state.phase,'FULL_PENDING')
  e=run(d.state,'2018-08-31',signal=False);self.assertEqual((e.state.phase,e.allow_buys),('PAUSED',False))
  f=run(e.state,'2018-09-28');self.assertEqual(f.target_multiplier,.25)
 def test_failure_and_restart(self):
  a=run(RampState(),'2018-04-30',released=True);b=run(a.state,'2018-05-31',achieved=True)
  c=run(b.state,'2018-06-29',signal=False);self.assertEqual((c.target_multiplier,c.allow_buys),(.5,False))
  d=run(c.state,'2018-07-31');self.assertEqual((d.target_multiplier,d.allow_buys),(.25,True))
 def test_renewed_nobuy_and_hard_stop(self):
  a=run(RampState(),'2018-04-30',released=True)
  b=run(a.state,'2018-05-14',month=False,latched=True);self.assertEqual((b.state.phase,b.allow_buys,b.target_multiplier),('WAITING',False,None))
  c=run(b.state,'2018-05-15',month=False,hard=True);self.assertEqual((c.state.phase,c.target_multiplier),('STOPPED',0.))
  d=run(c.state,'2018-05-31');self.assertFalse(d.allow_buys)
 def test_guard_missing_signal_and_month(self):
  a=run(RampState(),'2018-04-30',released=True)
  with self.assertRaises(ValueError):run(a.state,'2018-05-31',signal=None)
  with self.assertRaises(ValueError):run(a.state,'2018-06-29')
  with self.assertRaises(ValueError):run(a.state,'2018-04-30')

if __name__=='__main__':unittest.main()

class CancellationTests(unittest.TestCase):
 def test_cancel_buy_remainder_without_canceling_sell(self):
  from recovery_ramp import settle_recovery_target
  desired, canceled, done = settle_recovery_target({'SPY':20000.},{'SPY':19900.},
                       {'SPY':200,'QQQ':0},{'SPY':199,'QQQ':10})
  self.assertEqual((desired,canceled,done),({'SPY':199,'QQQ':0},{'SPY':1},True))
 def test_below_threshold_or_empty_do_not_cancel(self):
  from recovery_ramp import settle_recovery_target
  for targets, values in [({'SPY':20000.},{'SPY':18999.}), ({},{})]:
   desired, canceled, done = settle_recovery_target(targets, values, {'SPY':200},{'SPY':189})
   self.assertEqual((desired,canceled,done),({'SPY':200},{},False))
 def test_invalid_shares_fail_without_mutation(self):
  from recovery_ramp import settle_recovery_target
  desired={'SPY':200}
  with self.assertRaises(ValueError):settle_recovery_target({'SPY':20000.},{'SPY':19900.},desired,{'SPY':-1})
  self.assertEqual(desired,{'SPY':200})
