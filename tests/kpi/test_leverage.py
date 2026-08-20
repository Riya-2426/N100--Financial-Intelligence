import unittest

from src.analytics.leverage import (
    asset_turnover,
    debt_to_equity,
    high_leverage_flag,
    interest_coverage_label,
    interest_coverage_ratio,
    interest_coverage_warning,
    net_debt,
)


class TestLeverageRatios(unittest.TestCase):

    def test_debt_to_equity_normal(self):
        self.assertEqual(
            debt_to_equity(
                borrowings=500,
                equity_capital=100,
                reserves=900,
            ),
            0.5,
        )

    def test_debt_to_equity_debt_free(self):
        self.assertEqual(
            debt_to_equity(
                borrowings=0,
                equity_capital=100,
                reserves=900,
            ),
            0.0,
        )

    def test_debt_to_equity_negative_equity(self):
        self.assertIsNone(
            debt_to_equity(
                borrowings=500,
                equity_capital=100,
                reserves=-200,
            )
        )

    def test_high_leverage_flag(self):
        self.assertTrue(
            high_leverage_flag(
                debt_to_equity_ratio=6.2,
                broad_sector="Industrials",
            )
        )

        self.assertFalse(
            high_leverage_flag(
                debt_to_equity_ratio=6.2,
                broad_sector="Financials",
            )
        )

    def test_interest_coverage_ratio(self):
        self.assertEqual(
            interest_coverage_ratio(
                operating_profit=300,
                other_income=50,
                interest=100,
            ),
            3.5,
        )

    def test_interest_coverage_ratio_debt_free(self):
        self.assertIsNone(
            interest_coverage_ratio(
                operating_profit=300,
                other_income=50,
                interest=0,
            )
        )

    def test_interest_coverage_label(self):
        self.assertEqual(
            interest_coverage_label(None),
            "Debt Free",
        )

        self.assertEqual(
            interest_coverage_label(2.5),
            "",
        )

    def test_interest_coverage_warning(self):
        self.assertTrue(interest_coverage_warning(1.2))

        self.assertFalse(interest_coverage_warning(3.5))

    def test_net_debt(self):
        self.assertEqual(
            net_debt(
                borrowings=1000,
                investments=250,
            ),
            750,
        )

    def test_asset_turnover(self):
        self.assertEqual(
            asset_turnover(
                sales=5000,
                total_assets=2500,
            ),
            2.0,
        )

    def test_asset_turnover_zero_assets(self):
        self.assertIsNone(
            asset_turnover(
                sales=5000,
                total_assets=0,
            )
        )


if __name__ == "__main__":
    unittest.main()
