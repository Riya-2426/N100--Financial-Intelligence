import sqlite3
from pathlib import Path
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/companies", tags=["Documents"])

DB_PATH = Path("db/nifty100.db")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def check_url(url):
    """Check url."""
    if not url:
        return False

    try:
        request = Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})

        with urlopen(request, timeout=5) as response:
            return 200 <= response.status < 400

    except (OSError, ValueError):
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0"})

            with urlopen(request, timeout=5) as response:
                return 200 <= response.status < 400

        except (OSError, ValueError):
            return False


@router.get("/{ticker}/documents")
def get_company_documents(ticker: str):
    """Get company documents."""
    conn = get_connection()

    try:
        company = conn.execute(
            """
            SELECT id, company_name
            FROM companies
            WHERE UPPER(id) = UPPER(?)
            """,
            (ticker,),
        ).fetchone()

        if company is None:
            raise HTTPException(status_code=404, detail=f"Company '{ticker}' not found")

        rows = conn.execute(
            """
            SELECT
                year,
                annual_report
            FROM documents
            WHERE UPPER(company_id) = UPPER(?)
            ORDER BY
                CASE
                    WHEN year GLOB '[0-9][0-9][0-9][0-9]'
                    THEN CAST(year AS INTEGER)
                    ELSE 0
                END DESC
            """,
            (ticker,),
        ).fetchall()

        documents = []

        for row in rows:
            url = row["annual_report"]

            documents.append(
                {
                    "year": row["year"],
                    "annual_report": url,
                    "is_url_valid": check_url(url),
                }
            )

        return {
            "ticker": company["id"],
            "company_name": company["company_name"],
            "document_count": len(documents),
            "documents": documents,
        }

    finally:
        conn.close()
