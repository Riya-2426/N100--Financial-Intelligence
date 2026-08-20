import sqlite3
from pathlib import Path
import pandas as pd
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tearsheet import build_pdf


DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("reports/tearsheets")
SKIPPED_FILE = Path("output/skipped_tearsheets.csv")


def get_companies():
    conn = sqlite3.connect(DATABASE_PATH)

    companies = pd.read_sql_query(
        """
        SELECT id, company_name
        FROM companies
        ORDER BY id
        """,
        conn
    )

    conn.close()

    return companies


def get_year_count(company_id):
    conn = sqlite3.connect(DATABASE_PATH)

    result = pd.read_sql_query(
        """
        SELECT COUNT(DISTINCT year) AS year_count
        FROM profitandloss
        WHERE company_id = ?
        """,
        conn,
        params=[company_id]
    )

    conn.close()

    return int(result.iloc[0]["year_count"])


def main():
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    SKIPPED_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    companies = get_companies()

    skipped = []
    generated = []

    print("=" * 60)
    print("N100 FINANCIAL INTELLIGENCE")
    print("DAY 34 — BATCH TEARSHEET GENERATION")
    print("=" * 60)

    print(f"\nTotal companies: {len(companies)}")

    for _, row in companies.iterrows():

        company_id = str(row["id"])
        company_name = str(row["company_name"])

        print(
            f"\nProcessing {company_id} - {company_name}"
        )

        try:
            year_count = get_year_count(
                company_id
            )

            print(
                f"Financial years available: {year_count}"
            )

            if year_count < 3:
                print(
                    "SKIPPED — fewer than 3 years of data"
                )

                skipped.append({
                    "company_id": company_id,
                    "company_name": company_name,
                    "year_count": year_count
                })

                continue

            path = build_pdf(
                company_id
            )

            generated.append({
                "company_id": company_id,
                "company_name": company_name,
                "year_count": year_count,
                "file": str(path)
            })

            print(
                f"CREATED — {path}"
            )

        except Exception as e:

            print(
                f"FAILED — {company_id}: {e}"
            )

            skipped.append({
                "company_id": company_id,
                "company_name": company_name,
                "year_count": year_count if "year_count" in locals() else 0
            })

    skipped_df = pd.DataFrame(
        skipped
    )

    skipped_df.to_csv(
        SKIPPED_FILE,
        index=False
    )

    print("\n" + "=" * 60)
    print("BATCH GENERATION SUMMARY")
    print("=" * 60)

    print(
        f"Companies processed: {len(companies)}"
    )

    print(
        f"Tearsheets generated: {len(generated)}"
    )

    print(
        f"Companies skipped/failed: {len(skipped)}"
    )

    print(
        f"Skipped file: {SKIPPED_FILE}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()