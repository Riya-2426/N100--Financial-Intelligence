import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/market-cap", tags=["Valuation"])

DB_PATH = Path("db/nifty100.db")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@router.get("/{ticker}")
def get_market_cap_history(ticker: str):
    """Get market cap history."""
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT
                company_id,
                year,
                market_cap_crore,
                enterprise_value_crore,
                pe_ratio,
                pb_ratio,
                ev_ebitda,
                dividend_yield_pct
            FROM market_cap
            WHERE UPPER(company_id) = UPPER(?)
            AND CAST(year AS INTEGER) BETWEEN 2019 AND 2024
            ORDER BY CAST(year AS INTEGER)
            """,
            (ticker,),
        ).fetchall()

        if not rows:
            raise HTTPException(
                status_code=404, detail=f"No valuation data found for '{ticker}'"
            )

        return {
            "ticker": ticker.upper(),
            "period": "2019-2024",
            "count": len(rows),
            "history": [
                {
                    "year": row["year"],
                    "market_cap_crore": row["market_cap_crore"],
                    "enterprise_value_crore": row["enterprise_value_crore"],
                    "pe_ratio": row["pe_ratio"],
                    "pb_ratio": row["pb_ratio"],
                    "ev_ebitda": row["ev_ebitda"],
                    "dividend_yield_pct": row["dividend_yield_pct"],
                }
                for row in rows
            ],
        }

    finally:
        conn.close()
