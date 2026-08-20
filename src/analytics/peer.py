import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE = BASE_DIR / "db" / "nifty100.db"

PEER_FILE = BASE_DIR / "data" / "raw" / "peer_groups.xlsx"

if not PEER_FILE.exists():
    alternatives = [
        BASE_DIR / "support dataset" / "peer_groups.xlsx",
        BASE_DIR / "data" / "peer_groups.xlsx",
        BASE_DIR / "peer_groups.xlsx",
    ]

    for path in alternatives:
        if path.exists():
            PEER_FILE = path
            break


METRICS = {
    "ROE": "return_on_equity_pct",
    "ROCE": "return_on_capital_employed_pct",
    "Net Profit Margin": "net_profit_margin_pct",
    "D/E": "debt_to_equity",
    "FCF": "free_cash_flow_cr",
    "PAT CAGR 5yr": "pat_cagr_5yr",
    "Revenue CAGR 5yr": "revenue_cagr_5yr",
    "EPS CAGR 5yr": "eps_cagr_5yr",
    "Interest Coverage": "interest_coverage",
    "Asset Turnover": "asset_turnover",
}


def load_peer_groups():
    """Load peer groups."""
    if not PEER_FILE.exists():
        raise FileNotFoundError(
            f"peer_groups.xlsx not found.\nExpected location:\n{PEER_FILE}"
        )

    df = pd.read_excel(PEER_FILE)

    df.columns = [str(col).strip().lower().replace(" ", "_") for col in df.columns]

    company_col = None
    group_col = None

    for col in ["company_id", "company", "id", "ticker"]:
        if col in df.columns:
            company_col = col
            break

    for col in [
        "peer_group_name",
        "peer_group",
        "group_name",
        "peer_group_id",
    ]:
        if col in df.columns:
            group_col = col
            break

    if company_col is None:
        raise ValueError(
            f"Could not find company ID column in peer_groups.xlsx.\n"
            f"Available columns: {list(df.columns)}"
        )

    if group_col is None:
        raise ValueError(
            f"Could not find peer group column in peer_groups.xlsx.\n"
            f"Available columns: {list(df.columns)}"
        )

    df = df.rename(
        columns={
            company_col: "company_id",
            group_col: "peer_group_name",
        }
    )

    df["company_id"] = df["company_id"].astype(str).str.strip()
    df["peer_group_name"] = df["peer_group_name"].astype(str).str.strip()

    df = df[
        (df["company_id"] != "")
        & (df["peer_group_name"] != "")
        & (df["peer_group_name"].str.lower() != "nan")
    ]

    df = df.drop_duplicates(subset=["company_id", "peer_group_name"])

    return df


def load_financial_ratios():
    """Load financial ratios."""
    conn = sqlite3.connect(DATABASE)

    df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)

    conn.close()

    required_columns = [
        "company_id",
        "year",
        *METRICS.values(),
    ]

    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(f"Missing columns in financial_ratios: {missing}")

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


def get_latest_financial_data(df):
    """Get latest financial data."""
    df = df.copy()

    df["_year_sort"] = df["year"].apply(year_sort_key)

    df = df.sort_values(["company_id", "_year_sort"])

    latest = df.groupby("company_id", as_index=False).tail(1).copy()

    latest = latest.drop(columns=["_year_sort"], errors="ignore")

    return latest


def calculate_percentile(series):
    """Calculate percentile."""
    valid = series.dropna()

    if len(valid) <= 1:
        return pd.Series(1.0, index=series.index, dtype=float)

    ranks = valid.rank(method="min", ascending=True)

    percentile = (ranks - 1) / (len(valid) - 1)

    result = pd.Series(pd.NA, index=series.index, dtype="Float64")

    result.loc[valid.index] = percentile

    return result


