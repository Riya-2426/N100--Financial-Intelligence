import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.etl.loader import load_excel

load_dotenv()

OUTPUT_PATH = Path(os.getenv("OUTPUT_PATH", "data/output"))

validation_failures = []


def add_failure(rule_id, severity, table, row_identifier, message):
    """Add failure."""
    validation_failures.append(
        {
            "rule_id": rule_id,
            "severity": severity,
            "table": table,
            "row_identifier": row_identifier,
            "message": message,
        }
    )


def validate_dq01_pk(file_name):
    """Validate dq01 pk."""
    df = load_excel(file_name)

    duplicate_rows = df[df["id"].duplicated(keep=False)]

    if duplicate_rows.empty:
        print(f"✅ DQ-01 Passed : {file_name}")
        return

    print(f"❌ DQ-01 Failed : {file_name}")

    for _, row in duplicate_rows.iterrows():
        add_failure(
            rule_id="DQ-01",
            severity="CRITICAL",
            table=file_name.replace(".xlsx", ""),
            row_identifier=row["id"],
            message="Duplicate Primary Key",
        )


def validate_dq02_company_year(file_name):
    """Validate dq02 company year."""
    df = load_excel(file_name)

    if "company_id" not in df.columns or "year" not in df.columns:
        print(f"⏭️ DQ-02 Skipped : {file_name}")
        return

    duplicate_rows = df[df.duplicated(subset=["company_id", "year"], keep=False)]

    if duplicate_rows.empty:
        print(f"✅ DQ-02 Passed : {file_name}")
        return

    print(f"❌ DQ-02 Failed : {file_name}")

    for _, row in duplicate_rows.iterrows():
        add_failure(
            rule_id="DQ-02",
            severity="CRITICAL",
            table=file_name.replace(".xlsx", ""),
            row_identifier=f"{row['company_id']} | {row['year']}",
            message="Duplicate (company_id, year)",
        )


def validate_dq03_foreign_key(file_name):
    """Validate dq03 foreign key."""
    if file_name == "companies.xlsx":
        print(f"⏭️ DQ-03 Skipped : {file_name}")
        return
    companies = load_excel("companies.xlsx")
    df = load_excel(file_name)
    if "company_id" not in df.columns:
        print(f"⏭️ DQ-03 Skipped : {file_name}")
        return
    valid_company_ids = set(companies["id"].astype(str).str.strip())
    invalid_rows = df[~df["company_id"].astype(str).str.strip().isin(valid_company_ids)]
    if invalid_rows.empty:
        print(f"✅ DQ-03 Passed : {file_name}")
        return
    print(f"❌ DQ-03 Failed : {file_name}")
    for _, row in invalid_rows.iterrows():

        add_failure(
            rule_id="DQ-03",
            severity="CRITICAL",
            table=file_name.replace(".xlsx", ""),
            row_identifier=str(row["company_id"]),
            message="Foreign key not found in companies table",
        )


def validate_dq04_balance_sheet():
    """Validate dq04 balance sheet."""
    df = load_excel("balancesheet.xlsx")

    liabilities = "total_liabilities"
    assets = "total_assets"

    if liabilities not in df.columns or assets not in df.columns:
        print("⏭️ DQ-04 Skipped : balancesheet.xlsx")
        return

    failed = False

    for _, row in df.iterrows():

        total_liabilities = float(row[liabilities])
        total_assets = float(row[assets])

        if total_assets == 0:
            continue

        difference = abs(total_liabilities - total_assets)
        percentage = (difference / total_assets) * 100

        if percentage >= 1:
            failed = True

            add_failure(
                rule_id="DQ-04",
                severity="WARNING",
                table="balancesheet",
                row_identifier=f"{row['company_id']} | {row['year']}",
                message=f"Liabilities and Assets differ by {percentage:.2f}%",
            )

    if failed:
        print("❌ DQ-04 Failed : balancesheet.xlsx")
    else:
        print("✅ DQ-04 Passed : balancesheet.xlsx")


