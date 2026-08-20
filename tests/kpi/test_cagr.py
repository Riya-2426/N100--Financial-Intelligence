import unittest

from src.analytics.cagr import (
    calculate_cagr,
    eps_cagr,
    pat_cagr,
    revenue_cagr,
    validate_history,
)


class TestCAGR(unittest.TestCase):

    def test_calculate_cagr_normal(self):
        value, flag = calculate_cagr(100, 200, 5)
        self.assertAlmostEqual(value, 14.87, places=2)
        self.assertEqual(flag, "NORMAL")

    def test_positive_to_negative(self):
        value, flag = calculate_cagr(100, -50, 5)
        self.assertIsNone(value)
        self.assertEqual(flag, "DECLINE_TO_LOSS")

    def test_negative_to_positive(self):
        value, flag = calculate_cagr(-100, 50, 5)
        self.assertIsNone(value)
        self.assertEqual(flag, "TURNAROUND")

    def test_negative_to_negative(self):
        value, flag = calculate_cagr(-100, -50, 5)
        self.assertIsNone(value)
        self.assertEqual(flag, "BOTH_NEGATIVE")

    def test_zero_base(self):
        value, flag = calculate_cagr(0, 100, 5)
        self.assertIsNone(value)
        self.assertEqual(flag, "ZERO_BASE")

    def test_invalid_years(self):
        value, flag = calculate_cagr(100, 200, 0)
        self.assertIsNone(value)
        self.assertEqual(flag, "INVALID_YEARS")

    def test_revenue_cagr(self):
        value, flag = revenue_cagr(500, 1000, 5)
        self.assertAlmostEqual(value, 14.87, places=2)
        self.assertEqual(flag, "NORMAL")

    def test_pat_cagr(self):
        value, flag = pat_cagr(80, 160, 5)
        self.assertAlmostEqual(value, 14.87, places=2)
        self.assertEqual(flag, "NORMAL")

    def test_eps_cagr(self):
        value, flag = eps_cagr(20, 40, 5)
        self.assertAlmostEqual(value, 14.87, places=2)
        self.assertEqual(flag, "NORMAL")

    def test_insufficient_history(self):
        status, flag = validate_history(3, 5)
        self.assertFalse(status)
        self.assertEqual(flag, "INSUFFICIENT")

    def test_sufficient_history(self):
        status, flag = validate_history(10, 5)
        self.assertTrue(status)
        self.assertEqual(flag, "AVAILABLE")


if __name__ == "__main__":
    unittest.main()