def build_peer_percentiles(peer_groups, financial_data):
    """Build peer percentiles."""
    merged = peer_groups.merge(financial_data, on="company_id", how="left")

    check_data = financial_data.copy()
    check_data["_year_sort"] = check_data["year"].apply(year_sort_key)

    (
        check_data.sort_values(["company_id", "_year_sort"])
        .groupby("company_id", as_index=False)
        .tail(1)
    )

    missing_companies = merged[merged["year"].isna()]["company_id"].unique()

    if len(missing_companies) > 0:
        print(f"\nFinancial data not found for " f"{len(missing_companies)} companies.")

    records = []

    for peer_group_name, group in peer_groups.groupby("peer_group_name"):

        group_companies = group["company_id"].tolist()

        group_data = financial_data[
            financial_data["company_id"].isin(group_companies)
        ].copy()

        group_data["_year_sort"] = group_data["year"].apply(year_sort_key)

        for metric_name, column_name in METRICS.items():

            metric_rows = []

            for company_id in group_companies:

                company_data = group_data[group_data["company_id"] == company_id].copy()

                company_data[column_name] = pd.to_numeric(
                    company_data[column_name], errors="coerce"
                )

                company_data = company_data[company_data[column_name].notna()]

                if company_data.empty:
                    continue

                company_data = company_data.sort_values("_year_sort")

                latest = company_data.iloc[-1]

                metric_rows.append(
                    {
                        "company_id": company_id,
                        "value": float(latest[column_name]),
                        "year": latest["year"],
                    }
                )

            if not metric_rows:
                continue

            metric_df = pd.DataFrame(metric_rows)

            percentile = calculate_percentile(metric_df["value"])

            if metric_name == "D/E":
                percentile = percentile.apply(
                    lambda x: 1.0 - x if pd.notna(x) else pd.NA
                )

            metric_df["percentile_rank"] = percentile

            for _, row in metric_df.iterrows():

                records.append(
                    {
                        "company_id": row["company_id"],
                        "peer_group_name": peer_group_name,
                        "metric": metric_name,
                        "value": row["value"],
                        "percentile_rank": round(float(row["percentile_rank"]), 4),
                        "year": row["year"],
                    }
                )

    return pd.DataFrame(records)


def create_table(conn):
    """Create table."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS peer_percentiles (
            company_id TEXT NOT NULL,
            peer_group_name TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL,
            percentile_rank REAL,
            year TEXT
        )
        """)

    conn.commit()


def save_peer_percentiles(df):
    """Save peer percentiles."""
    conn = sqlite3.connect(DATABASE)

    create_table(conn)

    conn.execute("DELETE FROM peer_percentiles")

    if not df.empty:
        df.to_sql("peer_percentiles", conn, if_exists="append", index=False)

    conn.commit()
    conn.close()


def check_unassigned_companies(peer_groups, financial_data):
    """Check unassigned companies."""
    all_companies = set(financial_data["company_id"].astype(str).str.strip())

    assigned_companies = set(peer_groups["company_id"].astype(str).str.strip())

    unassigned = sorted(all_companies - assigned_companies)

    print("\nPeer Group Assignment Check")
    print("-" * 50)

    if not unassigned:
        print("All companies have a peer group assigned.")
        return

    print(f"No peer group assigned for " f"{len(unassigned)} companies.")

    for company in unassigned:
        print(f"{company}: No peer group assigned")


def main():
    """Main."""
    print("=" * 60)
    print("SPRINT 3 — DAY 18")
    print("PEER PERCENTILE RANKINGS")
    print("=" * 60)

    print("\nDatabase:")
    print(DATABASE)

    print("\nPeer Groups File:")
    print(PEER_FILE)

    peer_groups = load_peer_groups()

    print("\nPeer Group Data")
    print("-" * 50)
    print(f"Rows              : {len(peer_groups)}")
    print(f"Companies         : " f"{peer_groups['company_id'].nunique()}")
    print(f"Peer Groups       : " f"{peer_groups['peer_group_name'].nunique()}")

    print("\nPeer Groups:")
    for group in sorted(peer_groups["peer_group_name"].unique()):
        count = peer_groups[peer_groups["peer_group_name"] == group][
            "company_id"
        ].nunique()

        print(f"{group:<30} : {count} companies")

    financial_ratios = load_financial_ratios()

    print("\nFinancial Ratios")
    print("-" * 50)
    print(f"Historical Rows    : " f"{len(financial_ratios)}")

    latest_data = get_latest_financial_data(financial_ratios)

    print(f"Latest Companies   : " f"{latest_data['company_id'].nunique()}")

    check_unassigned_companies(peer_groups, latest_data)

    print("\nCalculating Percentile Rankings...")

    result = build_peer_percentiles(peer_groups, financial_ratios)

    if result.empty:
        print("\nNo percentile data generated.")
        return

    save_peer_percentiles(result)

    print("\n" + "=" * 60)
    print("PEER PERCENTILE CALCULATION COMPLETED")
    print("=" * 60)

    print(f"\nRows inserted : {len(result)}")

    print(f"Companies     : " f"{result['company_id'].nunique()}")

    print(f"Peer Groups   : " f"{result['peer_group_name'].nunique()}")

    print(f"Metrics       : " f"{result['metric'].nunique()}")

    print("\nMetric Counts")
    print("-" * 50)

    print(result.groupby("metric").size().to_string())

    print("\nSample Results")
    print("-" * 50)

    print(
        result[
            [
                "company_id",
                "peer_group_name",
                "metric",
                "value",
                "percentile_rank",
                "year",
            ]
        ]
        .head(20)
        .to_string(index=False)
    )

    print("\nDatabase table:")
    print("peer_percentiles")

    print("\nDone.")


if __name__ == "__main__":
    main()
