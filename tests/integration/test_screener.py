import sqlite3

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def get_streamlit_screener_data():
    conn = sqlite3.connect("db/nifty100.db")

    companies = pd.read_sql_query(
        """
        SELECT *
        FROM companies
        """,
        conn,
    )

    ratios = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        """,
        conn,
    )

    sectors = pd.read_sql_query(
        """
        SELECT *
        FROM sectors
        """,
        conn,
    )

    conn.close()

    ratios = ratios[
        ~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)
    ].copy()

    ratios["year_num"] = (
        ratios["year"].astype(str).str.extract(r"(\d{4})").astype(float)
    )

    ratios = ratios.sort_values(["company_id", "year_num"])

    latest = ratios.groupby("company_id", as_index=False).tail(1)

    df = latest.merge(companies, left_on="company_id", right_on="id", how="left")

    if not sectors.empty:
        df = df.merge(sectors, on="company_id", how="left")

    df["return_on_equity_pct"] = df["return_on_equity_pct"].fillna(df["roe_percentage"])

    df["return_on_capital_employed_pct"] = df["return_on_capital_employed_pct"].fillna(
        df["roce_percentage"]
    )

    return df


def test_screener_api_returns_success():
    response = client.get("/api/v1/screener")

    assert response.status_code == 200


def test_screener_api_returns_expected_structure():
    response = client.get("/api/v1/screener")

    data = response.json()

    assert "count" in data
    assert "filters" in data
    assert "companies" in data


def test_screener_api_count_matches_companies():
    response = client.get("api/v1/screener")

    data = response.json()

    assert data["count"] == len(data["companies"])


def test_screener_api_company_ids_exist_in_dashboard_data():
    response = client.get("api/v1/screener")

    api_data = response.json()["companies"]
    dashboard_data = get_streamlit_screener_data()

    dashboard_ids = set(
        dashboard_data["company_id"].astype(str).str.strip().str.upper()
    )

    api_ids = {str(row["company_id"]).strip().upper() for row in api_data}

    assert api_ids.issubset(dashboard_ids)


def test_screener_api_latest_rows_match_dashboard():
    response = client.get("api/v1/screener")

    api_data = response.json()["companies"]
    dashboard_data = get_streamlit_screener_data()

    dashboard_map = {
        str(row["company_id"]).strip().upper(): row
        for _, row in dashboard_data.iterrows()
    }
    for company in api_data:
        company_id = str(company["company_id"]).strip().upper()

        assert company_id in dashboard_map

        dashboard_row = dashboard_map[company_id]

        api_roe = company["roe_pct"]
        dashboard_roe = dashboard_row["return_on_equity_pct"]

        if pd.isna(dashboard_roe):
            assert api_roe is None
        else:
            assert api_roe == pytest.approx(float(dashboard_roe), abs=0.01)


def test_screener_min_roe_matches_dashboard_data():
    min_roe = 20

    response = client.get("api/v1/screener", params={"min_roe": min_roe})

    assert response.status_code == 200

    api_data = response.json()["companies"]

    for company in api_data:
        assert company["roe_pct"] is not None
        assert company["roe_pct"] >= min_roe


def test_screener_max_de_matches_dashboard_data():
    max_de = 1.5

    response = client.get("api/v1/screener", params={"max_de": max_de})

    assert response.status_code == 200

    api_data = response.json()["companies"]

    for company in api_data:
        assert company["debt_to_equity"] is not None
        assert company["debt_to_equity"] <= max_de


def test_screener_min_fcf_matches_filter():
    min_fcf = 100

    response = client.get("api/v1/screener", params={"min_fcf": min_fcf})

    assert response.status_code == 200

    api_data = response.json()["companies"]

    for company in api_data:
        assert company["free_cash_flow_cr"] is not None
        assert company["free_cash_flow_cr"] >= min_fcf


def test_screener_revenue_cagr_filter():
    min_cagr = 10

    response = client.get("api/v1/screener", params={"min_rev_cagr_5yr": min_cagr})

    assert response.status_code == 200

    api_data = response.json()["companies"]

    for company in api_data:
        assert company["revenue_cagr_5yr"] is not None
        assert company["revenue_cagr_5yr"] >= min_cagr


def test_screener_pat_cagr_filter():
    min_cagr = 10

    response = client.get("api/v1/screener", params={"min_pat_cagr_5yr": min_cagr})

    assert response.status_code == 200

    api_data = response.json()["companies"]

    for company in api_data:
        assert company["pat_cagr_5yr"] is not None
        assert company["pat_cagr_5yr"] >= min_cagr


def test_screener_invalid_negative_de():
    response = client.get("api/v1/screener", params={"max_de": -1})

    assert response.status_code == 400


def test_screener_invalid_negative_pe():
    response = client.get("api/v1/screener", params={"max_pe": -1})

    assert response.status_code == 400


def test_screener_invalid_roe():
    response = client.get("api/v1/screener", params={"min_roe": -101})

    assert response.status_code == 400


def test_screener_sorting_by_roe():
    response = client.get("api/v1/screener")

    assert response.status_code == 200

    companies = response.json()["companies"]

    roe_values = [
        company["roe_pct"] for company in companies if company["roe_pct"] is not None
    ]

    assert roe_values == sorted(roe_values, reverse=True)


def test_screener_company_names_match_dashboard():
    response = client.get("api/v1/screener")

    api_data = response.json()["companies"]
    dashboard_data = get_streamlit_screener_data()

    dashboard_names = {
        str(row["company_id"]).strip().upper(): row["company_name"]
        for _, row in dashboard_data.iterrows()
    }

    for company in api_data:
        company_id = str(company["company_id"]).strip().upper()

        assert company["company_name"] == dashboard_names[company_id]
