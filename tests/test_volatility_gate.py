import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from etfmom.volatility_gate import fit_threshold, exposure_multiplier

class GateTests(unittest.TestCase):
    def test_quantile_and_boundary(self):
        self.assertAlmostEqual(fit_threshold([.1,.2,.3,.4,.5]), .42)
        self.assertEqual(exposure_multiplier(.42,.42), 1.)
        self.assertEqual(exposure_multiplier(.43,.42), .5)

    def test_outer_values_cannot_change_frozen_threshold(self):
        training = [.1,.2,.3,.4,.5]
        threshold = fit_threshold(training)
        for outer in [.01, .99, 10.]:
            exposure_multiplier(outer, threshold)
            self.assertEqual(threshold, fit_threshold(training))

    def test_invalid_values_fail_closed(self):
        for values in [[], [.1], [.1,float('nan')], [-.1,.2]]:
            with self.assertRaises(ValueError):
                fit_threshold(values)
        with self.assertRaises(ValueError):
            exposure_multiplier(float('nan'), .2)

if __name__ == '__main__':
    unittest.main()
