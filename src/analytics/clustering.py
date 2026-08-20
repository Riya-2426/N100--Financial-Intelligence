import os
import sqlite3
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

DB_PATH = "db/nifty100.db"
OUTPUT_PATH = "output/cluster_labels.csv"
ELBOW_PATH = "reports/elbow_plot.png"

FEATURES = [
    "return_on_equity_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "fcf_cagr_5yr",
    "operating_profit_margin_pct",
]


def get_connection():
    """Get connection."""
    return sqlite3.connect(DB_PATH)


def load_data():
    """Load data."""
    conn = get_connection()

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

    ratios["year_text"] = ratios["year"].astype(str)

    ratios["year_num"] = pd.to_numeric(
        ratios["year_text"].str.extract(r"(\d{4})")[0],
        errors="coerce",
    )

    ratios["year_sort"] = pd.to_datetime(
        ratios["year_text"],
        errors="coerce",
    )

    return ratios, sectors


def calculate_fcf_cagr(ratios):
    """Calculate fcf cagr."""
    results = []

    for company_id, group in ratios.groupby("company_id"):
        group = group.copy()

        group = group.sort_values(["year_num", "year_sort"])

        valid = group[
            group["free_cash_flow_cr"].notna()
            & (group["free_cash_flow_cr"] > 0)
            & group["year_num"].notna()
        ]

        cagr = np.nan

        if len(valid) >= 2:
            latest = valid.iloc[-1]

            target_year = latest["year_num"] - 5

            previous_candidates = valid[valid["year_num"] <= target_year]

            if not previous_candidates.empty:
                previous = previous_candidates.iloc[-1]

                start_value = float(previous["free_cash_flow_cr"])

                end_value = float(latest["free_cash_flow_cr"])

                years = latest["year_num"] - previous["year_num"]

                if start_value > 0 and end_value > 0 and years > 0:
                    cagr = ((end_value / start_value) ** (1 / years) - 1) * 100

        results.append(
            {
                "company_id": company_id,
                "fcf_cagr_5yr": cagr,
            }
        )

    return pd.DataFrame(results)


