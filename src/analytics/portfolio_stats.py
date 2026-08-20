import os
import sqlite3

import pandas as pd

DB_PATH = "db/nifty100.db"
OUTPUT_PATH = "output/portfolio_stats.csv"

KPI_COLUMNS = [
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "return_on_assets_pct",
    "debt_to_equity",
    "interest_coverage",
    "asset_turnover",
    "free_cash_flow_cr",
    "capex_pct",
    "revenue_cagr_5yr",
    "pat_cagr_5yr",
]


def load_data():
    """Load data."""
    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            return_on_equity_pct,
            return_on_capital_employed_pct,
            return_on_assets_pct,
            debt_to_equity,
            interest_coverage,
            asset_turnover,
            free_cash_flow_cr,
            capex_pct,
            revenue_cagr_5yr,
            pat_cagr_5yr
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    return df


def prepare_latest_data(df):
    """Prepare latest data."""
    df = df.copy()

    df["year_num"] = pd.to_numeric(
        df["year"].astype(str).str.extract(r"(\d{4})")[0],
        errors="coerce",
    )

    df = df.sort_values(
        [
            "company_id",
            "year_num",
        ]
    )

    latest = (
        df.groupby(
            "company_id",
            as_index=False,
        )
        .tail(1)
        .copy()
    )

    return latest


def calculate_statistics(df):
    """Calculate statistics."""
    rows = []

    for metric in KPI_COLUMNS:
        values = pd.to_numeric(
            df[metric],
            errors="coerce",
        ).dropna()

        if values.empty:
            continue

        rows.append(
            {
                "metric": metric,
                "p10": values.quantile(0.10),
                "p25": values.quantile(0.25),
                "p50": values.quantile(0.50),
                "p75": values.quantile(0.75),
                "p90": values.quantile(0.90),
                "mean": values.mean(),
                "std": values.std(),
                "company_count": values.count(),
            }
        )

    return pd.DataFrame(rows)


def main():
    """Main."""
    print("Loading portfolio statistics data...")

    df = load_data()

    print(
        "Financial ratio records:",
        len(df),
    )

    latest = prepare_latest_data(df)

    print(
        "Latest company records:",
        latest["company_id"].nunique(),
    )

    if latest["company_id"].nunique() != 92:
        raise ValueError("Expected 92 companies.")

    stats = calculate_statistics(latest)

    stats[
        [
            "p10",
            "p25",
            "p50",
            "p75",
            "p90",
            "mean",
            "std",
        ]
    ] = stats[
        [
            "p10",
            "p25",
            "p50",
            "p75",
            "p90",
            "mean",
            "std",
        ]
    ].round(4)

    os.makedirs(
        "output",
        exist_ok=True,
    )

    stats.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print()
    print("Portfolio statistics:")

    print(stats.to_string(index=False))

    print()
    print(
        "Created:",
        OUTPUT_PATH,
    )


if __name__ == "__main__":
    main()
