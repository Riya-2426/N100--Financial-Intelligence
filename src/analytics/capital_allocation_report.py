from pathlib import Path

import pandas as pd

INPUT_FILE = Path("output/capital_allocation.csv")
OUTPUT_DIR = Path("output")

PATTERN_CHANGES_FILE = OUTPUT_DIR / "pattern_changes.csv"
DISTRIBUTION_FILE = OUTPUT_DIR / "capital_allocation_distribution.csv"


def clean_year(df):
    """Clean year."""
    df = df.copy()

    df["year_num"] = pd.to_numeric(
        df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )

    return df


def main():
    """Main."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading capital allocation data...")

    df = pd.read_csv(INPUT_FILE)

    print(f"Total rows: {len(df)}")
    print(f"Companies: {df['company_id'].nunique()}")

    df = clean_year(df)

    historical = df[df["year_num"].notna()].copy()

    print(f"Historical rows used: " f"{len(historical)}")

    print(f"Historical companies: " f"{historical['company_id'].nunique()}")

    # --------------------------------------------------
    # 1. Latest historical year distribution
    # --------------------------------------------------

    latest = (
        historical.sort_values(["company_id", "year_num"])
        .groupby("company_id")
        .tail(1)
        .copy()
    )

    distribution = latest["pattern_label"].value_counts().reset_index()

    distribution.columns = ["pattern_label", "company_count"]

    distribution.to_csv(DISTRIBUTION_FILE, index=False)

    print("\nLatest historical-year distribution:")
    print(distribution.to_string(index=False))

    # --------------------------------------------------
    # 2. Check companies with no historical year
    # --------------------------------------------------

    all_companies = set(df["company_id"].dropna().unique())

    historical_companies = set(historical["company_id"].dropna().unique())

    missing_companies = all_companies - historical_companies

    if missing_companies:

        print("\nCompanies without historical " "year records:")

        print(sorted(missing_companies))

    else:

        print("\nAll companies have " "historical-year records.")

    # --------------------------------------------------
    # 3. Year-over-year pattern changes
    # --------------------------------------------------

    changes_df = historical.sort_values(["company_id", "year_num"]).copy()

    changes_df["previous_pattern"] = changes_df.groupby("company_id")[
        "pattern_label"
    ].shift(1)

    changes_df["previous_year"] = changes_df.groupby("company_id")["year"].shift(1)

    changes = changes_df[
        changes_df["previous_pattern"].notna()
        & (changes_df["pattern_label"] != changes_df["previous_pattern"])
    ].copy()

    changes = changes[
        ["company_id", "previous_year", "year", "previous_pattern", "pattern_label"]
    ]

    changes.columns = [
        "company_id",
        "from_year",
        "to_year",
        "from_pattern",
        "to_pattern",
    ]

    changes.to_csv(PATTERN_CHANGES_FILE, index=False)

    print(f"\nPattern changes detected: " f"{len(changes)}")

    # --------------------------------------------------
    # 4. Validation
    # --------------------------------------------------

    print("\nValidation:")

    print(f"Companies in source: " f"{len(all_companies)}")

    print(f"Companies with historical data: " f"{len(historical_companies)}")

    print(f"Latest-year records: " f"{len(latest)}")

    print(f"Pattern-change records: " f"{len(changes)}")

    if len(latest) == len(historical_companies):

        print("Latest-year distribution: PASS")

    else:

        print("Latest-year distribution: CHECK")

    print(f"\nCreated: " f"{PATTERN_CHANGES_FILE}")

    print(f"Created: " f"{DISTRIBUTION_FILE}")


if __name__ == "__main__":
    main()
