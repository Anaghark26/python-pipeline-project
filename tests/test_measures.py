import pandas as pd
import unittest

from measures import ticket_volume, median_time_to_close
from measures import percentile_90_time_to_close
from measures import open_backlog
from measures import share_closed_within_allowed_time


def create_sample_data():
    """Create a small ticket dataset with known expected results."""

    data = {
        "ticket_id": ["T1", "T2", "T3", "T4", "T5"],

        "created_at": [
            "2026-12-01",
            "2026-12-01",
            "2026-12-02",
            "2026-12-03",
            "2026-12-04"
        ],

        "closed_at": [
            "2026-12-02",
            "2026-12-03",
            "2026-12-05",
            "2026-12-07",
            None
        ],

        "state": [
            "CLOSED",
            "CLOSED",
            "CLOSED",
            "CLOSED",
            "OPEN"
        ],

        "allowed_time_days": [3, 3, 3, 3, 3]
    }

    return pd.DataFrame(data)

def create_sla_sample_data():
    """Create sample tickets and SLA targets with known expected results."""

    tickets = pd.DataFrame({
        "ticket_id": ["T1", "T2", "T3", "T4", "T5"],

        "issue": [
            "NO INTERNET",
            "No Internet",
            "Speed Issue",
            "BILLING",
            "NO INTERNET"
        ],

        "plan": [
            "HOME",
            "Home 100",
            "BIZ",
            "Business",
            None
        ],

        "created_at": [
            "2026-12-01 00:00:00",
            "2026-12-01 00:00:00",
            "2026-12-01 00:00:00",
            "2026-12-01 00:00:00",
            "2026-12-01 00:00:00"
        ],

        "closed_at": [
            "2026-12-01 12:00:00",
            "2026-12-02 06:00:00",
            "2026-12-01 08:00:00",
            "2026-12-01 01:00:00",
            None
        ]
    })

    targets = pd.DataFrame({
        "ISSUE": ["NO INTERNET", "SLOW SPEED"],
        "HOME_HRS": [24, 48],
        "BUSINESS_HRS": [4, 8]
    })

    return tickets, targets


class TestMeasures(unittest.TestCase):

    def test_ticket_volume(self):
        tickets = create_sample_data()
        result = ticket_volume(tickets)
        self.assertEqual(result, 5)

    def test_median_time_to_close(self):
        tickets = create_sample_data()
        result = median_time_to_close(tickets)
        self.assertEqual(result, 2.5)

    def test_percentile_90_time_to_close(self):
        tickets = create_sample_data()
        result = percentile_90_time_to_close(tickets)
        self.assertAlmostEqual(result, 3.7)

    def test_open_backlog(self):
        tickets = create_sample_data()
        result = open_backlog(tickets)
        self.assertEqual(result, 1)

    def test_share_closed_within_allowed_time(self):
        tickets, targets = create_sla_sample_data()
        result = share_closed_within_allowed_time(tickets, targets)
        self.assertAlmostEqual(result, 66.6667, places=3)

    

if __name__ == "__main__":
    unittest.main()