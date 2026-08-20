

def calculate_cagr(
    start_value: float,
    end_value: float,
    years: int,
) -> tuple[float | None, str]:
    """Calculate cagr."""
    if years <= 0:
        return None, "INVALID_YEARS"

    if start_value == 0:
        return None, "ZERO_BASE"

    if start_value > 0 and end_value > 0:
        cagr = ((end_value / start_value) ** (1 / years) - 1) * 100
        return round(cagr, 2), "NORMAL"

    if start_value > 0 and end_value < 0:
        return None, "DECLINE_TO_LOSS"

    if start_value < 0 and end_value > 0:
        return None, "TURNAROUND"

    if start_value < 0 and end_value < 0:
        return None, "BOTH_NEGATIVE"

    return None, "UNKNOWN"


def revenue_cagr(
    start_sales: float,
    end_sales: float,
    years: int,
) -> tuple[float | None, str]:
    """Revenue cagr."""
    return calculate_cagr(
        start_value=start_sales,
        end_value=end_sales,
        years=years,
    )


def pat_cagr(
    start_pat: float,
    end_pat: float,
    years: int,
) -> tuple[float | None, str]:
    """Pat cagr."""
    return calculate_cagr(
        start_value=start_pat,
        end_value=end_pat,
        years=years,
    )


def eps_cagr(
    start_eps: float,
    end_eps: float,
    years: int,
) -> tuple[float | None, str]:
    """Eps cagr."""
    return calculate_cagr(
        start_value=start_eps,
        end_value=end_eps,
        years=years,
    )


def validate_history(
    available_years: int,
    required_years: int,
) -> tuple[bool, str]:
    """Validate history."""
    if available_years < required_years:
        return False, "INSUFFICIENT"

    return True, "AVAILABLE"
