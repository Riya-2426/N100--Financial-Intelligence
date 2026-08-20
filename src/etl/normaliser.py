import re

import pandas as pd


def normalize_year(value):
    """Normalize year."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if re.fullmatch(r"\d{4}", value):
        return int(value)

    match = re.search(r"(19|20)\d{2}", value)
    if match:
        return int(match.group())

    match = re.search(r"-(\d{2})$", value)
    if match:
        yy = int(match.group(1))
        return 2000 + yy if yy <= 49 else 1900 + yy

    raise ValueError(f"Invalid year format: {value}")


def normalize_ticker(value):
    """Normalize ticker."""
    if pd.isna(value):
        return None

    ticker = str(value).strip()
    ticker = ticker.replace("\n", "").replace("\r", "").replace(" ", "")
    ticker = ticker.upper()

    return ticker
