"""
tests/etl/test_loader.py
------------------------
Unit tests for src.etl.loader.load_excel()

Covers:
1. Correct row count
2. Correct column names
3. Formatted Excel files (header=1)
4. Standard Excel files (header=0)
5. Column-name cleaning
6. String-value cleaning
7. Multiple dataset schemas
"""

import pandas as pd
import pytest

from src.etl.loader import load_excel

# -------------------------------------------------------------------
# Helper
# -------------------------------------------------------------------


def create_excel_file(tmp_path, file_name, data, formatted=False):
    """
    Create a temporary Excel file for testing.

    For formatted files, loader.py expects the actual header
    to be on row 2 (header=1), so we write one dummy row first.
    """

    file_path = tmp_path / file_name

    df = pd.DataFrame(data)

    if formatted:
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            # Dummy first row
            pd.DataFrame([["dummy"] * len(df.columns)]).to_excel(
                writer,
                index=False,
                header=False,
                startrow=0,
            )

            # Actual data/header starts from row 2
            df.to_excel(
                writer,
                index=False,
                startrow=1,
            )
    else:
        df.to_excel(
            file_path,
            index=False,
        )

    return file_path


# -------------------------------------------------------------------
# Test 1
# -------------------------------------------------------------------


def test_load_excel_correct_row_count(tmp_path, monkeypatch):
    """Loader should return the correct number of rows."""

    data = {
        "id": [1, 2, 3, 4, 5],
        "company_name": [
            "TCS",
            "Infosys",
            "HDFC",
            "Reliance",
            "ITC",
        ],
    }

    create_excel_file(
        tmp_path,
        "test.xlsx",
        data,
        formatted=False,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("test.xlsx")

    assert len(df) == 5


# -------------------------------------------------------------------
# Test 2
# -------------------------------------------------------------------


def test_load_excel_correct_column_names(tmp_path, monkeypatch):
    """Loader should preserve valid column names after cleaning."""

    data = {
        "id": [1, 2],
        "company_name": ["TCS", "Infosys"],
        "year": [2024, 2025],
    }

    create_excel_file(
        tmp_path,
        "companies_test.xlsx",
        data,
        formatted=False,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("companies_test.xlsx")

    assert list(df.columns) == [
        "id",
        "company_name",
        "year",
    ]


# -------------------------------------------------------------------
# Test 3
# -------------------------------------------------------------------


def test_formatted_file_uses_second_row_as_header(tmp_path, monkeypatch):
    """
    Formatted files should use header=1 according to FORMATTED_FILES.
    """

    data = {
        "Company Name": ["TCS", "Infosys"],
        "Year": [2024, 2025],
    }

    create_excel_file(
        tmp_path,
        "analysis.xlsx",
        data,
        formatted=True,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("analysis.xlsx")

    assert list(df.columns) == [
        "company_name",
        "year",
    ]

    assert len(df) == 2


# -------------------------------------------------------------------
# Test 4
# -------------------------------------------------------------------


def test_standard_file_uses_first_row_as_header(tmp_path, monkeypatch):
    """Non-formatted files should use header=0."""

    data = {
        "ticker": ["TCS", "INFY", "RELIANCE"],
        "price": [3500, 1800, 2900],
    }

    create_excel_file(
        tmp_path,
        "stock_prices.xlsx",
        data,
        formatted=False,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("stock_prices.xlsx")

    assert list(df.columns) == [
        "ticker",
        "price",
    ]

    assert len(df) == 3


# -------------------------------------------------------------------
# Test 5
# -------------------------------------------------------------------


def test_column_names_are_cleaned(tmp_path, monkeypatch):
    """
    Column names should be:
    - stripped
    - lowercase
    - spaces replaced by underscores
    - newline removed
    """

    data = {
        " Company Name ": ["TCS"],
        "Profit\nAfter Tax": [100],
        "  ROE Percentage  ": [15.5],
    }

    create_excel_file(
        tmp_path,
        "cleaning_test.xlsx",
        data,
        formatted=False,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("cleaning_test.xlsx")

    assert list(df.columns) == [
        "company_name",
        "profit_after_tax",
        "roe_percentage",
    ]


# -------------------------------------------------------------------
# Test 6
# -------------------------------------------------------------------


def test_string_values_are_cleaned(tmp_path, monkeypatch):
    """
    String cell values should have surrounding whitespace removed
    and newlines replaced by spaces.
    """

    data = {
        "company": [
            "  Tata Motors  ",
            "Reliance\nIndustries",
        ],
    }

    create_excel_file(
        tmp_path,
        "string_cleaning.xlsx",
        data,
        formatted=False,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("string_cleaning.xlsx")

    assert df.loc[0, "company"] == "Tata Motors"
    assert df.loc[1, "company"] == "Reliance Industries"


# -------------------------------------------------------------------
# Test 7
# -------------------------------------------------------------------


def test_profitandloss_file_schema(tmp_path, monkeypatch):
    """profitandloss.xlsx should load with the expected test schema."""

    data = {
        "Company ID": [1, 2, 3],
        "Year": [2022, 2023, 2024],
        "Revenue": [100, 120, 150],
        "Net Profit": [10, 15, 20],
    }

    create_excel_file(
        tmp_path,
        "profitandloss.xlsx",
        data,
        formatted=True,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("profitandloss.xlsx")

    assert len(df) == 3
    assert list(df.columns) == [
        "company_id",
        "year",
        "revenue",
        "net_profit",
    ]


# -------------------------------------------------------------------
# Test 8
# -------------------------------------------------------------------


def test_balancesheet_file_schema(tmp_path, monkeypatch):
    """balancesheet.xlsx should load with cleaned column names."""

    data = {
        "Company ID": [1, 2],
        "Year": [2023, 2024],
        "Total Assets": [500, 600],
        "Total Equity": [200, 250],
    }

    create_excel_file(
        tmp_path,
        "balancesheet.xlsx",
        data,
        formatted=True,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("balancesheet.xlsx")

    assert len(df) == 2
    assert list(df.columns) == [
        "company_id",
        "year",
        "total_assets",
        "total_equity",
    ]


# -------------------------------------------------------------------
# Test 9
# -------------------------------------------------------------------


def test_cashflow_file_schema(tmp_path, monkeypatch):
    """cashflow.xlsx should load with the expected test schema."""

    data = {
        "Company ID": [1, 2],
        "Year": [2023, 2024],
        "Cash From Operations": [100, 120],
        "Capital Expenditure": [-30, -40],
    }

    create_excel_file(
        tmp_path,
        "cashflow.xlsx",
        data,
        formatted=True,
    )

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    df = load_excel("cashflow.xlsx")

    assert len(df) == 2
    assert list(df.columns) == [
        "company_id",
        "year",
        "cash_from_operations",
        "capital_expenditure",
    ]


# -------------------------------------------------------------------
# Test 10
# -------------------------------------------------------------------


def test_missing_file_raises_file_not_found_error(
    tmp_path,
    monkeypatch,
):
    """Loading a file that does not exist should raise FileNotFoundError."""

    monkeypatch.setattr(
        "src.etl.loader.RAW_DATA",
        tmp_path,
    )

    with pytest.raises(FileNotFoundError):
        load_excel("does_not_exist.xlsx")
