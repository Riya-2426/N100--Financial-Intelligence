import math
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/peers", tags=["Peers"])

DB_PATH = Path("db/nifty100.db")


def get_connection():
    """Get connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def percentile_rank(values, value):
    """Percentile rank."""
    clean_values = [
        float(v)
        for v in values
        if v is not None and not (isinstance(v, float) and math.isnan(v))
    ]

    if value is None or not clean_values:
        return None

    value = float(value)

    less_equal = sum(1 for v in clean_values if v <= value)

    return (
        round(((less_equal - 1) / (len(clean_values) - 1)) * 100, 2)
        if len(clean_values) > 1
        else 100.0
    )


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


def get_company_names(conn):
    """Get company names."""
    rows = conn.execute("""
        SELECT id, company_name
        FROM companies
        """).fetchall()

    return {row["id"]: row["company_name"] for row in rows}


@router.get("/{group_name}")
def get_peer_group(group_name: str):
    """Get peer group."""
    conn = get_connection()

    try:
        peer_rows = conn.execute(
            """
            SELECT
                peer_group_name,
                company_id,
                is_benchmark
            FROM peer_groups
            WHERE LOWER(peer_group_name) = LOWER(?)
            """,
            (group_name,),
        ).fetchall()

        if not peer_rows:
            raise HTTPException(
                status_code=404, detail=f"Peer group '{group_name}' not found"
            )

        ratios = get_latest_ratios(conn)
        company_names = get_company_names(conn)

        metrics = {
            "roe_pct": "return_on_equity_pct",
            "roce_pct": "return_on_capital_employed_pct",
            "debt_to_equity": "debt_to_equity",
            "interest_coverage": "interest_coverage",
            "revenue_cagr_5yr": "revenue_cagr_5yr",
            "pat_cagr_5yr": "pat_cagr_5yr",
            "eps_cagr_5yr": "eps_cagr_5yr",
            "free_cash_flow_cr": "free_cash_flow_cr",
            "operating_profit_margin_pct": "operating_profit_margin_pct",
            "net_profit_margin_pct": "net_profit_margin_pct",
        }

        peer_data = []

        for row in peer_rows:
            company_id = row["company_id"]
            ratio = ratios.get(company_id, {})

            peer_data.append(
                {
                    "company_id": company_id,
                    "company_name": company_names.get(company_id),
                    "is_benchmark": bool(row["is_benchmark"]),
                    **{
                        output_name: ratio.get(database_name)
                        for output_name, database_name in metrics.items()
                    },
                }
            )

        percentile_values = {}

        for metric_name in metrics:
            values = [company[metric_name] for company in peer_data]

            percentile_values[metric_name] = values

        companies = []

        for company in peer_data:
            percentile_data = {}

            for metric_name in metrics:
                percentile_data[metric_name] = percentile_rank(
                    percentile_values[metric_name], company[metric_name]
                )

            companies.append({**company, "percentile_rank": percentile_data})

        benchmark = next(
            (company for company in companies if company["is_benchmark"]), None
        )

        return {
            "peer_group": peer_rows[0]["peer_group_name"],
            "company_count": len(companies),
            "benchmark_company": (benchmark["company_id"] if benchmark else None),
            "companies": companies,
        }

    finally:
        conn.close()
