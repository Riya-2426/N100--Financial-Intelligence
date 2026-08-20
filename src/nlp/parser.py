import re
import sqlite3
from pathlib import Path

import pandas as pd

DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")

PARSED_FILE = OUTPUT_DIR / "analysis_parsed.csv"
FAILURES_FILE = OUTPUT_DIR / "parse_failures.csv"


FIELDS = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe",
]


PATTERN = re.compile(r"(\d+)\s*Years?:?\s*([\d.]+)%")


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE_PATH)


def load_analysis():
    """Load analysis."""
    conn = get_connection()

    query = """
        SELECT
            company_id,
            compounded_sales_growth,
            compounded_profit_growth,
            stock_price_cagr,
            roe
        FROM analysis
    """

    df = pd.read_sql_query(query, conn)

    conn.close()

    return df


def parse_value(text):
    """Parse value."""
    if pd.isna(text):

        return None

    text = str(text).strip()

    match = PATTERN.search(text)

    if not match:

        return None

    period_years = int(match.group(1))

    value_pct = float(match.group(2))

    return period_years, value_pct


def parse_analysis(df):
    """Parse analysis."""
    parsed_rows = []
    failure_rows = []

    for _, row in df.iterrows():

        company_id = row["company_id"]

        for field in FIELDS:

            text = row[field]

            result = parse_value(text)

            if result is None:

                if pd.notna(text) and str(text).strip():

                    failure_rows.append(
                        {
                            "company_id": company_id,
                            "metric_type": field,
                            "raw_text": str(text),
                        }
                    )

                continue

            period_years, value_pct = result

            parsed_rows.append(
                {
                    "company_id": company_id,
                    "metric_type": field,
                    "period_years": period_years,
                    "value_pct": value_pct,
                }
            )

    parsed_df = pd.DataFrame(
        parsed_rows, columns=["company_id", "metric_type", "period_years", "value_pct"]
    )

    failures_df = pd.DataFrame(
        failure_rows, columns=["company_id", "metric_type", "raw_text"]
    )

    return parsed_df, failures_df


def main():
    """Main."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading analysis data...")

    df = load_analysis()

    print(f"Analysis rows loaded: {len(df)}")

    parsed_df, failures_df = parse_analysis(df)

    parsed_df.to_csv(PARSED_FILE, index=False)

    failures_df.to_csv(FAILURES_FILE, index=False)

    print(f"Parsed records: {len(parsed_df)}")

    print(f"Parse failures: {len(failures_df)}")

    print(f"\nCreated: {PARSED_FILE}")

    print(f"Created: {FAILURES_FILE}")


if __name__ == "__main__":
    main()