def validate_dq05_opm():
    """Validate dq05 opm."""
    df = load_excel("profitandloss.xlsx")

    required_columns = [
        "company_id",
        "year",
        "sales",
        "operating_profit",
        "opm_percentage",
    ]

    if not all(col in df.columns for col in required_columns):
        print("⏭️ DQ-05 Skipped : profitandloss.xlsx")
        return

    failed = False

    for _, row in df.iterrows():

        sales = row["sales"]
        operating_profit = row["operating_profit"]
        actual_opm = row["opm_percentage"]

        if pd.isna(sales) or sales == 0:
            continue

        calculated_opm = round((operating_profit / sales) * 100, 2)

        if abs(calculated_opm - actual_opm) > 1:

            failed = True

            add_failure(
                rule_id="DQ-05",
                severity="WARNING",
                table="profitandloss",
                row_identifier=f"{row['company_id']} | {row['year']}",
                message=f"Expected OPM {calculated_opm:.2f}%, Found {actual_opm}%",
            )

    if failed:
        print("❌ DQ-05 Failed : profitandloss.xlsx")
    else:
        print("✅ DQ-05 Passed : profitandloss.xlsx")


def validate_dq06_positive_sales():
    """Validate dq06 positive sales."""
    df = load_excel("profitandloss.xlsx")

    if "sales" not in df.columns:
        print("⏭️ DQ-06 Skipped : profitandloss.xlsx")
        return

    invalid_rows = df[df["sales"] <= 0]

    if invalid_rows.empty:
        print("✅ DQ-06 Passed : profitandloss.xlsx")
        return

    print("❌ DQ-06 Failed : profitandloss.xlsx")

    for _, row in invalid_rows.iterrows():
        add_failure(
            rule_id="DQ-06",
            severity="WARNING",
            table="profitandloss",
            row_identifier=f"{row['company_id']} | {row['year']}",
            message=f"Sales should be positive. Found {row['sales']}",
        )


def validate_dq07_net_cash_flow():
    """Validate dq07 net cash flow."""
    df = load_excel("cashflow.xlsx")

    required_columns = [
        "company_id",
        "year",
        "operating_activity",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
    ]

    if not all(col in df.columns for col in required_columns):
        print("⏭️ DQ-07 Skipped : cashflow.xlsx")
        return

    failed = False

    for _, row in df.iterrows():

        operating = row["operating_activity"]
        investing = row["investing_activity"]
        financing = row["financing_activity"]
        actual_net_cash = row["net_cash_flow"]

        if (
            pd.isna(operating)
            or pd.isna(investing)
            or pd.isna(financing)
            or pd.isna(actual_net_cash)
        ):
            continue

        calculated_net_cash = operating + investing + financing

        if abs(calculated_net_cash - actual_net_cash) > 1:

            failed = True

            add_failure(
                rule_id="DQ-07",
                severity="WARNING",
                table="cashflow",
                row_identifier=f"{row['company_id']} | {row['year']}",
                message=f"Expected Net Cash Flow {calculated_net_cash}, Found {actual_net_cash}",
            )

    if failed:
        print("❌ DQ-07 Failed : cashflow.xlsx")
    else:
        print("✅ DQ-07 Passed : cashflow.xlsx")


def validate_dq08_tax_rate():
    """Validate dq08 tax rate."""
    df = load_excel("profitandloss.xlsx")

    required_columns = ["company_id", "year", "tax_percentage"]

    if not all(col in df.columns for col in required_columns):
        print("⏭️ DQ-08 Skipped : profitandloss.xlsx")
        return

    invalid_rows = df[(df["tax_percentage"] < 0) | (df["tax_percentage"] > 100)]

    if invalid_rows.empty:
        print("✅ DQ-08 Passed : profitandloss.xlsx")
        return

    print("❌ DQ-08 Failed : profitandloss.xlsx")

    for _, row in invalid_rows.iterrows():
        add_failure(
            rule_id="DQ-08",
            severity="WARNING",
            table="profitandloss",
            row_identifier=f"{row['company_id']} | {row['year']}",
            message=f"Invalid Tax Percentage: {row['tax_percentage']}%",
        )


