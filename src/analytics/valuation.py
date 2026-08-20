import sqlite3
from pathlib import Path

import pandas as pd

DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")

SUMMARY_FILE = OUTPUT_DIR / "valuation_summary.xlsx"
FLAGS_FILE = OUTPUT_DIR / "valuation_flags.csv"


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE_PATH)


def load_data():
    """Load data."""
    conn = get_connection()

    ratios = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            free_cash_flow_cr,
            composite_quality_score
        FROM financial_ratios
        """,
        conn,
    )

    market_cap = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            market_cap_crore,
            enterprise_value_crore,
            pe_ratio,
            pb_ratio,
            ev_ebitda,
            dividend_yield_pct
        FROM market_cap
        """,
        conn,
    )

    companies = pd.read_sql_query(
        """
        SELECT
            id AS company_id,
            company_name
        FROM companies
        """,
        conn,
    )

    conn.close()

    return ratios, market_cap, companies


def get_latest_data(df):
    """Get latest data."""
    df = df.copy()

    df["year_num"] = pd.to_numeric(
        df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )

    df = df[df["year_num"].notna()]

    return (
        df.sort_values(["company_id", "year_num"])
        .groupby("company_id")
        .tail(1)
        .drop(columns=["year_num"], errors="ignore")
    )


def calculate_valuation():
    """Calculate valuation."""
    ratios, market_cap, companies = load_data()

    ratios_latest = get_latest_data(ratios)

    market_latest = get_latest_data(market_cap)

    df = companies.merge(ratios_latest, on="company_id", how="left")

    df = df.merge(
        market_latest, on="company_id", how="left", suffixes=("_ratio", "_market")
    )

    df["free_cash_flow_cr"] = pd.to_numeric(df["free_cash_flow_cr"], errors="coerce")

    df["market_cap_crore"] = pd.to_numeric(df["market_cap_crore"], errors="coerce")

    df["enterprise_value_crore"] = pd.to_numeric(
        df["enterprise_value_crore"], errors="coerce"
    )

    df["pe_ratio"] = pd.to_numeric(df["pe_ratio"], errors="coerce")

    df["pb_ratio"] = pd.to_numeric(df["pb_ratio"], errors="coerce")

    df["ev_ebitda"] = pd.to_numeric(df["ev_ebitda"], errors="coerce")

    df["dividend_yield_pct"] = pd.to_numeric(df["dividend_yield_pct"], errors="coerce")

    valid_market_cap = df["market_cap_crore"].notna() & (df["market_cap_crore"] > 0)

    valid_fcf = df["free_cash_flow_cr"].notna()

    df["fcf_yield_pct"] = pd.NA

    valid_data = valid_market_cap & valid_fcf

    df.loc[valid_data, "fcf_yield_pct"] = (
        df.loc[valid_data, "free_cash_flow_cr"]
        / df.loc[valid_data, "market_cap_crore"]
        * 100
    )

    df["valuation_flag"] = "No Data"

    valid_yield = df["fcf_yield_pct"].notna()

    df.loc[valid_yield & (df["fcf_yield_pct"] >= 5), "valuation_flag"] = "Discount"

    df.loc[
        valid_yield & (df["fcf_yield_pct"] >= 2) & (df["fcf_yield_pct"] < 5),
        "valuation_flag",
    ] = "Fair Value"

    df.loc[valid_yield & (df["fcf_yield_pct"] < 2), "valuation_flag"] = "Caution"

    df["valuation_reason"] = ""

    df.loc[df["valuation_flag"] == "Discount", "valuation_reason"] = (
        "High FCF yield indicates " "relatively attractive valuation."
    )

    df.loc[df["valuation_flag"] == "Fair Value", "valuation_reason"] = (
        "FCF yield falls within " "the moderate valuation range."
    )

    df.loc[df["valuation_flag"] == "Caution", "valuation_reason"] = (
        "Low FCF yield may indicate " "a relatively expensive valuation."
    )

    df.loc[df["valuation_flag"] == "No Data", "valuation_reason"] = (
        "Insufficient FCF or " "market-cap data."
    )

    columns = [
        "company_id",
        "company_name",
        "year_market",
        "free_cash_flow_cr",
        "market_cap_crore",
        "enterprise_value_crore",
        "fcf_yield_pct",
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "dividend_yield_pct",
        "composite_quality_score",
        "valuation_flag",
        "valuation_reason",
    ]

    available_columns = [col for col in columns if col in df.columns]

    summary = df[available_columns].copy()

    summary = summary.rename(columns={"year_market": "year"})

    summary = summary.sort_values("company_name")

    return summary


def save_outputs(summary):
    """Save outputs."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary.to_excel(SUMMARY_FILE, index=False)

    flags = summary[summary["valuation_flag"].isin(["Discount", "Caution"])].copy()

    flags.to_csv(FLAGS_FILE, index=False)

    return flags


def main():
    """Main."""
    summary = calculate_valuation()

    save_outputs(summary)

    print(f"Companies processed: " f"{len(summary)}")

    print(f"Discount companies: " f"{(
            summary["valuation_flag"]
            == "Discount"
        ).sum()}")

    print(f"Caution companies: " f"{(
            summary["valuation_flag"]
            == "Caution"
        ).sum()}")

    print(f"Fair Value companies: " f"{(
            summary["valuation_flag"]
            == "Fair Value"
        ).sum()}")

    print(f"No Data companies: " f"{(
            summary["valuation_flag"]
            == "No Data"
        ).sum()}")

    print(f"\nCreated: " f"{SUMMARY_FILE}")

    print(f"Created: " f"{FLAGS_FILE}")


if __name__ == "__main__":
    main()
