import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "reports" / "radar_charts"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


METRICS = [
    "ROE",
    "ROCE",
    "NPM",
    "D/E",
    "FCF Score",
    "PAT CAGR 5yr",
    "Revenue CAGR 5yr",
    "Composite Score",
]


PEER_METRICS = {
    "ROE": "ROE",
    "ROCE": "ROCE",
    "NPM": "Net Profit Margin",
    "D/E": "D/E",
    "FCF Score": "FCF",
    "PAT CAGR 5yr": "PAT CAGR 5yr",
    "Revenue CAGR 5yr": "Revenue CAGR 5yr",
}


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE)


def load_peer_percentiles():
    """Load peer percentiles."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT
            company_id,
            peer_group_name,
            metric,
            value,
            percentile_rank,
            year
        FROM peer_percentiles
        """,
        conn,
    )

    conn.close()

    return df


def load_financial_ratios():
    """Load financial ratios."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    return df


def year_sort_key(value):
    """Year sort key."""
    value = str(value).strip()

    if value.upper() == "TTM":
        return 999999

    digits = "".join(ch for ch in value if ch.isdigit())

    if len(digits) >= 4:
        try:
            return int(digits[-4:])
        except ValueError:
            pass

    return 0


def get_latest_data(df):
    """Get latest data."""
    df = df.copy()

    df["_year_sort"] = df["year"].apply(year_sort_key)

    df = df.sort_values(["company_id", "_year_sort"])

    latest = df.groupby("company_id", as_index=False).tail(1).copy()

    latest = latest.drop(columns=["_year_sort"], errors="ignore")

    return latest


def get_peer_groups():
    """Get peer groups."""
    peer_file = BASE_DIR / "data" / "raw" / "peer_groups.xlsx"

    alternatives = [
        BASE_DIR / "support dataset" / "peer_groups.xlsx",
        BASE_DIR / "data" / "peer_groups.xlsx",
        BASE_DIR / "peer_groups.xlsx",
    ]

    if not peer_file.exists():
        for path in alternatives:
            if path.exists():
                peer_file = path
                break

    if not peer_file.exists():
        raise FileNotFoundError("peer_groups.xlsx not found.")

    df = pd.read_excel(peer_file)

    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]

    company_col = None
    group_col = None

    for col in ["company_id", "company", "id", "ticker"]:
        if col in df.columns:
            company_col = col
            break

    for col in ["peer_group_name", "peer_group", "group_name", "peer_group_id"]:
        if col in df.columns:
            group_col = col
            break

    if company_col is None or group_col is None:
        raise ValueError(f"Invalid peer_groups.xlsx columns: {list(df.columns)}")

    df = df.rename(columns={company_col: "company_id", group_col: "peer_group_name"})

    df["company_id"] = df["company_id"].astype(str).str.strip()

    df["peer_group_name"] = df["peer_group_name"].astype(str).str.strip()

    return df[["company_id", "peer_group_name"]].drop_duplicates()


def get_composite_scores(latest_data):
    """Get composite scores."""
    required = ["company_id", "composite_quality_score"]

    for col in required:
        if col not in latest_data.columns:
            raise ValueError(f"Missing column: {col}")

    result = latest_data[["company_id", "composite_quality_score"]].copy()

    result["composite_score"] = (
        pd.to_numeric(result["composite_quality_score"], errors="coerce") / 100.0
    )

    return result[["company_id", "composite_score"]]


def get_company_radar_values(company_id, peer_group, percentile_data, composite_data):
    """Get company radar values."""
    company_data = percentile_data[percentile_data["company_id"] == company_id]

    values = {}

    for radar_metric, peer_metric in PEER_METRICS.items():

        row = company_data[company_data["metric"] == peer_metric]

        if row.empty:
            values[radar_metric] = np.nan
        else:
            values[radar_metric] = float(row.iloc[0]["percentile_rank"])

    composite_row = composite_data[composite_data["company_id"] == company_id]

    if composite_row.empty:
        values["Composite Score"] = np.nan
    else:
        values["Composite Score"] = float(composite_row.iloc[0]["composite_score"])

    return values


def get_peer_average(peer_group, percentile_data, composite_data):
    """Get peer average."""
    peer_data = percentile_data[percentile_data["peer_group_name"] == peer_group]

    averages = {}

    for radar_metric, peer_metric in PEER_METRICS.items():

        values = peer_data[peer_data["metric"] == peer_metric]["percentile_rank"]

        averages[radar_metric] = pd.to_numeric(values, errors="coerce").mean()

    peer_companies = peer_data["company_id"].unique()

    composite_values = composite_data[
        composite_data["company_id"].isin(peer_companies)
    ]["composite_score"]

    averages["Composite Score"] = pd.to_numeric(
        composite_values, errors="coerce"
    ).mean()

    return averages


def create_radar_chart(company_id, peer_group, company_values, peer_average):
    """Create radar chart."""
    labels = METRICS

    company_values_list = [company_values.get(metric, np.nan) for metric in labels]

    peer_values_list = [peer_average.get(metric, np.nan) for metric in labels]

    company_values_list = np.array(company_values_list, dtype=float)

    peer_values_list = np.array(peer_values_list, dtype=float)

    valid = ~np.isnan(company_values_list) & ~np.isnan(peer_values_list)

    if valid.sum() < 3:
        print(f"Skipping {company_id}: insufficient radar data")
        return

    labels = [label for label, keep in zip(labels, valid) if keep]

    company_values_list = company_values_list[valid]
    peer_values_list = peer_values_list[valid]

    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False)

    company_values_list = np.concatenate([company_values_list, company_values_list[:1]])

    peer_values_list = np.concatenate([peer_values_list, peer_values_list[:1]])

    angles = np.concatenate([angles, angles[:1]])

    _fig, ax = plt.subplots(figsize=(9, 9), subplot_kw={"polar": True})

    ax.plot(angles, company_values_list, linewidth=2.5, label=company_id)

    ax.fill(angles, company_values_list, alpha=0.25)

    ax.plot(
        angles,
        peer_values_list,
        linestyle="--",
        linewidth=2,
        label=f"{peer_group} Average",
    )

    ax.set_xticks(angles[:-1])

    ax.set_xticklabels(labels, fontsize=11)

    ax.set_ylim(0, 1)

    ax.set_yticks([0.25, 0.50, 0.75, 1.0])

    ax.set_yticklabels(["25", "50", "75", "100"], fontsize=9)

    ax.set_title(
        f"{company_id} — {peer_group}\nPeer Comparison",
        fontsize=15,
        fontweight="bold",
        pad=25,
    )

    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.10), fontsize=10)

    plt.tight_layout()

    output_file = OUTPUT_DIR / f"{company_id}_radar.png"

    plt.savefig(output_file, dpi=180, bbox_inches="tight")

    plt.close()

    print(f"Created: {output_file.name}")


def create_standalone_chart(company_id, company_score, nifty_average):
    """Create standalone chart."""
    if pd.isna(company_score):
        return

    labels = ["Composite Score"]

    company_value = float(company_score)

    reference_value = float(nifty_average)

    angles = np.array([0])

    company_values = np.array([company_value])

    np.array([reference_value])

    _fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"polar": True})

    ax.bar(angles, company_values, width=0.6, alpha=0.55, label=company_id)

    ax.plot(
        [0], [reference_value], marker="o", markersize=10, label="Nifty 100 Average"
    )

    ax.set_xticks(angles)

    ax.set_xticklabels(labels, fontsize=12)

    ax.set_ylim(0, 1)

    ax.set_yticks([0.25, 0.50, 0.75, 1.0])

    ax.set_yticklabels(["25", "50", "75", "100"], fontsize=9)

    ax.set_title(
        f"{company_id} — Standalone Radar", fontsize=15, fontweight="bold", pad=25
    )

    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.10), fontsize=10)

    plt.tight_layout()

    output_file = OUTPUT_DIR / f"{company_id}_radar.png"

    plt.savefig(output_file, dpi=180, bbox_inches="tight")

    plt.close()

    print(f"Created: {output_file.name}")


def main():
    """Main."""
    print("=" * 60)
    print("SPRINT 3 — DAY 19")
    print("RADAR CHART GENERATION")
    print("=" * 60)

    print(f"\nDatabase: {DATABASE}")

    print(f"Output: {OUTPUT_DIR}")

    percentile_data = load_peer_percentiles()

    financial_data = load_financial_ratios()

    latest_data = get_latest_data(financial_data)

    peer_groups = get_peer_groups()

    composite_data = get_composite_scores(latest_data)

    print(f"\nCompanies: " f"{latest_data['company_id'].nunique()}")

    print(f"Peer Groups: " f"{peer_groups['peer_group_name'].nunique()}")

    assigned_companies = set(peer_groups["company_id"])

    generated = 0

    print("\nGenerating Peer Radar Charts...")
    print("-" * 60)

    for peer_group, group in peer_groups.groupby("peer_group_name"):

        peer_average = get_peer_average(peer_group, percentile_data, composite_data)

        for company_id in group["company_id"]:

            company_values = get_company_radar_values(
                company_id, peer_group, percentile_data, composite_data
            )

            create_radar_chart(company_id, peer_group, company_values, peer_average)

            generated += 1

    print("\nGenerating Standalone Charts...")
    print("-" * 60)

    all_companies = set(latest_data["company_id"])

    unassigned = sorted(all_companies - assigned_companies)

    nifty_average = composite_data["composite_score"].mean()

    for company_id in unassigned:

        row = composite_data[composite_data["company_id"] == company_id]

        if row.empty:
            continue

        score = row.iloc[0]["composite_score"]

        create_standalone_chart(company_id, score, nifty_average)

        generated += 1

    print("\n" + "=" * 60)
    print("DAY 19 — RADAR CHARTS COMPLETED")
    print("=" * 60)

    print(f"\nPeer group companies : " f"{len(assigned_companies)}")

    print(f"Unassigned companies : " f"{len(unassigned)}")

    print(f"Charts generated     : " f"{generated}")

    print(f"\nSaved to:\n{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
