import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd

from src.analytics.compute_ratios import (
    compute_basic_ratios,
    compute_cagr,
    compute_cashflow_kpis,
    compute_quality_score,
    prepare_data,
)


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DATABASE = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "data" / "output"


# ============================================================
# BUILD RATIO DATAFRAME
# ============================================================

def build_ratio_dataframe():
    """Build complete financial ratio dataframe."""

    df = prepare_data()

    df = compute_basic_ratios(df)

    df = compute_cagr(df)

    df = compute_cashflow_kpis(df)

    df = compute_quality_score(df)

    return df


# ============================================================
# UPDATE DATABASE
# ============================================================

def update_database():
    """Calculate financial ratios and update SQLite database."""

    # Make sure output directory exists
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Build dataframe
    # --------------------------------------------------------

    df = build_ratio_dataframe()

    # --------------------------------------------------------
    # Columns to store in financial_ratios
    # --------------------------------------------------------

    ratio_columns = [
        "company_id",
        "year",

        # Profitability
        "net_profit_margin_pct",
        "operating_profit_margin_pct",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "return_on_assets_pct",

        # Leverage & Efficiency
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",

        # Cash Flow
        "free_cash_flow_cr",
        "capex_pct",

        # CAGR
        "revenue_cagr_3yr",
        "revenue_cagr_5yr",
        "pat_cagr_3yr",
        "pat_cagr_5yr",
        "eps_cagr_3yr",
        "eps_cagr_5yr",

        # Quality
        "composite_quality_score",
    ]

    # --------------------------------------------------------
    # Verify columns exist
    # --------------------------------------------------------

    missing_columns = [
        column
        for column in ratio_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required financial ratio columns: "
            + ", ".join(missing_columns)
        )

    # --------------------------------------------------------
    # Create final ratio dataframe
    # --------------------------------------------------------

    ratios = df[ratio_columns].copy()

    source_rows = len(df)

    # --------------------------------------------------------
    # Connect to database
    # --------------------------------------------------------

    conn = sqlite3.connect(DATABASE)

    try:

        # ----------------------------------------------------
        # Update financial_ratios table
        # ----------------------------------------------------

        ratios.to_sql(
            "financial_ratios",
            conn,
            if_exists="replace",
            index=False,
        )

        # ----------------------------------------------------
        # Verify actual database row count
        # ----------------------------------------------------

        count = pd.read_sql(
            "SELECT COUNT(*) AS total FROM financial_ratios",
            conn,
        )

        output_rows = int(
            count.iloc[0]["total"]
        )

        # ----------------------------------------------------
        # Determine status
        # ----------------------------------------------------

        if output_rows == source_rows:
            status = "SUCCESS"
        else:
            status = "FAILED"

        # ----------------------------------------------------
        # Create audit record
        # ----------------------------------------------------

        audit = pd.DataFrame(
            [
                {
                    "table": "financial_ratios",
                    "source": (
                        "profitandloss + "
                        "balancesheet + "
                        "cashflow"
                    ),
                    "source_rows": source_rows,
                    "output_rows": output_rows,
                    "rejected_rows": 0,
                    "status": status,
                    "timestamp": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                }
            ]
        )

        # ----------------------------------------------------
        # Save audit CSV
        # ----------------------------------------------------

        audit_path = (
            OUTPUT_DIR /
            "financial_ratios_audit.csv"
        )

        audit.to_csv(
            audit_path,
            index=False
        )

        # ----------------------------------------------------
        # Console output
        # ----------------------------------------------------

        print("\n==============================")
        print("financial_ratios Updated")
        print("==============================")

        print(count)

        print("\nFinancial Ratios Audit Saved")
        print(audit_path)

        print("\nAudit")
        print("-" * 60)
        print(audit.to_string(index=False))

    finally:

        conn.close()


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    update_database()