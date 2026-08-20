import unittest

from src.analytics.cashflows_kpi import (
    capex_intensity,
    capital_allocation_pattern,
    cfo_quality_score,
    fcf_conversion,
    free_cash_flow,
)


class TestCashflowKPIs(unittest.TestCase):

    def test_free_cash_flow(self):
        self.assertEqual(
            free_cash_flow(1000, -300),
            700,
        )

    def test_free_cash_flow_negative(self):
        self.assertEqual(
            free_cash_flow(-500, -400),
            -900,
        )

    def test_cfo_quality_high(self):
        score, label = cfo_quality_score(1200, 1000)
        self.assertEqual(score, 1.2)
        self.assertEqual(label, "High Quality")

    def test_cfo_quality_moderate(self):
        score, label = cfo_quality_score(700, 1000)
        self.assertEqual(score, 0.7)
        self.assertEqual(label, "Moderate")

    def test_cfo_quality_accrual_risk(self):
        score, label = cfo_quality_score(300, 1000)
        self.assertEqual(score, 0.3)
        self.assertEqual(label, "Accrual Risk")

    def test_cfo_quality_zero_pat(self):
        score, label = cfo_quality_score(1000, 0)
        self.assertIsNone(score)
        self.assertIsNone(label)

    def test_capex_asset_light(self):
        value, label = capex_intensity(-20, 1000)
        self.assertEqual(value, 2.0)
        self.assertEqual(label, "Asset Light")

    def test_capex_moderate(self):
        value, label = capex_intensity(-50, 1000)
        self.assertEqual(value, 5.0)
        self.assertEqual(label, "Moderate")

    def test_capex_capital_intensive(self):
        value, label = capex_intensity(-120, 1000)
        self.assertEqual(value, 12.0)
        self.assertEqual(label, "Capital Intensive")

    def test_capex_zero_sales(self):
        value, label = capex_intensity(-100, 0)
        self.assertIsNone(value)
        self.assertIsNone(label)

    def test_fcf_conversion(self):
        self.assertEqual(
            fcf_conversion(500, 1000),
            50.0,
        )

    def test_fcf_conversion_zero_operating_profit(self):
        self.assertIsNone(fcf_conversion(500, 0))

    def test_reinvestor_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                100,
                -50,
                -25,
                0.8,
            ),
            "Reinvestor",
        )

    def test_shareholder_returns_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                100,
                -50,
                -25,
                1.2,
            ),
            "Shareholder Returns",
        )

    def test_liquidating_assets_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                100,
                50,
                -25,
            ),
            "Liquidating Assets",
        )

    def test_distress_signal_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                -100,
                50,
                25,
            ),
            "Distress Signal",
        )

    def test_growth_funded_by_debt_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                -100,
                -50,
                25,
            ),
            "Growth Funded by Debt",
        )

    def test_cash_accumulator_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                100,
                50,
                25,
            ),
            "Cash Accumulator",
        )

    def test_pre_revenue_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                -100,
                -50,
                -25,
            ),
            "Pre-Revenue",
        )

    def test_mixed_pattern(self):
        self.assertEqual(
            capital_allocation_pattern(
                100,
                -50,
                25,
            ),
            "Mixed",
        )


if __name__ == "__main__":
    unittest.main()
