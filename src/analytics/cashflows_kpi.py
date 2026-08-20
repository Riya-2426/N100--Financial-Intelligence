import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")

INTELLIGENCE_FILE = OUTPUT_DIR / "cashflow_intelligence.xlsx"
DISTRESS_FILE = OUTPUT_DIR / "distress_alerts.csv"
CAPITAL_ALLOCATION_FILE = OUTPUT_DIR / "capital_allocation.csv"


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE_PATH)


def load_data():
    """Load data."""
    conn = get_connection()

    cashflow = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            operating_activity,
            investing_activity,
            financing_activity,
            net_cash_flow
        FROM cashflow
        """,
        conn,
    )

    profit = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            sales,
            net_profit
        FROM profitandloss
        """,
        conn,
    )

    ratios = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            free_cash_flow_cr
        FROM financial_ratios
        """,
        conn,
    )

    balance = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            borrowings
        FROM balancesheet
        """,
        conn,
    )

    sectors = pd.read_sql_query(
        """
        SELECT *
        FROM sectors
        """,
        conn,
    )

    conn.close()

    return cashflow, profit, ratios, balance, sectors


def clean_year(df):
    """Clean year."""
    df = df.copy()

    df["year_num"] = pd.to_numeric(
        df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )

    return df[df["year_num"].notna()].copy()


def calculate_cagr(start_value, end_value, years):
    """Calculate cagr."""
    if (
        pd.isna(start_value)
        or pd.isna(end_value)
        or start_value <= 0
        or end_value <= 0
        or years <= 0
    ):
        return np.nan

    return ((end_value / start_value) ** (1 / years) - 1) * 100


def free_cash_flow(cfo, cfi):
    """
    Calculate free cash flow as operating cash flow plus investing cash flow.
    """
    if cfo is None or cfi is None:
        return None

    if pd.isna(cfo) or pd.isna(cfi):
        return None

    return cfo + cfi


def cfo_quality_score(cfo, pat):
    """
    Calculate CFO-to-PAT quality ratio and classify earnings quality.
    """
    if pat is None or pd.isna(pat) or pat == 0:
        return None, None

    if cfo is None or pd.isna(cfo):
        return None, None

    score = cfo / pat

    if score > 1.0:
        label = "High Quality"
    elif score >= 0.5:
        label = "Moderate"
    else:
        label = "Accrual Risk"

    return round(score, 2), label


def capex_intensity(cfi, sales):
    """
    Calculate CapEx intensity as absolute investing cash flow divided by sales.
    """
    if sales is None or pd.isna(sales) or sales == 0:
        return None, None

    if cfi is None or pd.isna(cfi):
        return None, None

    value = (abs(cfi) / abs(sales)) * 100

    if value < 3:
        label = "Asset Light"
    elif value <= 8:
        label = "Moderate"
    else:
        label = "Capital Intensive"

    return round(value, 2), label


def fcf_conversion(fcf, pat):
    """
    Calculate free cash flow conversion as FCF divided by PAT.
    """
    if pat is None or pd.isna(pat) or pat == 0:
        return None

    if fcf is None or pd.isna(fcf):
        return None

    return round((fcf / pat) * 100, 2)


def capital_allocation_pattern(cfo, cfi, cff, fcf_conversion_value=None):
    """
    Classify a company's capital allocation pattern.
    """

    if cfo is None or cfi is None or cff is None:
        return "Mixed"

    if pd.isna(cfo) or pd.isna(cfi) or pd.isna(cff):
        return "Mixed"

    # 1. Growth funded by debt
    # Negative operating cash flow + negative investing cash flow
    # financed by positive financing cash flow.
    if cfo < 0 and cfi < 0 and cff > 0:
        return "Growth Funded by Debt"

    # 2. Distress signal
    # Negative CFO supported by financing cash inflows,
    # but not simultaneously showing negative investing cash flow.
    if cfo < 0 and cff > 0:
        return "Distress Signal"

    # 3. Pre-Revenue
    if cfo < 0 and cfi < 0 and cff < 0:
        return "Pre-Revenue"

    # 4. Liquidating Assets
    if cfo > 0 and cfi > 0 and cff < 0:
        return "Liquidating Assets"

    # 5. Cash Accumulator
    if cfo > 0 and cfi > 0 and cff > 0:
        return "Cash Accumulator"

    # 6. Reinvestor
    if (
        cfo > 0
        and cfi < 0
        and cff < 0
        and (fcf_conversion_value is None or fcf_conversion_value < 1.0)
    ):
        return "Reinvestor"

    # 7. Shareholder Returns
    if (
        cfo > 0
        and cfi < 0
        and cff < 0
        and fcf_conversion_value is not None
        and fcf_conversion_value >= 1.0
    ):
        return "Shareholder Returns"

    return "Mixed"


