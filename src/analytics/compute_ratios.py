import sqlite3

import pandas as pd

from src.analytics.cagr import (
    eps_cagr,
    pat_cagr,
    revenue_cagr,
)
from src.analytics.cashflows_kpi import (
    capex_intensity,
    capital_allocation_pattern,
    cfo_quality_score,
    fcf_conversion,
    free_cash_flow,
)
from src.analytics.leverage import (
    asset_turnover,
    debt_to_equity,
    high_leverage_flag,
    interest_coverage_label,
    interest_coverage_ratio,
    interest_coverage_warning,
    net_debt,
)
from src.analytics.ratios import (
    net_profit_margin,
    operating_profit_margin,
    opm_mismatch,
    return_on_assets,
    return_on_capital_employed,
    return_on_equity,
)

DATABASE = "db/nifty100.db"


def load_tables():
    """Load tables."""
    conn = sqlite3.connect(DATABASE)

    companies = pd.read_sql("SELECT * FROM companies", conn)
    profitandloss = pd.read_sql("SELECT * FROM profitandloss", conn)
    balancesheet = pd.read_sql("SELECT * FROM balancesheet", conn)
    cashflow = pd.read_sql("SELECT * FROM cashflow", conn)
    sectors = pd.read_sql("SELECT * FROM sectors", conn)

    conn.close()

    return (
        companies,
        profitandloss,
        balancesheet,
        cashflow,
        sectors,
    )


def prepare_data():
    """Prepare data."""
    (
        companies,
        profitandloss,
        balancesheet,
        cashflow,
        sectors,
    ) = load_tables()

    profitandloss["year"] = profitandloss["year"].astype(str)
    balancesheet["year"] = balancesheet["year"].astype(str)
    cashflow["year"] = cashflow["year"].astype(str)

    print("=" * 60)
    print("Checking Duplicate (company_id, year)")
    print("=" * 60)

    for name, df in [
        ("profitandloss", profitandloss),
        ("balancesheet", balancesheet),
        ("cashflow", cashflow),
    ]:
        dups = df[df.duplicated(["company_id", "year"], keep=False)]
        print(f"{name:<15} Duplicate Rows : {len(dups)}")

    profitandloss = profitandloss.drop_duplicates(
        subset=["company_id", "year"],
        keep="first",
    )

    balancesheet = balancesheet.drop_duplicates(
        subset=["company_id", "year"],
        keep="first",
    )

    cashflow = cashflow.drop_duplicates(
        subset=["company_id", "year"],
        keep="first",
    )

    print("\nAfter Removing Duplicates")
    print("-" * 60)
    print("Profit & Loss :", len(profitandloss))
    print("Balance Sheet :", len(balancesheet))
    print("Cashflow      :", len(cashflow))

    df = profitandloss.merge(
        balancesheet,
        on=["company_id", "year"],
        how="left",
        suffixes=("", "_bs"),
    )

    df = df.merge(
        cashflow,
        on=["company_id", "year"],
        how="left",
        suffixes=("", "_cf"),
    )

    df = df.merge(
        companies[
            [
                "id",
                "company_name",
                "roce_percentage",
                "roe_percentage",
            ]
        ],
        left_on="company_id",
        right_on="id",
        how="left",
    )

    df = df.merge(
        sectors[
            [
                "company_id",
                "broad_sector",
                "sub_sector",
            ]
        ],
        on="company_id",
        how="left",
    )

    print("\n" + "=" * 60)
    print("Merged Dataset")
    print("=" * 60)
    print("Shape :", df.shape)
    print("\nColumns")
    print(df.columns.tolist())
    print("\nFirst 5 Rows")
    print(df.head())

    return df


