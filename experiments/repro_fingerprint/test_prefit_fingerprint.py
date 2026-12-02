import unittest
import numpy as np
from prefit_fingerprint import fingerprint

class PrefitFingerprintTests(unittest.TestCase):
    def setUp(self):
        self.x = np.array([[1., 2.], [3., 4.]], dtype='float64')
        self.y = np.array([0.1, 0.2], dtype='float64')
        self.rows = [('2013-01-31', 'AAA', '2013-03-01'), ('2013-02-28', 'BBB', '2013-04-01')]
    def fp(self, x=None, y=None, rows=None):
        return fingerprint(self.x if x is None else x, self.y if y is None else y,
                           feature_names=['a','b'], rows=self.rows if rows is None else rows)
    def test_byteorder_and_layout(self):
        first = self.fp()
        swapped = self.fp(x=np.asfortranarray(self.x.astype('>f8')))
        self.assertEqual(first['X']['sha256'], swapped['X']['sha256'])
        self.assertEqual(first['metadata_sha256'], swapped['metadata_sha256'])
    def test_tiny_perturbation_and_order(self):
        perturbed = self.x.copy()
        perturbed[0,0] = np.nextafter(perturbed[0,0], 2.)
        self.assertNotEqual(self.fp()['X']['sha256'], self.fp(x=perturbed)['X']['sha256'])
        self.assertNotEqual(self.fp()['metadata_sha256'], self.fp(rows=self.rows[::-1])['metadata_sha256'])
    def test_reject_holdout_and_bad_values(self):
        with self.assertRaises(ValueError):
            self.fp(rows=[('2024-01-31','AAA','2024-03-01'), self.rows[1]])
        with self.assertRaises(ValueError):
            self.fp(x=np.array([[np.nan,2],[3,4]]))
        with self.assertRaises(ValueError):
            self.fp(rows=[self.rows[0],self.rows[0]])

if __name__ == '__main__': unittest.main()
