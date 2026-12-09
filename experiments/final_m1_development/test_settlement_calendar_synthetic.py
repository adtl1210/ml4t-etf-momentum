import unittest
from datetime import date
from settlement_calendar_synthetic import standard_settlement_business_days, conservative_release_date


class CalendarOnlySettlementTests(unittest.TestCase):
    def test_sec_effective_dates(self):
        for d,n in [('2017-09-01',3),('2017-09-05',2),('2024-05-24',2),('2024-05-28',1)]:
            self.assertEqual(standard_settlement_business_days(date.fromisoformat(d)), n)

    def test_weekend_holiday_and_transition(self):
        sessions = [date.fromisoformat(d) for d in ['2024-05-24','2024-05-28','2024-05-29','2024-05-30']]
        self.assertEqual(conservative_release_date(sessions[0], sessions), (sessions[2],sessions[3]))
        self.assertEqual(conservative_release_date(sessions[1], sessions), (sessions[2],sessions[3]))

    def test_insufficient_and_invalid_calendar_fail_closed(self):
        a,b = date(2024,5,28),date(2024,5,29)
        with self.assertRaises(ValueError): conservative_release_date(a,[a,b])
        with self.assertRaises(ValueError): conservative_release_date(a,[b,a])
        with self.assertRaises(ValueError): conservative_release_date(date(2024,5,27),[a,b])