def compute_basic_ratios(df):
    """Compute basic ratios."""
    df["net_profit_margin_pct"] = df.apply(
        lambda x: net_profit_margin(
            x["net_profit"],
            x["sales"],
        ),
        axis=1,
    )

    df["operating_profit_margin_pct"] = df.apply(
        lambda x: operating_profit_margin(
            x["operating_profit"],
            x["sales"],
        ),
        axis=1,
    )

    df["opm_mismatch"] = df.apply(
        lambda x: opm_mismatch(
            x["operating_profit_margin_pct"],
            x["opm_percentage"],
        ),
        axis=1,
    )

    df["return_on_equity_pct"] = df.apply(
        lambda x: return_on_equity(
            x["net_profit"],
            x["equity_capital"],
            x["reserves"],
        ),
        axis=1,
    )

    df["return_on_capital_employed_pct"] = df.apply(
        lambda x: return_on_capital_employed(
            x["operating_profit"] + x["other_income"],
            x["equity_capital"],
            x["reserves"],
            x["borrowings"],
        ),
        axis=1,
    )

    df["return_on_assets_pct"] = df.apply(
        lambda x: return_on_assets(
            x["net_profit"],
            x["total_assets"],
        ),
        axis=1,
    )

    df["debt_to_equity"] = df.apply(
        lambda x: debt_to_equity(
            x["borrowings"],
            x["equity_capital"],
            x["reserves"],
        ),
        axis=1,
    )

    df["high_leverage_flag"] = df.apply(
        lambda x: high_leverage_flag(
            x["debt_to_equity"],
            x["broad_sector"],
        ),
        axis=1,
    )

    df["interest_coverage"] = df.apply(
        lambda x: interest_coverage_ratio(
            x["operating_profit"],
            x["other_income"],
            x["interest"],
        ),
        axis=1,
    )

    df["interest_coverage_label"] = df.apply(
        lambda x: interest_coverage_label(
            x["interest_coverage"],
        ),
        axis=1,
    )

    df["interest_coverage_warning"] = df.apply(
        lambda x: interest_coverage_warning(
            x["interest_coverage"],
        ),
        axis=1,
    )

    df["net_debt"] = df.apply(
        lambda x: net_debt(
            x["borrowings"],
            x["investments"],
        ),
        axis=1,
    )

    df["asset_turnover"] = df.apply(
        lambda x: asset_turnover(
            x["sales"],
            x["total_assets"],
        ),
        axis=1,
    )

    print("\nBasic KPI Calculation Completed\n")

    print(
        df[
            [
                "company_id",
                "year",
                "net_profit_margin_pct",
                "operating_profit_margin_pct",
                "return_on_equity_pct",
                "return_on_capital_employed_pct",
                "return_on_assets_pct",
                "debt_to_equity",
                "high_leverage_flag",
                "interest_coverage",
                "interest_coverage_label",
                "interest_coverage_warning",
                "net_debt",
                "asset_turnover",
            ]
        ].head()
    )

    return df


def compute_cagr(df):
    """Compute cagr."""
    df = df.sort_values(by=["company_id", "year"]).reset_index(drop=True)

    df["revenue_cagr_3yr"] = None
    df["revenue_cagr_3yr_flag"] = None

    df["revenue_cagr_5yr"] = None
    df["revenue_cagr_5yr_flag"] = None

    df["pat_cagr_3yr"] = None
    df["pat_cagr_3yr_flag"] = None

    df["pat_cagr_5yr"] = None
    df["pat_cagr_5yr_flag"] = None

    df["eps_cagr_3yr"] = None
    df["eps_cagr_3yr_flag"] = None

    df["eps_cagr_5yr"] = None
    df["eps_cagr_5yr_flag"] = None

    for company in df["company_id"].unique():

        company_df = df[df["company_id"] == company]

        company_df = company_df.reset_index()

        for i in range(len(company_df)):

            current_index = company_df.loc[i, "index"]

            if i >= 3:

                value, flag = revenue_cagr(
                    company_df.loc[i - 3, "sales"],
                    company_df.loc[i, "sales"],
                    3,
                )

                df.loc[current_index, "revenue_cagr_3yr"] = value
                df.loc[current_index, "revenue_cagr_3yr_flag"] = flag

                value, flag = pat_cagr(
                    company_df.loc[i - 3, "net_profit"],
                    company_df.loc[i, "net_profit"],
                    3,
                )

                df.loc[current_index, "pat_cagr_3yr"] = value
                df.loc[current_index, "pat_cagr_3yr_flag"] = flag

                value, flag = eps_cagr(
                    company_df.loc[i - 3, "eps"],
                    company_df.loc[i, "eps"],
                    3,
                )

                df.loc[current_index, "eps_cagr_3yr"] = value
                df.loc[current_index, "eps_cagr_3yr_flag"] = flag

            else:

                df.loc[current_index, "revenue_cagr_3yr_flag"] = "INSUFFICIENT"
                df.loc[current_index, "pat_cagr_3yr_flag"] = "INSUFFICIENT"
                df.loc[current_index, "eps_cagr_3yr_flag"] = "INSUFFICIENT"

            if i >= 5:

                value, flag = revenue_cagr(
                    company_df.loc[i - 5, "sales"],
                    company_df.loc[i, "sales"],
                    5,
                )

                df.loc[current_index, "revenue_cagr_5yr"] = value
                df.loc[current_index, "revenue_cagr_5yr_flag"] = flag

                value, flag = pat_cagr(
                    company_df.loc[i - 5, "net_profit"],
                    company_df.loc[i, "net_profit"],
                    5,
                )

                df.loc[current_index, "pat_cagr_5yr"] = value
                df.loc[current_index, "pat_cagr_5yr_flag"] = flag

                value, flag = eps_cagr(
                    company_df.loc[i - 5, "eps"],
                    company_df.loc[i, "eps"],
                    5,
                )

                df.loc[current_index, "eps_cagr_5yr"] = value
                df.loc[current_index, "eps_cagr_5yr_flag"] = flag

            else:

                df.loc[current_index, "revenue_cagr_5yr_flag"] = "INSUFFICIENT"
                df.loc[current_index, "pat_cagr_5yr_flag"] = "INSUFFICIENT"
                df.loc[current_index, "eps_cagr_5yr_flag"] = "INSUFFICIENT"

    print("\nCAGR Calculation Completed\n")

    print(
        df[
            [
                "company_id",
                "year",
                "revenue_cagr_3yr",
                "revenue_cagr_5yr",
                "pat_cagr_3yr",
                "eps_cagr_3yr",
            ]
        ].head(15)
    )

    return df


