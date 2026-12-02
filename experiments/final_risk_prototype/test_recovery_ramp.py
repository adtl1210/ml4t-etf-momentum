import unittest
from datetime import date
from recovery_ramp import RampState, step

def run(state, d, *, month=True, latched=False, hard=False, released=False, signal=True):
 return step(state,close_date=date.fromisoformat(d),is_month_end=month,no_buy_latched=latched,
             hard_stopped=hard,released_today=released,market_signal=signal)

class RecoveryRampTests(unittest.TestCase):
 def test_recovery_path_and_pending_policy(self):
  a=run(RampState(),'2018-04-30',released=True);self.assertEqual((a.target_multiplier,a.allow_buys),(.25,True))
  b=run(a.state,'2018-05-31');self.assertEqual(b.target_multiplier,.5)
  c=run(b.state,'2018-06-29');self.assertEqual((c.target_multiplier,c.state.phase),(1.,'FULL_PENDING'))
  held=run(c.state,'2018-07-02',month=False);self.assertFalse(held.allow_buys)
  with self.assertRaises(ValueError):run(held.state,'2018-07-31')
 def test_failure_and_restart(self):
  a=run(RampState(),'2018-04-30',released=True);b=run(a.state,'2018-05-31')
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