def calculate_company_metrics(
    company_id, cashflow, profit, ratios, balance, sector_name
):
    """Calculate company metrics."""
    cf = clean_year(cashflow[cashflow["company_id"] == company_id]).sort_values(
        "year_num"
    )

    pl = clean_year(profit[profit["company_id"] == company_id]).sort_values("year_num")

    clean_year(ratios[ratios["company_id"] == company_id]).sort_values("year_num")

    bs = clean_year(balance[balance["company_id"] == company_id]).sort_values(
        "year_num"
    )

    if cf.empty:
        return None, None

    cf["cfo"] = pd.to_numeric(cf["operating_activity"], errors="coerce")

    cf["cfi"] = pd.to_numeric(cf["investing_activity"], errors="coerce")

    cf["cff"] = pd.to_numeric(cf["financing_activity"], errors="coerce")

    cf["fcf"] = cf["cfo"] + cf["cfi"]

    pl["sales"] = pd.to_numeric(pl["sales"], errors="coerce")

    pl["net_profit"] = pd.to_numeric(pl["net_profit"], errors="coerce")

    bs["borrowings"] = pd.to_numeric(bs["borrowings"], errors="coerce")

    merged = cf.merge(
        pl[["year_num", "sales", "net_profit"]], on="year_num", how="left"
    )

    merged = merged.sort_values("year_num")

    merged["cfo_pat_ratio"] = np.where(
        merged["net_profit"] != 0, merged["cfo"] / merged["net_profit"], np.nan
    )

    five_year = merged.tail(5)

    cfo_quality_score = (
        five_year["cfo_pat_ratio"].replace([np.inf, -np.inf], np.nan).mean()
    )

    if pd.isna(cfo_quality_score):

        cfo_quality_label = "Accrual Risk"

    elif cfo_quality_score > 1.0:

        cfo_quality_label = "High Quality"

    elif cfo_quality_score >= 0.5:

        cfo_quality_label = "Moderate"

    else:

        cfo_quality_label = "Accrual Risk"

    latest = merged.iloc[-1]

    if pd.notna(latest["sales"]) and latest["sales"] != 0:

        capex_intensity = (abs(latest["cfi"]) / abs(latest["sales"])) * 100

    else:

        capex_intensity = np.nan

    if pd.isna(capex_intensity):

        capex_label = "Unknown"

    elif capex_intensity < 3:

        capex_label = "Asset Light"

    elif capex_intensity <= 8:

        capex_label = "Moderate"

    else:

        capex_label = "Capital Intensive"

    distress_flag = latest["cfo"] < 0 and latest["cff"] > 0

    borrowings_latest = np.nan
    borrowings_previous = np.nan

    if not bs.empty:

        bs_sorted = bs.sort_values("year_num")

        borrowings_latest = bs_sorted.iloc[-1]["borrowings"]

        if len(bs_sorted) >= 2:

            borrowings_previous = bs_sorted.iloc[-2]["borrowings"]

    deleveraging_flag = (
        latest["cff"] < 0
        and pd.notna(borrowings_latest)
        and pd.notna(borrowings_previous)
        and borrowings_latest < borrowings_previous
    )

    fcf_values = merged[["year_num", "fcf"]].dropna()

    fcf_cagr_5yr = np.nan

    if len(fcf_values) >= 2:

        latest_year = fcf_values.iloc[-1]["year_num"]

        target_year = latest_year - 5

        earlier = fcf_values[fcf_values["year_num"] <= target_year]

        if not earlier.empty:

            start = earlier.iloc[-1]["fcf"]
            end = fcf_values.iloc[-1]["fcf"]

            fcf_cagr_5yr = calculate_cagr(
                start, end, latest_year - earlier.iloc[-1]["year_num"]
            )

    latest_fcf = latest["fcf"]
    latest_pat = latest["net_profit"]

    if pd.notna(latest_pat) and latest_pat != 0:

        fcf_conversion = (latest_fcf / latest_pat) * 100

    else:

        fcf_conversion = np.nan

    if distress_flag:

        capital_allocation_label = "Distress Signal"

    elif deleveraging_flag:

        capital_allocation_label = "Deleveraging"

    else:

        capital_allocation_label = "Normal"

    result = {
        "company_id": company_id,
        "sector": sector_name,
        "cfo_quality_score": (
            round(cfo_quality_score, 2) if pd.notna(cfo_quality_score) else np.nan
        ),
        "cfo_quality_label": cfo_quality_label,
        "capex_intensity_pct": (
            round(capex_intensity, 2) if pd.notna(capex_intensity) else np.nan
        ),
        "capex_label": capex_label,
        "fcf_cagr_5yr": round(fcf_cagr_5yr, 2) if pd.notna(fcf_cagr_5yr) else np.nan,
        "fcf_conversion_pct": (
            round(fcf_conversion, 2) if pd.notna(fcf_conversion) else np.nan
        ),
        "distress_flag": "YES" if distress_flag else "NO",
        "deleveraging_flag": "YES" if deleveraging_flag else "NO",
        "capital_allocation_label": capital_allocation_label,
    }

    distress = None

    if distress_flag:

        distress = {
            "company_id": company_id,
            "sector": sector_name,
            "cfo_value": latest["cfo"],
            "cff_value": latest["cff"],
            "latest_net_profit": latest["net_profit"],
        }

    return result, distress