def compute_cashflow_kpis(df):
    """Compute cashflow kpis."""
    df["free_cash_flow_cr"] = df.apply(
        lambda x: free_cash_flow(
            x["operating_activity"],
            x["investing_activity"],
        ),
        axis=1,
    )

    df["cfo_pat_ratio"] = (df["operating_activity"] / df["net_profit"]).replace(
        [float("inf"), float("-inf")], None
    )

    df["cfo_quality_score"] = df.apply(
        lambda x: cfo_quality_score(
            x["operating_activity"],
            x["net_profit"],
        )[0],
        axis=1,
    )

    df["cfo_quality_label"] = df.apply(
        lambda x: cfo_quality_score(
            x["operating_activity"],
            x["net_profit"],
        )[1],
        axis=1,
    )

    df["capex_pct"] = df.apply(
        lambda x: capex_intensity(
            x["investing_activity"],
            x["sales"],
        )[0],
        axis=1,
    )

    df["capex_label"] = df.apply(
        lambda x: capex_intensity(
            x["investing_activity"],
            x["sales"],
        )[1],
        axis=1,
    )

    df["fcf_conversion_pct"] = df.apply(
        lambda x: fcf_conversion(
            x["free_cash_flow_cr"],
            x["operating_profit"],
        ),
        axis=1,
    )

    df["capital_allocation_pattern"] = df.apply(
        lambda x: capital_allocation_pattern(
            x["operating_activity"],
            x["investing_activity"],
            x["financing_activity"],
            x["cfo_pat_ratio"],
        ),
        axis=1,
    )

    return df


def compute_quality_score(df):
    """Compute quality score."""
    score = []

    for _, row in df.iterrows():

        s = 0

        if row["return_on_equity_pct"] is not None and row["return_on_equity_pct"] > 15:
            s += 2

        if (
            row["net_profit_margin_pct"] is not None
            and row["net_profit_margin_pct"] > 10
        ):
            s += 2

        if row["debt_to_equity"] is not None and row["debt_to_equity"] < 1:
            s += 2

        if row["interest_coverage"] is not None and row["interest_coverage"] > 3:
            s += 2

        if row["cfo_quality_score"] is not None and row["cfo_quality_score"] > 1:
            s += 2

        score.append(s)

    df["composite_quality_score"] = score

    return df


if __name__ == "__main__":
    df = prepare_data()
    df = compute_basic_ratios(df)
    df = compute_cagr(df)
    df = compute_cashflow_kpis(df)
    df = compute_quality_score(df)
    print("\nAll KPI Calculations Completed\n")
    print(df.head())
