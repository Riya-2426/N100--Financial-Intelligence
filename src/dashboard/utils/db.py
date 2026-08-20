import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[3]

DATABASE = BASE_DIR / "db" / "nifty100.db"


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE)


# Companies


@st.cache_data(ttl=600)
def get_companies():
    """Get companies."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM companies
        ORDER BY company_name
        """,
        conn,
    )

    conn.close()

    return df


# Financial Ratios


@st.cache_data(ttl=600)
def get_ratios(ticker, year=None):
    """Get ratios."""
    conn = get_connection()

    query = """
        SELECT *
        FROM financial_ratios
        WHERE company_id = ?
    """

    params = [ticker]

    if year is not None:
        query += " AND year=?"
        params.append(year)

    query += " ORDER BY year"

    df = pd.read_sql_query(
        query,
        conn,
        params=params,
    )

    conn.close()

    return df


# Profit & Loss


@st.cache_data(ttl=600)
def get_pl(ticker):
    """Get pl."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM profitandloss
        WHERE company_id=?
        ORDER BY year
        """,
        conn,
        params=[ticker],
    )

    conn.close()

    return df


# Balance Sheet


@st.cache_data(ttl=600)
def get_bs(ticker):
    """Get bs."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM balancesheet
        WHERE company_id=?
        ORDER BY year
        """,
        conn,
        params=[ticker],
    )

    conn.close()

    return df


# Cash Flow


@st.cache_data(ttl=600)
def get_cf(ticker):
    """Get cf."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM cashflow
        WHERE company_id=?
        ORDER BY year
        """,
        conn,
        params=[ticker],
    )

    conn.close()

    return df


# Sectors


@st.cache_data(ttl=600)
def get_sectors():
    """Get sectors."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM sectors
        ORDER BY broad_sector
        """,
        conn,
    )

    conn.close()

    return df


# Peer Groups


@st.cache_data(ttl=600)
def get_peers(group_name):
    """Get peers."""
    conn = get_connection()

    query = """
        SELECT *
        FROM peer_percentiles
        WHERE peer_group_name=?
    """

    df = pd.read_sql_query(
        query,
        conn,
        params=[group_name],
    )

    conn.close()

    return df


# All Financial Ratios


@st.cache_data(ttl=600)
def get_all_ratios():
    """Get all ratios."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        """,
        conn,
    )

    conn.close()

    return df


# Valuation


@st.cache_data(ttl=600)
def get_valuation(ticker):
    """Get valuation."""
    conn = get_connection()

    tables = pd.read_sql_query(
        """
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        """,
        conn,
    )

    if "valuation" not in tables["name"].values:
        conn.close()
        return pd.DataFrame()

    df = pd.read_sql_query(
        """
        SELECT *
        FROM valuation
        WHERE company_id=?
        """,
        conn,
        params=[ticker],
    )
    conn.close()
    return df
