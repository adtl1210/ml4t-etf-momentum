import unittest
from datetime import date
from dividend_ledger import DividendLedger

class DividendLedgerTests(unittest.TestCase):
 def test_known_and_unknown_dividend_release_once(self):
  ledger=DividendLedger();d=date.fromisoformat
  self.assertEqual(ledger.advance(d('2020-09-21'))[0],0)
  ledger.book('QQQ',d('2020-09-21'),38.824,d('2020-10-30'))
  ledger.book('XYZ',d('2020-09-21'),10,None)
  self.assertAlmostEqual(ledger.outstanding,48.824)
  self.assertEqual(ledger.advance(d('2020-10-29'))[0],0)
  paid,claims=ledger.advance(d('2020-10-30'))
  self.assertAlmostEqual(paid,38.824);self.assertEqual(len(claims),1)
  self.assertAlmostEqual(ledger.outstanding,10);self.assertAlmostEqual(ledger.unresolved,10)
  self.assertEqual(ledger.advance(d('2020-11-02'))[0],0)
 def test_nontrading_paydate_uses_first_next_session(self):
  ledger=DividendLedger();d=date.fromisoformat
  ledger.advance(d('2020-01-03'));ledger.book('A',d('2020-01-03'),5,d('2020-01-04'))
  self.assertEqual(ledger.advance(d('2020-01-06'))[0],5)
 def test_same_day_pay_is_immediately_available(self):
  ledger=DividendLedger();d=date.fromisoformat
  ledger.advance(d('2020-01-03'))
  self.assertEqual(ledger.book('A',d('2020-01-03'),5,d('2020-01-03')),5)
  self.assertEqual(ledger.outstanding,0)
 def test_invalid_duplicate_and_backdated_sessions(self):
  ledger=DividendLedger();d=date.fromisoformat
  ledger.advance(d('2020-01-03'));ledger.book('A',d('2020-01-03'),5)
  with self.assertRaises(ValueError):ledger.book('A',d('2020-01-03'),5)
  with self.assertRaises(ValueError):ledger.book('B',d('2020-01-03'),5,d('2020-01-02'))
  with self.assertRaises(ValueError):ledger.advance(d('2020-01-03'))

if __name__=='__main__':unittest.main()
