import sqlite3
import statistics
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/sectors", tags=["Sectors"])

DB_PATH = Path("db/nifty100.db")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def median(values):
    """Median."""
    values = [float(value) for value in values if value is not None]

    if not values:
        return None

    return round(statistics.median(values), 2)


def get_latest_ratios(conn):
    """Get latest ratios."""
    rows = conn.execute("""
        SELECT fr.*
        FROM financial_ratios fr
        INNER JOIN (
            SELECT
                company_id,
                MAX(rowid) AS latest_row
            FROM financial_ratios
            GROUP BY company_id
        ) latest
        ON fr.company_id = latest.company_id
        AND fr.rowid = latest.latest_row
        """).fetchall()

    return {row["company_id"]: dict(row) for row in rows}


def get_company_map(conn):
    """Get company map."""
    rows = conn.execute("""
        SELECT
            id,
            company_name,
            company_logo,
            chart_link,
            about_company,
            website,
            nse_profile,
            bse_profile,
            face_value,
            book_value,
            roce_percentage,
            roe_percentage
        FROM companies
        """).fetchall()

    return {row["id"]: dict(row) for row in rows}


def get_latest_market_data(conn):
    """Get latest market data."""
    rows = conn.execute("""
        SELECT mc.*
        FROM market_cap mc
        INNER JOIN (
            SELECT
                company_id,
                MAX(rowid) AS latest_row
            FROM market_cap
            GROUP BY company_id
        ) latest
        ON mc.company_id = latest.company_id
        AND mc.rowid = latest.latest_row
        """).fetchall()

    return {row["company_id"]: dict(row) for row in rows}


@router.get("")
def get_sectors():
    """Get sectors."""
    conn = get_connection()

    try:
        sector_rows = conn.execute("""
            SELECT
                company_id,
                broad_sector,
                sub_sector,
                index_weight_pct,
                market_cap_category
            FROM sectors
            WHERE broad_sector IS NOT NULL
            """).fetchall()

        ratios = get_latest_ratios(conn)
        market_data = get_latest_market_data(conn)

        sector_companies = {}

        for row in sector_rows:
            sector_name = row["broad_sector"]

            if sector_name not in sector_companies:
                sector_companies[sector_name] = []

            sector_companies[sector_name].append(row["company_id"])

        results = []

        for sector_name, company_ids in sorted(sector_companies.items()):
            roe_values = []
            de_values = []
            pe_values = []

            for company_id in company_ids:
                ratio = ratios.get(company_id, {})
                market = market_data.get(company_id, {})

                roe_values.append(ratio.get("return_on_equity_pct"))

                de_values.append(ratio.get("debt_to_equity"))

                pe_values.append(market.get("pe_ratio"))

            results.append(
                {
                    "sector": sector_name,
                    "company_count": len(company_ids),
                    "median_roe": median(roe_values),
                    "median_pe": median(pe_values),
                    "median_de": median(de_values),
                }
            )

        return {"count": len(results), "sectors": results}

    finally:
        conn.close()


@router.get("/{sector}/companies")
def get_sector_companies(sector: str):
    """Get sector companies."""
    conn = get_connection()

    try:
        sector_rows = conn.execute(
            """
            SELECT
                company_id,
                broad_sector,
                sub_sector,
                index_weight_pct,
                market_cap_category
            FROM sectors
            WHERE LOWER(broad_sector) = LOWER(?)
            """,
            (sector,),
        ).fetchall()

        if not sector_rows:
            raise HTTPException(status_code=404, detail=f"Sector '{sector}' not found")

        ratios = get_latest_ratios(conn)
        companies = get_company_map(conn)

        results = []

        for sector_row in sector_rows:
            company_id = sector_row["company_id"]

            company = companies.get(company_id, {})

            ratio = ratios.get(company_id, {})

            results.append(
                {
                    "company_id": company_id,
                    "company_name": company.get("company_name"),
                    "sector": sector_row["broad_sector"],
                    "sub_sector": sector_row["sub_sector"],
                    "market_cap_category": sector_row["market_cap_category"],
                    "index_weight_pct": sector_row["index_weight_pct"],
                    "roe_pct": ratio.get("return_on_equity_pct"),
                    "roce_pct": ratio.get("return_on_capital_employed_pct"),
                    "debt_to_equity": ratio.get("debt_to_equity"),
                    "interest_coverage": ratio.get("interest_coverage"),
                    "free_cash_flow_cr": ratio.get("free_cash_flow_cr"),
                    "revenue_cagr_5yr": ratio.get("revenue_cagr_5yr"),
                    "pat_cagr_5yr": ratio.get("pat_cagr_5yr"),
                    "eps_cagr_5yr": ratio.get("eps_cagr_5yr"),
                    "net_profit_margin_pct": ratio.get("net_profit_margin_pct"),
                    "operating_profit_margin_pct": ratio.get(
                        "operating_profit_margin_pct"
                    ),
                    "asset_turnover": ratio.get("asset_turnover"),
                    "capex_pct": ratio.get("capex_pct"),
                    "composite_quality_score": ratio.get("composite_quality_score"),
                }
            )

        results.sort(
            key=lambda item: (
                item["roe_pct"] is not None,
                item["roe_pct"] if item["roe_pct"] is not None else -999,
            ),
            reverse=True,
        )

        return {
            "sector": sector_rows[0]["broad_sector"],
            "count": len(results),
            "companies": results,
        }

    finally:
        conn.close()
