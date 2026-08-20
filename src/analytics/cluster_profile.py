import os
import sqlite3

import pandas as pd

DB_PATH = "db/nifty100.db"
CLUSTER_PATH = "output/cluster_labels.csv"
OUTPUT_PATH = "output/cluster_profile.csv"

FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "fcf_cagr_5yr",
    "operating_profit_margin_pct",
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
            debt_to_equity,
            revenue_cagr_5yr,
            free_cash_flow_cr,
            operating_profit_margin_pct
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    clusters = pd.read_csv(CLUSTER_PATH)

    return ratios, clusters


def calculate_fcf_cagr(ratios):
    """Calculate fcf cagr."""
    results = []

    ratios = ratios.copy()

    ratios["year_num"] = pd.to_numeric(
        ratios["year"].astype(str).str.extract(r"(\d{4})")[0],
        errors="coerce",
    )

    for company_id, group in ratios.groupby("company_id"):
        group = group.sort_values("year_num")

        valid = group[
            group["free_cash_flow_cr"].notna()
            & (group["free_cash_flow_cr"] > 0)
            & group["year_num"].notna()
        ]

        cagr = None

        if len(valid) >= 2:
            latest = valid.iloc[-1]

            target_year = latest["year_num"] - 5

            previous_candidates = valid[valid["year_num"] <= target_year]

            if not previous_candidates.empty:
                previous = previous_candidates.iloc[-1]

                start = previous["free_cash_flow_cr"]

                end = latest["free_cash_flow_cr"]

                years = latest["year_num"] - previous["year_num"]

                if start > 0 and end > 0 and years > 0:
                    cagr = ((end / start) ** (1 / years) - 1) * 100

        results.append(
            {
                "company_id": company_id,
                "fcf_cagr_5yr": cagr,
            }
        )

    return pd.DataFrame(results)


def prepare_latest_data(
    ratios,
    clusters,
):
    """Prepare latest data."""
    ratios = ratios.copy()

    ratios["year_num"] = pd.to_numeric(
        ratios["year"].astype(str).str.extract(r"(\d{4})")[0],
        errors="coerce",
    )

    fcf_cagr = calculate_fcf_cagr(ratios)

    latest = (
        ratios.sort_values(
            [
                "company_id",
                "year_num",
            ]
        )
        .groupby(
            "company_id",
            as_index=False,
        )
        .tail(1)
        .copy()
    )

    latest = latest.merge(
        fcf_cagr,
        on="company_id",
        how="left",
    )

    latest = latest.merge(
        clusters[
            [
                "company_id",
                "cluster_id",
                "cluster_name",
            ]
        ],
        on="company_id",
        how="inner",
    )

    return latest


def create_profile(df):
    """Create profile."""
    rows = []

    for cluster_id, group in df.groupby("cluster_id"):
        cluster_name = group["cluster_name"].iloc[0]

        for feature in FEATURES:
            rows.append(
                {
                    "cluster_id": cluster_id,
                    "cluster_name": cluster_name,
                    "metric": feature,
                    "mean": group[feature].mean(),
                    "median": group[feature].median(),
                    "company_count": len(group),
                }
            )

    return pd.DataFrame(rows)


def main():
    """Main."""
    print("Loading cluster profiling data...")

    ratios, clusters = load_data()

    print(
        "Financial ratio records:",
        len(ratios),
    )

    print(
        "Cluster records:",
        len(clusters),
    )

    if clusters["company_id"].nunique() != 92:
        raise ValueError("Cluster file does not contain all 92 companies.")

    latest = prepare_latest_data(
        ratios,
        clusters,
    )

    print(
        "Latest company records:",
        latest["company_id"].nunique(),
    )

    for feature in FEATURES:
        latest[feature] = pd.to_numeric(
            latest[feature],
            errors="coerce",
        )

        latest[feature] = latest[feature].fillna(latest[feature].median())

    profile = create_profile(latest)

    os.makedirs(
        "output",
        exist_ok=True,
    )

    profile["mean"] = profile["mean"].round(2)

    profile["median"] = profile["median"].round(2)

    profile.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    print()
    print("Cluster distribution:")

    print(
        clusters[
            [
                "cluster_id",
                "cluster_name",
            ]
        ]
        .drop_duplicates()
        .merge(
            clusters.groupby("cluster_id").size().rename("company_count"),
            on="cluster_id",
        )
        .sort_values("cluster_id")
        .to_string(index=False)
    )

    print()
    print("Cluster profile:")

    print(profile.to_string(index=False))

    print()
    print(
        "Created:",
        OUTPUT_PATH,
    )


if __name__ == "__main__":
    main()
