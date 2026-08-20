

def net_profit_margin(net_profit: float, sales: float) -> float | None:
    """Net profit margin."""
    if sales == 0:
        return None
    return round((net_profit / sales) * 100, 2)


def operating_profit_margin(operating_profit: float, sales: float) -> float | None:
    """Operating profit margin."""
    if sales == 0:
        return None
    return round((operating_profit / sales) * 100, 2)


def opm_cross_check(
    calculated_opm: float | None,
    source_opm: float | None,
    tolerance: float = 1.0,
) -> bool:
    """Opm cross check."""
    if calculated_opm is None or source_opm is None:
        return False
    return abs(calculated_opm - source_opm) > tolerance


def return_on_equity(
    net_profit: float,
    equity_capital: float,
    reserves: float,
) -> float | None:
    """Return on equity."""
    equity = equity_capital + reserves

    if equity <= 0:
        return None

    return round((net_profit / equity) * 100, 2)


def return_on_capital_employed(
    ebit: float,
    equity_capital: float,
    reserves: float,
    borrowings: float,
) -> float | None:
    """Return on capital employed."""
    capital_employed = equity_capital + reserves + borrowings

    if capital_employed <= 0:
        return None

    return round((ebit / capital_employed) * 100, 2)


def return_on_assets(
    net_profit: float,
    total_assets: float,
) -> float | None:
    """Return on assets."""
    if total_assets == 0:
        return None

    return round((net_profit / total_assets) * 100, 2)


def opm_mismatch(computed, source):
    """Opm mismatch."""
    if computed is None or source is None:
        return False
    return abs(computed - source) > 1
