
from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    opm_cross_check,
    return_on_assets,
    return_on_capital_employed,
    return_on_equity,
)


def test_net_profit_margin_positive():
    assert net_profit_margin(20, 100) == 20.0


def test_net_profit_margin_negative_profit():
    assert net_profit_margin(-10, 100) == -10.0


def test_net_profit_margin_zero_sales():
    assert net_profit_margin(50, 0) is None


def test_net_profit_margin_rounding():
    assert net_profit_margin(10, 30) == 33.33


def test_operating_profit_margin_positive():
    assert operating_profit_margin(25, 100) == 25.0


def test_operating_profit_margin_negative():
    assert operating_profit_margin(-15, 100) == -15.0


def test_operating_profit_margin_zero_sales():
    assert operating_profit_margin(25, 0) is None


def test_operating_profit_margin_rounding():
    assert operating_profit_margin(10, 30) == 33.33


def test_opm_cross_check_within_tolerance():
    assert opm_cross_check(20.0, 20.5) is False


def test_opm_cross_check_exact_tolerance():
    assert opm_cross_check(20.0, 21.0) is False


def test_opm_cross_check_divergence():
    assert opm_cross_check(20.0, 22.5) is True


def test_opm_cross_check_none_calculated():
    assert opm_cross_check(None, 20.0) is False


def test_opm_cross_check_none_source():
    assert opm_cross_check(20.0, None) is False


def test_roe_positive_equity():
    assert return_on_equity(20, 100, 100) == 10.0


def test_roe_negative_equity_returns_none():
    assert return_on_equity(20, 100, -150) is None


def test_roe_zero_equity_returns_none():
    assert return_on_equity(20, 0, 0) is None


def test_roce_positive_capital():
    assert return_on_capital_employed(30, 100, 100, 100) == 10.0


def test_roce_negative_capital_returns_none():
    assert return_on_capital_employed(30, 100, -200, 0) is None


def test_roa_positive_assets():
    assert return_on_assets(20, 200) == 10.0


def test_roa_zero_assets_returns_none():
    assert return_on_assets(20, 0) is None
