import os

import pandas as pd

from src.analytics.compute_ratios import (
    compute_basic_ratios,
    compute_cagr,
    compute_cashflow_kpis,
    compute_quality_score,
    prepare_data,
)


def build_dataframe():
    """Build dataframe."""
    df = prepare_data()

    df = compute_basic_ratios(df)

    df = compute_cagr(df)

    df = compute_cashflow_kpis(df)

    df = compute_quality_score(df)

    return df


def sign(value):
    """Sign."""
    if pd.isna(value):
        return ""

    if value >= 0:
        return "+"

    return "-"


def generate_csv():
    """Generate csv."""
    df = build_dataframe()

    output = pd.DataFrame()

    output["company_id"] = df["company_id"]
    output["year"] = df["year"]

    output["cfo_sign"] = df["operating_activity"].apply(sign)
    output["cfi_sign"] = df["investing_activity"].apply(sign)
    output["cff_sign"] = df["financing_activity"].apply(sign)

    output["pattern_label"] = df["capital_allocation_pattern"]

    os.makedirs("output", exist_ok=True)

    output.to_csv(
        "output/capital_allocation.csv",
        index=False,
    )

    print("=" * 60)
    print("Capital Allocation Report Generated")
    print("=" * 60)
    print(output.head())
    print()
    print(f"Rows : {len(output)}")
    print("Saved to : output/capital_allocation.csv")


if __name__ == "__main__":

    generate_csv()