def validate_dq09_dividend_payout():
    """Validate dq09 dividend payout."""
    df = load_excel("profitandloss.xlsx")

    required_columns = ["company_id", "year", "dividend_payout"]

    if not all(col in df.columns for col in required_columns):
        print("⏭️ DQ-09 Skipped : profitandloss.xlsx")
        return

    invalid_rows = df[(df["dividend_payout"] < 0) | (df["dividend_payout"] > 100)]

    if invalid_rows.empty:
        print("✅ DQ-09 Passed : profitandloss.xlsx")
        return

    print("❌ DQ-09 Failed : profitandloss.xlsx")

    for _, row in invalid_rows.iterrows():
        add_failure(
            rule_id="DQ-09",
            severity="WARNING",
            table="profitandloss",
            row_identifier=f"{row['company_id']} | {row['year']}",
            message=f"Invalid Dividend Payout: {row['dividend_payout']}%",
        )


import re


def validate_dq10_url():
    """Validate dq10 url."""
    url_pattern = re.compile(r"^https?://.+")

    files_and_columns = {
        "companies.xlsx": [
            "company_logo",
            "chart_link",
            "website",
            "nse_profile",
            "bse_profile",
        ],
        "documents.xlsx": ["annual_report"],
    }

    failed = False

    for file_name, columns in files_and_columns.items():

        df = load_excel(file_name)

        for column in columns:

            if column not in df.columns:
                continue

            invalid_rows = df[
                df[column].notna() & (~df[column].astype(str).str.match(url_pattern))
            ]

            for _, row in invalid_rows.iterrows():

                failed = True

                identifier = row["company_id"] if "company_id" in row else row["id"]

                add_failure(
                    rule_id="DQ-10",
                    severity="WARNING",
                    table=file_name.replace(".xlsx", ""),
                    row_identifier=str(identifier),
                    message=f"Invalid URL in column '{column}'",
                )

    if failed:
        print("❌ DQ-10 Failed : URL Validation")
    else:
        print("✅ DQ-10 Passed : URL Validation")


def validate_dq11_eps_sign():
    """Validate dq11 eps sign."""
    df = load_excel("profitandloss.xlsx")

    if "eps" not in df.columns or "net_profit" not in df.columns:
        print("⏭️ DQ-11 Skipped : profitandloss.xlsx")
        return

    invalid = df[
        ((df["net_profit"] > 0) & (df["eps"] < 0))
        | ((df["net_profit"] < 0) & (df["eps"] > 0))
    ]

    if invalid.empty:
        print("✅ DQ-11 Passed : profitandloss.xlsx")
        return

    print("❌ DQ-11 Failed : profitandloss.xlsx")

    for _, row in invalid.iterrows():
        add_failure(
            "DQ-11",
            "WARNING",
            "profitandloss",
            f"{row['company_id']} | {row['year']}",
            "EPS sign inconsistent with Net Profit",
        )


def validate_dq12_face_value():
    """Validate dq12 face value."""
    df = load_excel("companies.xlsx")

    if "face_value" not in df.columns:
        print("⏭️ DQ-12 Skipped : companies.xlsx")
        return

    invalid = df[df["face_value"] <= 0]

    if invalid.empty:
        print("✅ DQ-12 Passed : companies.xlsx")
        return

    print("❌ DQ-12 Failed : companies.xlsx")

    for _, row in invalid.iterrows():
        add_failure(
            "DQ-12",
            "WARNING",
            "companies",
            row["id"],
            "Face Value should be greater than 0",
        )


def validate_dq13_book_value():
    """Validate dq13 book value."""
    df = load_excel("companies.xlsx")

    if "book_value" not in df.columns:
        print("⏭️ DQ-13 Skipped : companies.xlsx")
        return

    invalid = df[df["book_value"] <= 0]

    if invalid.empty:
        print("✅ DQ-13 Passed : companies.xlsx")
        return

    print("❌ DQ-13 Failed : companies.xlsx")

    for _, row in invalid.iterrows():
        add_failure(
            "DQ-13", "WARNING", "companies", row["id"], "Book Value should be positive"
        )


