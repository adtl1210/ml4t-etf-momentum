import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from etfmom.kill_switch import StrictKillSwitch

class KillSwitchTests(unittest.TestCase):
    def test_boundaries_and_latching(self):
        k=StrictKillSwitch(100000)
        for nav,stage in [(95000,1),(90000,2),(99000,2),(85000,3),(100000,3),(80000,4),(120000,4)]:
            self.assertEqual(k.observe_previous_close(nav).stage,stage)
    def test_skip_straight_to_liquidation(self):
        a=StrictKillSwitch(100000).observe_previous_close(79000)
        self.assertTrue(a.liquidate)
        self.assertFalse(a.allow_buys)
        self.assertEqual(a.investment_multiplier,0)
    def test_new_peak_and_combined_multiplier(self):
        k=StrictKillSwitch(100000)
        k.observe_previous_close(110000)
        a=k.observe_previous_close(99000)
        self.assertEqual(a.stage,2)
        self.assertAlmostEqual(.5 * .5 * a.investment_multiplier,.125)
    def test_no_buys_at_fifteen(self):
        a=StrictKillSwitch(100000).observe_previous_close(85000)
        self.assertFalse(a.allow_buys)
        self.assertFalse(a.liquidate)
        self.assertEqual(a.investment_multiplier,.5)
if __name__=='__main__':unittest.main()