def prepare_latest_data(ratios, sectors):
    """Prepare latest data."""
    ratios = ratios.copy()

    fcf_cagr = calculate_fcf_cagr(ratios)

    latest = (
        ratios.sort_values(
            [
                "company_id",
                "year_num",
                "year_sort",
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

    sector_data = sectors[
        [
            "company_id",
            "broad_sector",
        ]
    ].drop_duplicates("company_id")

    latest = latest.merge(
        sector_data,
        on="company_id",
        how="left",
    )

    return latest


def sector_median_imputation(df):
    """Sector median imputation."""
    df = df.copy()

    for feature in FEATURES:
        df[feature] = pd.to_numeric(
            df[feature],
            errors="coerce",
        )

        sector_median = df.groupby("broad_sector")[feature].transform("median")

        df[feature] = df[feature].fillna(sector_median)

        df[feature] = df[feature].fillna(df[feature].median())

        df[feature] = df[feature].fillna(0)

    return df


def create_elbow_plot(X_scaled):
    """Create elbow plot."""
    inertias = []
    k_values = list(range(2, 11))

    for k in k_values:
        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=20,
        )

        model.fit(X_scaled)

        inertias.append(model.inertia_)

    os.makedirs(
        "reports",
        exist_ok=True,
    )

    plt.figure(figsize=(9, 6))

    plt.plot(
        k_values,
        inertias,
        marker="o",
        linewidth=2,
    )

    plt.axvline(
        5,
        linestyle="--",
        linewidth=1.5,
    )

    plt.xlabel("Number of Clusters (k)")

    plt.ylabel("Inertia")

    plt.title("KMeans Elbow Plot")

    plt.xticks(k_values)

    plt.grid(alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        ELBOW_PATH,
        dpi=180,
        bbox_inches="tight",
    )

    plt.close()


def create_cluster_names(model):
    """Create cluster names."""
    centers = pd.DataFrame(
        model.cluster_centers_,
        columns=FEATURES,
    )

    quality_score = (
        centers["return_on_equity_pct"]
        + centers["revenue_cagr_5yr"]
        + centers["fcf_cagr_5yr"]
        + centers["operating_profit_margin_pct"]
        - centers["debt_to_equity"]
    )

    growth_score = centers["revenue_cagr_5yr"] + centers["fcf_cagr_5yr"]

    leverage_score = centers["debt_to_equity"]

    profitability_score = (
        centers["return_on_equity_pct"] + centers["operating_profit_margin_pct"]
    )

    names = {}

    high_quality = quality_score.idxmax()

    names[high_quality] = "High-Quality Compounders"

    remaining = [i for i in centers.index if i not in names]

    distressed = (
        leverage_score.loc[remaining]
        - profitability_score.loc[remaining]
        - growth_score.loc[remaining]
    ).idxmax()

    names[distressed] = "Distressed or Turnaround"

    remaining = [i for i in centers.index if i not in names]

    growth = growth_score.loc[remaining].idxmax()

    names[growth] = "Emerging Growth"

    remaining = [i for i in centers.index if i not in names]

    defensive_score = profitability_score.loc[remaining] - leverage_score.loc[remaining]

    defensive = defensive_score.idxmax()

    names[defensive] = "Defensive Quality"

    remaining = [i for i in centers.index if i not in names]

    for cluster_id in remaining:
        names[cluster_id] = "Value Cyclicals"

    return names


def run_clustering(df):
    """Run clustering."""
    X = df[FEATURES].copy()

    scaler = StandardScaler()

    X_scaled = scaler.fit_transform(X)

    create_elbow_plot(X_scaled)

    model = KMeans(
        n_clusters=5,
        random_state=42,
        n_init=20,
    )

    labels = model.fit_predict(X_scaled)

    distances = np.linalg.norm(
        X_scaled - model.cluster_centers_[labels],
        axis=1,
    )

    df = df.copy()

    df["cluster_id"] = labels

    df["distance_from_centroid"] = distances

    cluster_names = create_cluster_names(model)

    df["cluster_name"] = df["cluster_id"].map(cluster_names)

    return df


def save_output(df):
    """Save output."""
    os.makedirs(
        "output",
        exist_ok=True,
    )

    output = df[
        [
            "company_id",
            "cluster_id",
            "cluster_name",
            "distance_from_centroid",
        ]
    ].copy()

    output["distance_from_centroid"] = output["distance_from_centroid"].round(6)

    output = output.sort_values(
        [
            "cluster_id",
            "company_id",
        ]
    )

    output.to_csv(
        OUTPUT_PATH,
        index=False,
    )

    return output


def main():
    """Main."""
    print("Loading clustering data...")

    ratios, sectors = load_data()

    print(
        "Financial ratio records loaded:",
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

    latest = sector_median_imputation(latest)

    missing = latest[FEATURES].isna().sum()

    if missing.sum() > 0:
        print("Remaining missing values:")
        print(missing[missing > 0])
    else:
        print("Feature missing-value check: PASS")

    if latest["company_id"].nunique() != 92:
        print("WARNING: Expected 92 companies.")

    result = run_clustering(latest)

    output = save_output(result)

    print()
    print("Clustering completed.")

    print(
        "Companies clustered:",
        output["company_id"].nunique(),
    )

    print()
    print("Cluster distribution:")

    print(output["cluster_name"].value_counts())

    print()
    print("Cluster mapping:")

    mapping = (
        output[
            [
                "cluster_id",
                "cluster_name",
            ]
        ]
        .drop_duplicates()
        .sort_values("cluster_id")
    )

    print(mapping.to_string(index=False))

    print()
    print(
        "Created:",
        OUTPUT_PATH,
    )

    print(
        "Created:",
        ELBOW_PATH,
    )


if __name__ == "__main__":
    main()
