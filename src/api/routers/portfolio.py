from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])

STATS_FILE = Path("output/portfolio_stats.csv")


@router.get("/stats")
def get_portfolio_stats():
    """Get portfolio stats."""
    if not STATS_FILE.exists():
        raise HTTPException(
            status_code=404, detail="Portfolio statistics file not found"
        )

    try:
        df = pd.read_csv(STATS_FILE)
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500, detail=f"Unable to read portfolio statistics: {exc}"
        )

    required_columns = [
        "metric",
        "p10",
        "p25",
        "p50",
        "p75",
        "p90",
        "mean",
        "std",
        "company_count",
    ]

    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Portfolio statistics file has missing columns",
                "missing_columns": missing_columns,
            },
        )

    df = df[required_columns].copy()

    records = []

    for _, row in df.iterrows():
        record = {
            "metric": row["metric"],
            "p10": None if pd.isna(row["p10"]) else float(row["p10"]),
            "p25": None if pd.isna(row["p25"]) else float(row["p25"]),
            "p50": None if pd.isna(row["p50"]) else float(row["p50"]),
            "p75": None if pd.isna(row["p75"]) else float(row["p75"]),
            "p90": None if pd.isna(row["p90"]) else float(row["p90"]),
            "mean": None if pd.isna(row["mean"]) else float(row["mean"]),
            "std": None if pd.isna(row["std"]) else float(row["std"]),
            "company_count": (
                None if pd.isna(row["company_count"]) else int(row["company_count"])
            ),
        }

        records.append(record)

    return {"status": "success", "count": len(records), "metrics": records}
