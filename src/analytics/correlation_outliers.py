import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DB_PATH = "db/nifty100.db"
HEATMAP_PATH = "reports/correlation_heatmap.png"
OUTLIER_PATH = "output/outlier_report.csv"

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

    ratios = pd.read_sql_query(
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

    sectors = pd.read_sql_query(
        """
        SELECT
            company_id,
            broad_sector
        FROM sectors
        """,
        conn,
    )

    conn.close()

    return ratios, sectors


def prepare_latest_data(ratios, sectors):
    """Prepare latest data."""
    ratios = ratios.copy()

    ratios["year_num"] = pd.to_numeric(
        ratios["year"].astype(str).str.extract(r"(\d{4})")[0],
        errors="coerce",
    )

    ratios = ratios.sort_values(
        [
            "company_id",
            "year_num",
        ]
    )

    latest = (
        ratios.groupby(
            "company_id",
            as_index=False,
        )
        .tail(1)
        .copy()
    )

    latest = latest.merge(
        sectors[
            [
                "company_id",
                "broad_sector",
            ]
        ].drop_duplicates("company_id"),
        on="company_id",
        how="left",
    )

    return latest


def create_heatmap(df):
    """Create heatmap."""
    correlation = df[KPI_COLUMNS].corr(method="pearson")

    os.makedirs(
        "reports",
        exist_ok=True,
    )

    plt.figure(figsize=(14, 11))

    sns.heatmap(
        correlation,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        center=0,
        linewidths=0.5,
        square=True,
    )

    plt.title(
        "Pearson Correlation Matrix — Nifty 100 KPIs",
        fontsize=16,
        fontweight="bold",
        pad=15,
    )

    plt.xticks(
        rotation=45,
        ha="right",
    )

    plt.yticks(
        rotation=0,
    )

    plt.tight_layout()

    plt.savefig(
        HEATMAP_PATH,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close()

    return correlation


def detect_outliers(df):
    """Detect outliers."""
    records = []

    for sector, sector_df in df.groupby(
        "broad_sector",
        dropna=False,
    ):
        sector_df = sector_df.copy()

        for metric in KPI_COLUMNS:
            values = pd.to_numeric(
                sector_df[metric],
                errors="coerce",
            )

            valid = values.notna()

            if valid.sum() < 3:
                continue

            mean = values[valid].mean()
            std = values[valid].std()

            if std == 0 or pd.isna(std):
                continue

            z_scores = (values - mean) / std

            for idx in sector_df.index[valid & (z_scores.abs() > 3)]:
                records.append(
                    {
                        "company_id": sector_df.loc[
                            idx,
                            "company_id",
                        ],
                        "broad_sector": sector,
                        "metric": metric,
                        "value": sector_df.loc[
                            idx,
                            metric,
                        ],
                        "sector_mean": mean,
                        "sector_std": std,
                        "z_score": z_scores.loc[idx],
                        "issue": "Z-score > 3",
                    }
                )

    result = pd.DataFrame(
        records,
        columns=[
            "company_id",
            "broad_sector",
            "metric",
            "value",
            "sector_mean",
            "sector_std",
            "z_score",
            "issue",
        ],
    )

    if not result.empty:
        result["value"] = result["value"].round(4)

        result["sector_mean"] = result["sector_mean"].round(4)

        result["sector_std"] = result["sector_std"].round(4)

        result["z_score"] = result["z_score"].round(4)

        result = result.sort_values(
            [
                "broad_sector",
                "company_id",
                "metric",
            ]
        )

    os.makedirs(
        "output",
        exist_ok=True,
    )

    result.to_csv(
        OUTLIER_PATH,
        index=False,
    )

    return result


def main():
    """Main."""
    print("Loading correlation and outlier data...")

    ratios, sectors = load_data()

    print(
        "Financial ratio records:",
        len(ratios),
    )

    latest = prepare_latest_data(
        ratios,
        sectors,
    )

    print(
        "Latest company records:",
        latest["company_id"].nunique(),
    )

    if latest["company_id"].nunique() != 92:
        raise ValueError("Expected 92 companies.")

    for metric in KPI_COLUMNS:
        latest[metric] = pd.to_numeric(
            latest[metric],
            errors="coerce",
        )

    print("Creating correlation heatmap...")

    correlation = create_heatmap(latest)

    print("Creating sector-wise outlier report...")

    outliers = detect_outliers(latest)

    print()
    print("Correlation matrix created.")

    print(correlation.round(2).to_string())

    print()

    print(
        "Outliers detected:",
        len(outliers),
    )

    if not outliers.empty:
        print(outliers.to_string(index=False))
    else:
        print("No Z-score > 3 outliers detected.")

    print()
    print(
        "Created:",
        HEATMAP_PATH,
    )

    print(
        "Created:",
        OUTLIER_PATH,
    )


if __name__ == "__main__":
    main()
