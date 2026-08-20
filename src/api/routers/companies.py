import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

router = APIRouter(prefix="/companies", tags=["Companies"])

DB_PATH = Path("db/nifty100.db")
TEARSHEET_DIR = Path("reports/tearsheets")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def rows_to_dict(rows):
    """Rows to dict."""
    return [dict(row) for row in rows]


def validate_company(conn, ticker):
    """Validate company."""
    company = conn.execute(
        """
        SELECT *
        FROM companies
        WHERE UPPER(id) = UPPER(?)
        """,
        (ticker,),
    ).fetchone()

    if not company:
        raise HTTPException(status_code=404, detail=f"Company '{ticker}' not found")

    return dict(company)


def year_filter(column, from_year, to_year):
    """Year filter."""
    conditions = []
    params = []

    if from_year:
        conditions.append(f"{column} >= ?")
        params.append(from_year)

    if to_year:
        conditions.append(f"{column} <= ?")
        params.append(to_year)

    if conditions:
        return " AND " + " AND ".join(conditions), params

    return "", []


@router.get("")
def get_companies(
    sector: str | None = None,
    market_cap_category: str | None = None,
    search: str | None = None,
):
    """Get companies."""
    conn = get_connection()

    try:
        query = """
            SELECT
                c.id AS company_id,
                c.company_name,
                s.broad_sector,
                s.sub_sector,
                c.roe_percentage AS roe_pct,
                c.roce_percentage AS roce_pct,
                s.market_cap_category
            FROM companies c
            LEFT JOIN sectors s
                ON c.id = s.company_id
            WHERE 1=1
        """

        params = []

        if sector:
            query += """
                AND (
                    LOWER(s.broad_sector) = LOWER(?)
                    OR LOWER(s.sub_sector) = LOWER(?)
                )
            """
            params.extend([sector, sector])

        if market_cap_category:
            query += """
                AND LOWER(s.market_cap_category) = LOWER(?)
            """
            params.append(market_cap_category)

        if search:
            query += """
                AND (
                    LOWER(c.id) LIKE LOWER(?)
                    OR LOWER(c.company_name) LIKE LOWER(?)
                )
            """
            search_value = f"%{search}%"
            params.extend([search_value, search_value])

        query += " ORDER BY c.id"

        rows = conn.execute(query, params).fetchall()

        return {"count": len(rows), "companies": rows_to_dict(rows)}

    finally:
        conn.close()


@router.get("/{ticker}")
def get_company_profile(ticker: str):
    """Get company profile."""
    conn = get_connection()

    try:
        company = validate_company(conn, ticker)

        sector = conn.execute(
            """
            SELECT
                broad_sector,
                sub_sector,
                index_weight_pct,
                market_cap_category
            FROM sectors
            WHERE company_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (ticker.upper(),),
        ).fetchone()

        latest_ratios = conn.execute(
            """
            SELECT *
            FROM financial_ratios
            WHERE company_id = ?
            ORDER BY year DESC
            LIMIT 1
            """,
            (ticker.upper(),),
        ).fetchone()

        latest_market = conn.execute(
            """
            SELECT *
            FROM market_cap
            WHERE company_id = ?
            ORDER BY year DESC
            LIMIT 1
            """,
            (ticker.upper(),),
        ).fetchone()

        return {
            "company": company,
            "sector": dict(sector) if sector else None,
            "latest_kpis": dict(latest_ratios) if latest_ratios else None,
            "latest_valuation": dict(latest_market) if latest_market else None,
        }

    finally:
        conn.close()


@router.get("/{ticker}/pl")
def get_company_profit_loss(
    ticker: str,
    from_year: str | None = Query(None),
    to_year: str | None = Query(None),
):
    """Get company profit loss."""
    conn = get_connection()

    try:
        validate_company(conn, ticker)

        extra_filter, params = year_filter("year", from_year, to_year)

        query = f"""
            SELECT *
            FROM profitandloss
            WHERE company_id = ?
            {extra_filter}
            ORDER BY year
        """

        params.insert(0, ticker.upper())

        rows = conn.execute(query, params).fetchall()

        return {
            "company_id": ticker.upper(),
            "count": len(rows),
            "history": rows_to_dict(rows),
        }

    finally:
        conn.close()


@router.get("/{ticker}/bs")
def get_company_balance_sheet(
    ticker: str,
    from_year: str | None = Query(None),
    to_year: str | None = Query(None),
):
    """Get company balance sheet."""
    conn = get_connection()

    try:
        validate_company(conn, ticker)

        extra_filter, params = year_filter("year", from_year, to_year)

        query = f"""
            SELECT *
            FROM balancesheet
            WHERE company_id = ?
            {extra_filter}
            ORDER BY year
        """

        params.insert(0, ticker.upper())

        rows = conn.execute(query, params).fetchall()

        return {
            "company_id": ticker.upper(),
            "count": len(rows),
            "history": rows_to_dict(rows),
        }

    finally:
        conn.close()


@router.get("/{ticker}/cashflow")
def get_company_cashflow(
    ticker: str,
    from_year: str | None = Query(None),
    to_year: str | None = Query(None),
):
    """Get company cashflow."""
    conn = get_connection()

    try:
        validate_company(conn, ticker)

        extra_filter, params = year_filter("year", from_year, to_year)

        query = f"""
            SELECT *
            FROM cashflow
            WHERE company_id = ?
            {extra_filter}
            ORDER BY year
        """

        params.insert(0, ticker.upper())

        rows = conn.execute(query, params).fetchall()

        return {
            "company_id": ticker.upper(),
            "count": len(rows),
            "history": rows_to_dict(rows),
        }

    finally:
        conn.close()


@router.get("/{ticker}/ratios")
def get_company_ratios(ticker: str, year: str | None = Query(None)):
    """Get company ratios."""
    conn = get_connection()

    try:
        validate_company(conn, ticker)

        if year:
            rows = conn.execute(
                """
                SELECT *
                FROM financial_ratios
                WHERE company_id = ?
                AND year = ?
                ORDER BY year
                """,
                (ticker.upper(), year),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM financial_ratios
                WHERE company_id = ?
                ORDER BY year
                """,
                (ticker.upper(),),
            ).fetchall()

        return {
            "company_id": ticker.upper(),
            "count": len(rows),
            "ratios": rows_to_dict(rows),
        }

    finally:
        conn.close()


@router.get("/{ticker}/tearsheet")
def get_company_tearsheet(ticker: str):
    """Get company tearsheet."""
    conn = get_connection()

    try:
        validate_company(conn, ticker)
    finally:
        conn.close()

    ticker = ticker.upper()

    possible_files = [
        TEARSHEET_DIR / f"{ticker}_tearsheet.pdf",
        TEARSHEET_DIR / f"{ticker}_tearsheet.pdf",
        TEARSHEET_DIR / f"{ticker}.pdf",
    ]

    pdf_path = None

    for path in possible_files:
        if path.exists():
            pdf_path = path
            break

    if pdf_path is None:
        matches = list(TEARSHEET_DIR.glob(f"*{ticker}*.pdf"))

        if matches:
            pdf_path = matches[0]

    if pdf_path is None:
        raise HTTPException(
            status_code=404, detail=f"Tearsheet PDF not found for '{ticker}'"
        )

    return FileResponse(
        path=str(pdf_path), media_type="application/pdf", filename=pdf_path.name
    )
