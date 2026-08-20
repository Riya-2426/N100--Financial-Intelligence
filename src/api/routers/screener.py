import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/screener", tags=["Screener"])

DB_PATH = Path("db/nifty100.db")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_latest_ratios(conn):
    """Get latest ratios."""
    query = """
        SELECT fr.*
        FROM financial_ratios fr
        INNER JOIN (
            SELECT company_id, MAX(CAST(year AS INTEGER)) AS latest_year
            FROM financial_ratios
            WHERE year GLOB '[0-9]*'
            GROUP BY company_id
        ) latest
        ON fr.company_id = latest.company_id
        AND CAST(fr.year AS INTEGER) = latest.latest_year
    """

    return conn.execute(query).fetchall()


@router.get("")
def screener(
    min_roe: float | None = None,
    max_de: float | None = None,
    min_fcf: float | None = None,
    sector: str | None = None,
    min_rev_cagr_5yr: float | None = None,
    min_pat_cagr_5yr: float | None = None,
    max_pe: float | None = None,
):
    """Screener."""
    numeric_params = {
        "min_roe": min_roe,
        "max_de": max_de,
        "min_fcf": min_fcf,
        "min_rev_cagr_5yr": min_rev_cagr_5yr,
        "min_pat_cagr_5yr": min_pat_cagr_5yr,
        "max_pe": max_pe,
    }

    for name, value in numeric_params.items():
        if value is not None:
            if (
                name in ["min_roe", "min_rev_cagr_5yr", "min_pat_cagr_5yr"]
                and value < -100
            ):
                raise HTTPException(status_code=400, detail=f"Invalid value for {name}")

            if name in ["max_de", "max_pe"] and value < 0:
                raise HTTPException(status_code=400, detail=f"Invalid value for {name}")

    conn = get_connection()

    try:
        rows = get_latest_ratios(conn)

        companies = {row["id"]: dict(row) for row in conn.execute("""
                SELECT
                    id,
                    company_name,
                    roe_percentage,
                    roce_percentage
                FROM companies
                """).fetchall()}

        sectors = {}

        for row in conn.execute("""
            SELECT
                company_id,
                broad_sector,
                sub_sector
            FROM sectors
            """).fetchall():
            if row["company_id"] not in sectors:
                sectors[row["company_id"]] = dict(row)

        valuations = {}

        valuation_rows = conn.execute("""
            SELECT *
            FROM market_cap
            ORDER BY year
            """).fetchall()

        for row in valuation_rows:
            company_id = row["company_id"]

            if company_id not in valuations:
                valuations[company_id] = dict(row)
            else:
                old_year = str(valuations[company_id].get("year", ""))
                new_year = str(row["year"])

                if new_year > old_year:
                    valuations[company_id] = dict(row)

        results = []

        for row in rows:
            company_id = row["company_id"]

            if company_id not in companies:
                continue

            company = companies[company_id]
            sector_data = sectors.get(company_id, {})
            valuation = valuations.get(company_id, {})

            roe = row["return_on_equity_pct"]
            de = row["debt_to_equity"]
            fcf = row["free_cash_flow_cr"]
            revenue_cagr = row["revenue_cagr_5yr"]
            pat_cagr = row["pat_cagr_5yr"]

            pe = valuation.get("pe_ratio")

            if min_roe is not None and (roe is None or roe < min_roe):
                continue

            if max_de is not None and (de is None or de > max_de):
                continue

            if min_fcf is not None and (fcf is None or fcf < min_fcf):
                continue

            if sector is not None:
                broad_sector = sector_data.get("broad_sector")
                sub_sector = sector_data.get("sub_sector")

                if not (
                    broad_sector
                    and broad_sector.lower() == sector.lower()
                    or sub_sector
                    and sub_sector.lower() == sector.lower()
                ):
                    continue

            if min_rev_cagr_5yr is not None and (
               revenue_cagr is None or revenue_cagr < min_rev_cagr_5yr
            ):
             continue

            if min_pat_cagr_5yr is not None and (
               pat_cagr is None or pat_cagr < min_pat_cagr_5yr
            ):
             continue

            if max_pe is not None and (pe is None or pe > max_pe):
                continue

            result = {
                "company_id": company_id,
                "company_name": company["company_name"],
                "sector": sector_data.get("broad_sector"),
                "sub_sector": sector_data.get("sub_sector"),
                "roe_pct": roe,
                "roce_pct": row["return_on_capital_employed_pct"],
                "debt_to_equity": de,
                "interest_coverage": row["interest_coverage"],
                "free_cash_flow_cr": fcf,
                "revenue_cagr_5yr": revenue_cagr,
                "pat_cagr_5yr": pat_cagr,
                "eps_cagr_5yr": row["eps_cagr_5yr"],
                "net_profit_margin_pct": row["net_profit_margin_pct"],
                "operating_profit_margin_pct": row["operating_profit_margin_pct"],
                "pe_ratio": pe,
                "pb_ratio": valuation.get("pb_ratio"),
                "ev_ebitda": valuation.get("ev_ebitda"),
                "dividend_yield_pct": valuation.get("dividend_yield_pct"),
            }

            results.append(result)

        results.sort(
            key=lambda x: (
                x["roe_pct"] is not None,
                x["roe_pct"] if x["roe_pct"] is not None else -999,
            ),
            reverse=True,
        )

        return {
            "count": len(results),
            "filters": {
                "min_roe": min_roe,
                "max_de": max_de,
                "min_fcf": min_fcf,
                "sector": sector,
                "min_rev_cagr_5yr": min_rev_cagr_5yr,
                "min_pat_cagr_5yr": min_pat_cagr_5yr,
                "max_pe": max_pe,
            },
            "companies": results,
        }

    finally:
        conn.close()
