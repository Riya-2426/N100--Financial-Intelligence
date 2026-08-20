import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE = BASE_DIR / "db" / "nifty100.db"
CONFIG_FILE = BASE_DIR / "config" / "screener_config.yaml"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "screener_output.xlsx"


def load_config():
    """Load config."""
    with open(CONFIG_FILE, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_screener_data():
    """Load screener data."""
    conn = sqlite3.connect(DATABASE)

    financial = pd.read_sql_query("SELECT * FROM financial_ratios", conn)

    pnl = pd.read_sql_query(
        """
        SELECT
            company_id,
            year,
            sales,
            net_profit,
            eps,
            dividend_payout
        FROM profitandloss
        """,
        conn,
    )

    market = pd.read_sql_query("SELECT * FROM market_cap", conn)

    companies = pd.read_sql_query(
        """
        SELECT
            id AS company_id,
            company_name,
            roce_percentage,
            roe_percentage
        FROM companies
        """,
        conn,
    )

    sectors = pd.read_sql_query(
        """
        SELECT
            company_id,
            broad_sector,
            sub_sector
        FROM sectors
        """,
        conn,
    )

    conn.close()

    financial = financial.drop_duplicates(subset=["company_id", "year"], keep="last")

    pnl = pnl.drop_duplicates(subset=["company_id", "year"], keep="last")

    financial["year_numeric"] = (
        financial["year"].astype(str).str.extract(r"(\d{4})")[0].astype(float)
    )

    pnl["year_numeric"] = (
        pnl["year"].astype(str).str.extract(r"(\d{4})")[0].astype(float)
    )

    market["year_numeric"] = (
        market["year"].astype(str).str.extract(r"(\d{4})")[0].astype(float)
    )

    market = market.drop_duplicates(subset=["company_id", "year_numeric"], keep="last")

    df = financial.merge(pnl, on=["company_id", "year", "year_numeric"], how="left")

    market_columns = [
        "company_id",
        "year_numeric",
        "market_cap_crore",
        "pe_ratio",
        "pb_ratio",
        "dividend_yield_pct",
    ]

    df = df.merge(market[market_columns], on=["company_id", "year_numeric"], how="left")

    df = df.merge(companies, on="company_id", how="left")

    sectors = sectors.drop_duplicates(subset=["company_id"], keep="last")

    df = df.merge(sectors, on="company_id", how="left")

    return df


def add_debt_declining_flag(df):
    """Add debt declining flag."""
    df = df.copy()

    df["year_numeric"] = df["year"].astype(str).str.extract(r"(\d{4})")[0].astype(float)

    df = df.sort_values(["company_id", "year_numeric"])

    df["previous_debt_to_equity"] = df.groupby("company_id")["debt_to_equity"].shift(1)

    df["debt_declining"] = df["debt_to_equity"] < df["previous_debt_to_equity"]

    return df


def select_latest_company_records(df):
    """Select latest company records."""
    df = df.copy()

    annual = df[df["year_numeric"].notna()].copy()

    latest = (
        annual.sort_values(["company_id", "year_numeric"])
        .groupby("company_id", as_index=False)
        .tail(1)
    )

    return latest.reset_index(drop=True)


def winsorize(series):
    """Winsorize."""
    series = pd.to_numeric(series, errors="coerce")

    if series.dropna().empty:
        return series

    p10 = series.quantile(0.10)
    p90 = series.quantile(0.90)

    return series.clip(lower=p10, upper=p90)


def normalize_0_100(series, inverse=False):
    """Normalize 0 100."""
    values = winsorize(series)

    minimum = values.min()
    maximum = values.max()

    if pd.isna(minimum) or pd.isna(maximum):
        return pd.Series(50.0, index=series.index)

    if maximum == minimum:
        return pd.Series(50.0, index=series.index)

    score = ((values - minimum) / (maximum - minimum)) * 100

    if inverse:
        score = 100 - score

    return score.fillna(50)


def calculate_composite_score(df):
    """Calculate composite score."""
    if "broad_sector" not in df.columns:
        conn = sqlite3.connect(DATABASE)

        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector
            FROM sectors
            """,
            conn,
        )

        conn.close()

        sectors = sectors.drop_duplicates("company_id")

        df = df.merge(sectors, on="company_id", how="left")

    df["npm_score"] = normalize_0_100(df["net_profit_margin_pct"])

    df["roe_score"] = normalize_0_100(df["return_on_equity_pct"])

    df["roce_score"] = normalize_0_100(df["return_on_capital_employed_pct"])

    df["profitability_score"] = (
        df["roe_score"] * 0.15 + df["roce_score"] * 0.10 + df["npm_score"] * 0.10
    )

    df["fcf_score"] = normalize_0_100(df["free_cash_flow_cr"])

    df["cfo_pat_score"] = normalize_0_100(df["cfo_pat_ratio"])

    df["fcf_positive_score"] = np.where(df["free_cash_flow_cr"] > 0, 100, 0)

    df["cash_quality_score"] = (
        df["fcf_score"] * 0.15
        + df["cfo_pat_score"] * 0.10
        + df["fcf_positive_score"] * 0.05
    )

    df["revenue_growth_score"] = normalize_0_100(df["revenue_cagr_5yr"])

    df["pat_growth_score"] = normalize_0_100(df["pat_cagr_5yr"])

    df["growth_score"] = (
        df["revenue_growth_score"] * 0.10 + df["pat_growth_score"] * 0.10
    )

    df["de_score"] = normalize_0_100(df["debt_to_equity"], inverse=True)

    df["icr_score"] = normalize_0_100(df["interest_coverage"])

    df["leverage_score"] = df["de_score"] * 0.10 + df["icr_score"] * 0.05

    df["composite_quality_score"] = (
        df["profitability_score"]
        + df["cash_quality_score"]
        + df["growth_score"]
        + df["leverage_score"]
    )

    df["composite_quality_score"] = df["composite_quality_score"].clip(0, 100).round(2)

    return df


def calculate_sector_relative_score(df):
    """Calculate sector relative score."""
    df = df.copy()

    if "broad_sector" not in df.columns:
        df["sector_relative_score"] = df["composite_quality_score"]
        return df

    def sector_score(group):
        """Sector score."""
        values = group["composite_quality_score"]

        if values.notna().sum() <= 1:
            group["sector_relative_score"] = values
            return group

        group["sector_relative_score"] = normalize_0_100(values).round(2)

        return group

    df = df.groupby("broad_sector", group_keys=False).apply(
        sector_score, include_groups=False
    )

    if "company_id" not in df.columns:
        df = df.reset_index()

    return df


def prepare_scores(df):
    """Prepare scores."""
    df = df.copy()

    if "cfo_pat_ratio" not in df.columns:

        if "free_cash_flow_cr" in df.columns:
            cfo = pd.to_numeric(
                df.get("operating_activity", pd.Series(np.nan, index=df.index)),
                errors="coerce",
            )

            pat = pd.to_numeric(df["net_profit"], errors="coerce")

            df["cfo_pat_ratio"] = np.where(pat != 0, cfo / pat, np.nan)
        else:
            df["cfo_pat_ratio"] = np.nan

    df = calculate_composite_score(df)

    df = calculate_sector_relative_score(df)

    return df


def apply_filter(df, metric, condition):
    """Apply filter."""
    result = df.copy()

    if metric == "debt_to_equity":

        non_financial = (
            result["broad_sector"].fillna("").str.strip().str.lower() != "financials"
        )

        if "min" in condition:
            result = result[
                (~non_financial) | (result["debt_to_equity"] >= condition["min"])
            ]

        if "max" in condition:
            result = result[
                (~non_financial) | (result["debt_to_equity"] <= condition["max"])
            ]

        return result

    if metric == "interest_coverage":

        values = result["interest_coverage"].fillna(float("inf"))

        if "min" in condition:
            result = result[values >= condition["min"]]

        if "max" in condition:
            result = result[values <= condition["max"]]

        return result

    if metric == "debt_declining":

        if condition is True:
            return result[result["debt_declining"] == True]

        return result

    if metric not in result.columns:
        raise ValueError(f"Metric '{metric}' not found")

    if "min" in condition:
        result = result[result[metric].notna() & (result[metric] >= condition["min"])]

    if "max" in condition:
        result = result[result[metric].notna() & (result[metric] <= condition["max"])]

    return result


def apply_filters(df, filters):
    """Apply filters."""
    if "broad_sector" not in df.columns:
        conn = sqlite3.connect(DATABASE)

        sectors = pd.read_sql_query(
            """
            SELECT company_id, broad_sector
            FROM sectors
            """,
            conn,
        )

        conn.close()

        sectors = sectors.drop_duplicates("company_id")

        df = df.merge(sectors, on="company_id", how="left")

    result = df.copy()

    for metric, condition in filters.items():
        result = apply_filter(result, metric, condition)

    return result


def run_screener(preset_name):
    """Run screener."""
    config = load_config()

    if preset_name not in config["presets"]:
        raise ValueError(f"Unknown preset: {preset_name}")

    filters = config["presets"][preset_name]["filters"]

    df = load_screener_data()

    df = add_debt_declining_flag(df)

    df = select_latest_company_records(df)

    df = prepare_scores(df)

    df = apply_filters(df, filters)

    df = df.sort_values("composite_quality_score", ascending=False)

    return df.reset_index(drop=True)


def get_export_columns(df):
    """Get export columns."""
    preferred = [
        "company_id",
        "company_name",
        "year",
        "broad_sector",
        "sub_sector",
        "market_cap_crore",
        "pe_ratio",
        "pb_ratio",
        "dividend_yield_pct",
        "sales",
        "net_profit",
        "eps",
        "dividend_payout",
        "net_profit_margin_pct",
        "operating_profit_margin_pct",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "return_on_assets_pct",
        "debt_to_equity",
        "interest_coverage",
        "asset_turnover",
        "free_cash_flow_cr",
        "capex_pct",
        "revenue_cagr_3yr",
        "revenue_cagr_5yr",
        "pat_cagr_3yr",
        "pat_cagr_5yr",
        "eps_cagr_3yr",
        "eps_cagr_5yr",
        "cfo_pat_ratio",
        "composite_quality_score",
        "sector_relative_score",
    ]

    return [col for col in preferred if col in df.columns]


def export_screener_results(results):
    """Export screener results."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:

        for preset_name, df in results.items():

            export_df = df[get_export_columns(df)].copy()

            export_df = export_df.sort_values(
                "composite_quality_score", ascending=False
            )

            sheet_name = preset_name[:31]

            export_df.to_excel(writer, sheet_name=sheet_name, index=False)

    workbook = load_workbook(OUTPUT_FILE)

    green_fill = PatternFill(fill_type="solid", fgColor="C6EFCE")

    red_fill = PatternFill(fill_type="solid", fgColor="FFC7CE")

    for preset_name, df in results.items():

        sheet_name = preset_name[:31]

        ws = workbook[sheet_name]

        config = load_config()

        filters = config["presets"][preset_name]["filters"]

        header_map = {}

        for cell in ws[1]:
            header_map[cell.value] = cell.column

        for metric, condition in filters.items():

            if metric not in header_map:
                continue

            column = header_map[metric]

            for row in range(2, ws.max_row + 1):

                cell = ws.cell(row=row, column=column)

                value = cell.value

                if value is None:
                    continue

                passed = True

                if isinstance(condition, dict):

                    if "min" in condition:
                        passed = value >= condition["min"]

                    if "max" in condition and passed:
                        passed = value <= condition["max"]

                if passed:
                    cell.fill = green_fill
                else:
                    cell.fill = red_fill

    workbook.save(OUTPUT_FILE)


def test_all_presets():
    """Test all presets."""
    config = load_config()

    results = {}

    print("\n" + "=" * 60)
    print("DAY 17 — COMPOSITE SCORE & EXPORT")
    print("=" * 60)

    for preset_key, preset_info in config["presets"].items():

        result = run_screener(preset_key)

        results[preset_key] = result

        print(f"{preset_info['name']:<25}" f": {len(result):>3} companies")

    return results


if __name__ == "__main__":

    print("=" * 60)
    print("SPRINT 3 — DAY 17")
    print("=" * 60)

    results = test_all_presets()

    print("\nComposite Score Range:")

    for name, df in results.items():

        if len(df) > 0:

            print(
                f"{name:<25}: "
                f"{df['composite_quality_score'].min():.2f}"
                f" - "
                f"{df['composite_quality_score'].max():.2f}"
            )

    export_screener_results(results)

    print("\n" + "=" * 60)
    print("Excel Export Completed")
    print("=" * 60)

    print(f"\nFile created:\n{OUTPUT_FILE}")
