import sqlite3

DATABASE = "db/nifty100.db"

conn = sqlite3.connect(DATABASE)
cursor = conn.cursor()

print("=" * 60)
print("DATABASE ACCEPTANCE CHECK")
print("=" * 60)

# ------------------------------------------------------------
# AC-01
# ------------------------------------------------------------

cursor.execute("""
    SELECT COUNT(*)
    FROM companies
""")

company_count = cursor.fetchone()[0]

print("\nAC-01 - Companies")
print("-" * 60)
print("Companies:", company_count)

if company_count == 92:
    print("PASS")
else:
    print("FAIL")


# ------------------------------------------------------------
# AC-04
# ------------------------------------------------------------

cursor.execute("""
    SELECT COUNT(*)
    FROM financial_ratios
""")

ratio_count = cursor.fetchone()[0]

print("\nAC-04 - Financial Ratios")
print("-" * 60)
print("Financial ratio rows:", ratio_count)

if ratio_count >= 1100:
    print("PASS")
else:
    print("FAIL")


# ------------------------------------------------------------
# AC-03
# ------------------------------------------------------------

print("\nAC-03 - Foreign Key Check")
print("-" * 60)

cursor.execute("""
    PRAGMA foreign_key_check
""")

fk_errors = cursor.fetchall()

print("Foreign key errors:", len(fk_errors))

if len(fk_errors) == 0:
    print("PASS")
else:
    print("FAIL")

    # --------------------------------------------------------
    # Find invalid company IDs
    # --------------------------------------------------------

    print("\nInvalid company IDs")
    print("-" * 60)

    tables = [
        "profitandloss",
        "balancesheet",
        "cashflow",
        "analysis",
        "documents",
        "prosandcons",
    ]

    for table in tables:

        query = f"""
            SELECT
                company_id,
                COUNT(*) AS rows
            FROM {table}
            WHERE company_id NOT IN (
                SELECT id
                FROM companies
            )
            GROUP BY company_id
            ORDER BY rows DESC
        """

        try:
            cursor.execute(query)
            invalid = cursor.fetchall()

            if invalid:

                print(f"\n{table}")
                print("-" * 40)

                for company_id, rows in invalid:
                    print(
                        f"{company_id!r:<20} "
                        f"rows={rows}"
                    )

        except sqlite3.Error as e:
            print(f"{table}: {e}")


# ------------------------------------------------------------
# Existing company IDs
# ------------------------------------------------------------

print("\nValid Company IDs")
print("-" * 60)

cursor.execute("""
    SELECT id
    FROM companies
    ORDER BY id
""")

companies = cursor.fetchall()

for company in companies:
    print(company[0])


conn.close()