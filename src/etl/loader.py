"""
loader.py
----------------------------
ETL - Extract Module

Responsibilities:
1. Load Excel datasets.
2. Handle formatted and standard Excel files.
3. Clean column names.
4. Return a Pandas DataFrame.
"""

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

RAW_DATA = Path(os.getenv("RAW_DATA", "data/raw"))

FORMATTED_FILES = {
    "analysis.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "companies.xlsx",
    "documents.xlsx",
    "profitandloss.xlsx",
    "prosandcons.xlsx",
}


def load_excel(file_name: str, sheet_name=0) -> pd.DataFrame:
    """
    Load an Excel dataset.

    Parameters
    ----------
    file_name : str
        Excel file name (e.g. companies.xlsx)

    sheet_name : int | str, default=0
        Sheet index or sheet name.

    Returns
    -------
    pd.DataFrame
        Cleaned dataframe.
    """

    file_path = RAW_DATA / file_name

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    header = 1 if file_name.lower() in FORMATTED_FILES else 0

    try:
        df = pd.read_excel(
            file_path,
            sheet_name=sheet_name,
            header=header,
            engine="openpyxl",
        )

    except (OSError, ValueError) as e:
      raise ValueError(
        f"Unable to read '{file_name}'. {e}"
    ) from e

    # Clean column names
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.replace("\n", " ", regex=False)
        .str.replace(r"\s+", "_", regex=True)
        .str.lower()
    )
    df = df.map(lambda x: x.strip().replace("\n", " ") if isinstance(x, str) else x)
    return df