def validate_dq14_stock_price():
    """Validate dq14 stock price."""
    df = load_excel("stock_prices.xlsx")

    cols = ["open_price", "high_price", "low_price", "close_price"]

    invalid = df[(df[cols] <= 0).any(axis=1)]

    if invalid.empty:
        print("✅ DQ-14 Passed : stock_prices.xlsx")
        return

    print("❌ DQ-14 Failed : stock_prices.xlsx")

    for _, row in invalid.iterrows():
        add_failure(
            "DQ-14",
            "WARNING",
            "stock_prices",
            f"{row['company_id']} | {row['date']}",
            "Negative or Zero Stock Price",
        )


def validate_dq15_volume():
    """Validate dq15 volume."""
    df = load_excel("stock_prices.xlsx")

    if "volume" not in df.columns:
        print("⏭️ DQ-15 Skipped : stock_prices.xlsx")
        return

    invalid = df[df["volume"] < 0]

    if invalid.empty:
        print("✅ DQ-15 Passed : stock_prices.xlsx")
        return

    print("❌ DQ-15 Failed : stock_prices.xlsx")

    for _, row in invalid.iterrows():
        add_failure(
            "DQ-15",
            "WARNING",
            "stock_prices",
            f"{row['company_id']} | {row['date']}",
            "Negative Trading Volume",
        )


def validate_dq16_missing_values():
    """Validate dq16 missing values."""
    files = [
        "companies.xlsx",
        "balancesheet.xlsx",
        "cashflow.xlsx",
        "profitandloss.xlsx",
        "analysis.xlsx",
        "documents.xlsx",
        "prosandcons.xlsx",
        "financial_ratios.xlsx",
        "market_cap.xlsx",
        "peer_groups.xlsx",
        "sectors.xlsx",
        "stock_prices.xlsx",
    ]

    failed = False

    for file in files:

        df = load_excel(file)

        missing = df[df.isnull().any(axis=1)]

        for _, row in missing.iterrows():

            failed = True

            identifier = row["id"] if "id" in df.columns else "Unknown"

            add_failure(
                "DQ-16",
                "WARNING",
                file.replace(".xlsx", ""),
                str(identifier),
                "Missing Value Found",
            )

    if failed:
        print("❌ DQ-16 Failed")
    else:
        print("✅ DQ-16 Passed")


def save_validation_report():
    """Save validation report."""
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(validation_failures)

    report.to_csv(
        OUTPUT_PATH / "validation_failures.csv",
        index=False,
    )

    print("\nValidation report generated successfully.")
    print(OUTPUT_PATH / "validation_failures.csv")


def run_all_validations():
    """Run all validations."""
    files = [
        "companies.xlsx",
        "balancesheet.xlsx",
        "cashflow.xlsx",
        "profitandloss.xlsx",
        "analysis.xlsx",
        "documents.xlsx",
        "prosandcons.xlsx",
        "financial_ratios.xlsx",
        "market_cap.xlsx",
        "peer_groups.xlsx",
        "sectors.xlsx",
        "stock_prices.xlsx",
    ]

    for file in files:
        validate_dq01_pk(file)

    for file in files:
        validate_dq02_company_year(file)

    for file in files:
        validate_dq03_foreign_key(file)

    validate_dq04_balance_sheet()
    validate_dq05_opm()
    validate_dq06_positive_sales()
    validate_dq07_net_cash_flow()
    validate_dq08_tax_rate()
    validate_dq09_dividend_payout()
    validate_dq10_url()
    validate_dq11_eps_sign()
    validate_dq12_face_value()
    validate_dq13_book_value()
    validate_dq14_stock_price()
    validate_dq15_volume()
    validate_dq16_missing_values()
    save_validation_report()


if __name__ == "__main__":
    run_all_validations()
