

def debt_to_equity(
    borrowings: float,
    equity_capital: float,
    reserves: float,
) -> float | None:
    """Debt to equity."""
    if borrowings == 0:
        return 0.0

    equity = equity_capital + reserves

    if equity <= 0:
        return None

    return round(borrowings / equity, 2)


def high_leverage_flag(debt_to_equity, broad_sector):
    # Handle missing sector
    if broad_sector is None or str(broad_sector).strip().lower() == "nan":
        return 0

    # Financial companies are excluded from the high-leverage rule
    if str(broad_sector).strip().lower() == "financials":
        return 0

    # Flag non-financial companies with D/E > 5
    if debt_to_equity is not None and debt_to_equity > 5:
        return 1

    return 0


def interest_coverage_ratio(
    operating_profit: float,
    other_income: float,
    interest: float,
) -> float | None:
    """Interest coverage ratio."""
    if interest == 0:
        return None

    return round((operating_profit + other_income) / interest, 2)


def interest_coverage_label(
    interest_coverage: float | None,
) -> str:
    """Interest coverage label."""
    if interest_coverage is None:
        return "Debt Free"

    return ""


def interest_coverage_warning(
    interest_coverage: float | None,
) -> bool:
    """Interest coverage warning."""
    if interest_coverage is None:
        return False

    return interest_coverage < 1.5


def net_debt(
    borrowings: float,
    investments: float,
) -> float:
    """Net debt."""
    return round(borrowings - investments, 2)


def asset_turnover(
    sales: float,
    total_assets: float,
) -> float | None:
    """Asset turnover."""
    if total_assets == 0:
        return None

    return round(sales / total_assets, 2)
