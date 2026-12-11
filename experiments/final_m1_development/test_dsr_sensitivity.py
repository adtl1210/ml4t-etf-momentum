import math,unittest
from dsr_sensitivity import expected_max,probability_sharpe

class DsrFormulaTests(unittest.TestCase):
 def test_published_example(self):
  b=expected_max(100,math.sqrt(1/(2*250)))
  self.assertAlmostEqual(b,0.1132,delta=0.00005)
  self.assertAlmostEqual(probability_sharpe(2.5/math.sqrt(250),b,1250,-3,10),0.9004,delta=0.00005)
 def test_single_trial_is_psr_vs_zero(self):self.assertEqual(expected_max(1,.1),0.)
 def test_more_trials_increase_benchmark(self):self.assertGreater(expected_max(100,.02),expected_max(10,.02))
 def test_invalid_parameters(self):
  with self.assertRaises(ValueError):expected_max(0,.1)
  with self.assertRaises(ValueError):probability_sharpe(.1,0,1,0,3)
if __name__=='__main__':unittest.main()
