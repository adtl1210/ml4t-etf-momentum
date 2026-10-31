import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from etfmom.costs import transaction_cost

class CostTests(unittest.TestCase):
    def test_cash_rotation_counts_both_legs(self):
        self.assertEqual(transaction_cost(10000), 5)
        self.assertEqual(transaction_cost(10000) + transaction_cost(10000), 10)
        self.assertEqual(transaction_cost(0), 0)
        self.assertEqual(transaction_cost(10000, 0), 0)

    def test_invalid_inputs_rejected(self):
        for notional, bps in [(-1, 5), (10, -1), (math.nan, 5), (10, math.inf)]:
            with self.assertRaises(ValueError):
                transaction_cost(notional, bps)

if __name__ == '__main__':
    unittest.main()
