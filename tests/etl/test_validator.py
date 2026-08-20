import pandas as pd
import pytest

from src.etl import validator


@pytest.fixture(autouse=True)
def clear_failures():
    validator.validation_failures.clear()
    yield
    validator.validation_failures.clear()


def test_dq01_duplicate_primary_key(monkeypatch):
    df = pd.DataFrame({"id": ["A", "A"]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq01_pk("companies.xlsx")

    assert any(x["rule_id"] == "DQ-01" for x in validator.validation_failures)


def test_dq02_duplicate_company_year(monkeypatch):
    df = pd.DataFrame({"company_id": ["A", "A"], "year": ["2024", "2024"]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq02_company_year("profitandloss.xlsx")

    assert any(x["rule_id"] == "DQ-02" for x in validator.validation_failures)


def test_dq03_invalid_foreign_key(monkeypatch):
    companies = pd.DataFrame({"id": ["A"]})

    data = pd.DataFrame({"company_id": ["A", "B"]})

    def fake_loader(file):
        if file == "companies.xlsx":
            return companies
        return data

    monkeypatch.setattr(validator, "load_excel", fake_loader)

    validator.validate_dq03_foreign_key("profitandloss.xlsx")

    assert any(x["rule_id"] == "DQ-03" for x in validator.validation_failures)


def test_dq04_balance_sheet_mismatch(monkeypatch):
    df = pd.DataFrame(
        {
            "company_id": ["A"],
            "year": ["2024"],
            "total_liabilities": [50],
            "total_assets": [100],
        }
    )

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq04_balance_sheet()

    assert any(x["rule_id"] == "DQ-04" for x in validator.validation_failures)


def test_dq05_opm_mismatch(monkeypatch):
    df = pd.DataFrame(
        {
            "company_id": ["A"],
            "year": ["2024"],
            "sales": [100],
            "operating_profit": [20],
            "opm_percentage": [50],
        }
    )

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq05_opm()

    assert any(x["rule_id"] == "DQ-05" for x in validator.validation_failures)


def test_dq06_negative_sales(monkeypatch):
    df = pd.DataFrame({"company_id": ["A"], "year": ["2024"], "sales": [-100]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq06_positive_sales()

    assert any(x["rule_id"] == "DQ-06" for x in validator.validation_failures)


def test_dq07_net_cash_flow_mismatch(monkeypatch):
    df = pd.DataFrame(
        {
            "company_id": ["A"],
            "year": ["2024"],
            "operating_activity": [100],
            "investing_activity": [-20],
            "financing_activity": [-10],
            "net_cash_flow": [500],
        }
    )

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq07_net_cash_flow()

    assert any(x["rule_id"] == "DQ-07" for x in validator.validation_failures)


def test_dq08_invalid_tax_rate(monkeypatch):
    df = pd.DataFrame({"company_id": ["A"], "year": ["2024"], "tax_percentage": [150]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq08_tax_rate()

    assert any(x["rule_id"] == "DQ-08" for x in validator.validation_failures)


def test_dq09_invalid_dividend_payout(monkeypatch):
    df = pd.DataFrame({"company_id": ["A"], "year": ["2024"], "dividend_payout": [150]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq09_dividend_payout()

    assert any(x["rule_id"] == "DQ-09" for x in validator.validation_failures)


def test_dq10_invalid_url(monkeypatch):
    companies = pd.DataFrame(
        {
            "id": ["A"],
            "company_logo": ["invalid-url"],
            "chart_link": ["https://example.com/chart"],
            "website": ["https://example.com"],
            "nse_profile": ["https://example.com/nse"],
            "bse_profile": ["https://example.com/bse"],
        }
    )

    documents = pd.DataFrame({"id": ["A"], "annual_report": ["invalid-report-url"]})

    def fake_loader(file):
        if file == "companies.xlsx":
            return companies
        return documents

    monkeypatch.setattr(validator, "load_excel", fake_loader)

    validator.validate_dq10_url()

    assert any(x["rule_id"] == "DQ-10" for x in validator.validation_failures)


def test_dq11_eps_sign(monkeypatch):
    df = pd.DataFrame(
        {"company_id": ["A"], "year": ["2024"], "net_profit": [100], "eps": [-5]}
    )

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq11_eps_sign()

    assert any(x["rule_id"] == "DQ-11" for x in validator.validation_failures)


def test_dq12_invalid_face_value(monkeypatch):
    df = pd.DataFrame({"id": ["A"], "face_value": [0]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq12_face_value()

    assert any(x["rule_id"] == "DQ-12" for x in validator.validation_failures)


def test_dq13_invalid_book_value(monkeypatch):
    df = pd.DataFrame({"id": ["A"], "book_value": [-10]})

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq13_book_value()

    assert any(x["rule_id"] == "DQ-13" for x in validator.validation_failures)


def test_dq14_invalid_stock_price(monkeypatch):
    df = pd.DataFrame(
        {
            "company_id": ["A"],
            "date": ["2024-01-01"],
            "open_price": [100],
            "high_price": [110],
            "low_price": [0],
            "close_price": [105],
        }
    )

    monkeypatch.setattr(validator, "load_excel", lambda _: df)

    validator.validate_dq14_stock_price()

    assert any(x["rule_id"] == "DQ-14" for x in validator.validation_failures)
