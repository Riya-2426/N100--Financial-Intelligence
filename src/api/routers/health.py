import sqlite3
import time

from fastapi import APIRouter

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)

DB_PATH = "db/nifty100.db"

START_TIME = time.time()


@router.get("")
def health_check():
    """Health check."""
    conn = sqlite3.connect(DB_PATH)

    tables = [
        "companies",
        "profitandloss",
        "balancesheet",
        "cashflow",
        "analysis",
        "documents",
        "prosandcons",
        "sectors",
        "financial_ratios",
        "market_cap",
    ]

    counts = {}

    for table in tables:
        try:
            counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        except sqlite3.Error:
            counts[table] = 0

    conn.close()

    return {
        "status": "ok",
        "db_row_counts": counts,
        "uptime_seconds": round(
            time.time() - START_TIME,
            2,
        ),
        "version": "1.0.0",
    }
