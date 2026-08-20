import sqlite3
from pathlib import Path

import pandas as pd

from src.etl.loader import load_excel


BASE_DIR = Path(__file__).resolve().parent.parent.parent

DB_PATH = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "data" / "output"


TABLES = [
    ("companies.xlsx", "companies"),
    ("profitandloss.xlsx", "profitandloss"),
    ("balancesheet.xlsx", "balancesheet"),
    ("cashflow.xlsx", "cashflow"),
    ("analysis.xlsx", "analysis"),
    ("documents.xlsx", "documents"),
    ("prosandcons.xlsx", "prosandcons"),
    ("sectors.xlsx", "sectors"),
    ("market_cap.xlsx", "market_cap"),
    ("peer_groups.xlsx", "peer_groups"),
    ("stock_prices.xlsx", "stock_prices"),
]


# Tables that contain company_id foreign key
CHILD_TABLES = {
    "profitandloss",
    "balancesheet",
    "cashflow",
    "analysis",
    "documents",
    "prosandcons",
}


def load_table(conn, excel_file, table_name, valid_company_ids=None):
    """Load one Excel file into SQLite."""

    df = load_excel(excel_file)

    cursor = conn.cursor()

    # Clear existing data
    cursor.execute(f"DELETE FROM {table_name}")

    loaded = 0
    rejected = 0

    columns = ",".join(df.columns)
    placeholders = ",".join(["?"] * len(df.columns))

    for _, row in df.iterrows():

        # --------------------------------------------------
        # Foreign-key validation
        # --------------------------------------------------

        if table_name in CHILD_TABLES:

            company_id = row.get("company_id")

            if company_id not in valid_company_ids:

                if rejected < 5:
                    print(
                        f"Rejected row in {table_name}: "
                        f"Invalid company_id={company_id}"
                    )

                rejected += 1
                continue

        # --------------------------------------------------
        # Insert
        # --------------------------------------------------

        try:

            cursor.execute(
                f"""
                INSERT INTO {table_name}
                ({columns})
                VALUES ({placeholders})
                """,
                tuple(row),
            )

            loaded += 1

        except (ValueError, TypeError, sqlite3.Error) as e:

            if rejected < 5:
                print(
                    f"Rejected row in {table_name}: {e}"
                )

            rejected += 1

    conn.commit()

    return loaded, rejected


def foreign_key_check(conn):
    """Check database foreign-key integrity."""

    cursor = conn.cursor()

    cursor.execute(
        "PRAGMA foreign_key_check;"
    )

    return cursor.fetchall()


def main():
    """Main ETL loading process."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    conn = sqlite3.connect(DB_PATH)

    # ------------------------------------------------------
    # Start with FK enforcement disabled while clearing
    # and reloading tables.
    # ------------------------------------------------------

    conn.execute(
        "PRAGMA foreign_keys = OFF;"
    )

    audit = []

    print("=" * 60)
    print("Loading Data into SQLite")
    print("=" * 60)

    # ------------------------------------------------------
    # Load companies FIRST
    # ------------------------------------------------------

    companies_file = "companies.xlsx"

    loaded, rejected = load_table(
        conn,
        companies_file,
        "companies",
        valid_company_ids=set(),
    )

    audit.append(
        {
            "table": "companies",
            "loaded_rows": loaded,
            "rejected_rows": rejected,
        }
    )

    print(
        f"{'companies':<20} "
        f"Loaded={loaded:<6} "
        f"Rejected={rejected}"
    )

    # ------------------------------------------------------
    # Build valid company ID set
    # ------------------------------------------------------

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM companies"
    )

    valid_company_ids = {
        row[0]
        for row in cursor.fetchall()
    }

    print(
        f"\nValid company IDs: "
        f"{len(valid_company_ids)}"
    )

    # ------------------------------------------------------
    # Load remaining tables
    # ------------------------------------------------------

    for excel_file, table in TABLES:

        if table == "companies":
            continue

        loaded, rejected = load_table(
            conn,
            excel_file,
            table,
            valid_company_ids,
        )

        audit.append(
            {
                "table": table,
                "loaded_rows": loaded,
                "rejected_rows": rejected,
            }
        )

        print(
            f"{table:<20} "
            f"Loaded={loaded:<6} "
            f"Rejected={rejected}"
        )

    # ------------------------------------------------------
    # Re-enable FK checks
    # ------------------------------------------------------

    conn.execute(
        "PRAGMA foreign_keys = ON;"
    )

    # ------------------------------------------------------
    # Foreign-key validation
    # ------------------------------------------------------

    fk_errors = foreign_key_check(conn)

    print("\nForeign Key Check")
    print("-" * 60)

    if len(fk_errors) == 0:

        print("PASSED")

    else:

        print(
            f"FAILED ({len(fk_errors)} errors)"
        )

    # ------------------------------------------------------
    # Save audit
    # ------------------------------------------------------

    audit_df = pd.DataFrame(audit)

    audit_path = (
        OUTPUT_DIR /
        "load_audit.csv"
    )

    audit_df.to_csv(
        audit_path,
        index=False,
    )

    print("\nLoad Audit Saved")
    print(audit_path)

    conn.close()


if __name__ == "__main__":
    main()