def get_sector_column(sectors):
    """Get sector column."""
    columns = [
        col for col in sectors.columns if col.lower() in ["sector", "sector_name"]
    ]

    if columns:
        return columns[0]

    return None


def main():
    """Main."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading cash flow intelligence data...")

    cashflow, profit, ratios, balance, sectors = load_data()

    sector_column = get_sector_column(sectors)

    if sector_column is None:

        sectors_map = {}

    else:

        sectors_map = dict(zip(sectors["company_id"], sectors[sector_column]))

    company_ids = sorted(cashflow["company_id"].dropna().unique())

    results = []
    distress_results = []

    for company_id in company_ids:

        sector_name = sectors_map.get(company_id, "Unknown")

        result, distress = calculate_company_metrics(
            company_id, cashflow, profit, ratios, balance, sector_name
        )

        if result is not None:

            results.append(result)

        if distress is not None:

            distress_results.append(distress)

    intelligence = pd.DataFrame(results)

    required_columns = [
        "company_id",
        "sector",
        "cfo_quality_score",
        "cfo_quality_label",
        "capex_intensity_pct",
        "capex_label",
        "fcf_cagr_5yr",
        "fcf_conversion_pct",
        "distress_flag",
        "deleveraging_flag",
        "capital_allocation_label",
    ]

    intelligence = intelligence[required_columns]

    if CAPITAL_ALLOCATION_FILE.exists():

        allocation = pd.read_csv(CAPITAL_ALLOCATION_FILE)

        allocation = clean_year(allocation)

        allocation = (
            allocation.sort_values(["company_id", "year_num"])
            .groupby("company_id")
            .tail(1)
        )

        allocation = allocation[["company_id", "pattern_label"]].rename(
            columns={"pattern_label": "capital_allocation_label"}
        )

        intelligence = intelligence.drop(columns=["capital_allocation_label"])

        intelligence = intelligence.merge(allocation, on="company_id", how="left")

    intelligence.to_excel(INTELLIGENCE_FILE, index=False)

    distress_df = pd.DataFrame(
        distress_results,
        columns=["company_id", "sector", "cfo_value", "cff_value", "latest_net_profit"],
    )

    distress_df.to_csv(DISTRESS_FILE, index=False)

    print(f"\nCompanies processed: " f"{len(intelligence)}")

    print(f"Distress signals: " f"{len(distress_df)}")

    print(f"\nCreated: " f"{INTELLIGENCE_FILE}")

    print(f"Created: " f"{DISTRESS_FILE}")

    print("\nCFO Quality distribution:")

    print(intelligence["cfo_quality_label"].value_counts())

    print("\nCapEx distribution:")

    print(intelligence["capex_label"].value_counts())


if __name__ == "__main__":
    main()
