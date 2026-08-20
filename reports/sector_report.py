import sqlite3
from pathlib import Path
import re
import numpy as np
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("reports/sector")


def get_connection():
    return sqlite3.connect(DATABASE_PATH)


def load_data():
    conn = get_connection()

    companies = pd.read_sql_query(
        """
        SELECT
            id AS company_id,
            company_name
        FROM companies
        """,
        conn
    )

    ratios = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        """,
        conn
    )

    sectors = pd.read_sql_query(
        """
        SELECT
            company_id,
            broad_sector,
            sub_sector,
            index_weight_pct,
            market_cap_category
        FROM sectors
        """,
        conn
    )

    conn.close()

    return companies, ratios, sectors


def prepare_data():
    companies, ratios, sectors = load_data()

    ratios["year_num"] = pd.to_numeric(
        ratios["year"]
        .astype(str)
        .str.extract(r"(\d{4})")[0],
        errors="coerce"
    )

    ratios = ratios[
        ratios["year_num"].notna()
    ].copy()

    latest = (
        ratios
        .sort_values(["company_id", "year_num"])
        .groupby("company_id")
        .tail(1)
        .copy()
    )

    sectors = sectors[
        [
            "company_id",
            "broad_sector",
            "sub_sector",
            "index_weight_pct",
            "market_cap_category"
        ]
    ].copy()

    sectors = sectors.rename(
        columns={
            "broad_sector": "sector"
        }
    )

    data = latest.merge(
        companies,
        on="company_id",
        how="left"
    )

    data = data.merge(
        sectors,
        on="company_id",
        how="left"
    )

    data = data[
        data["sector"].notna()
    ].copy()

    utility_mask = (
        (data["sector"] == "Energy") &
        (data["sub_sector"] == "Power & Utilities")
    )

    data.loc[
        utility_mask,
        "sector"
    ] = "Utilities"

    data = data[
        data["sector"].notna()
    ].copy()

    return data


def safe_filename(text):
    text = str(text)

    text = re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        text
    )

    return text.strip("_").lower()


def fmt(value, suffix=""):
    if pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):.2f}{suffix}"
    except:
        return "N/A"


def create_pdf(sector, df):
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (
        OUTPUT_DIR /
        f"{safe_filename(sector)}_report.pdf"
    )

    doc = SimpleDocTemplate(
        str(filename),
        pagesize=A4,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "SectorTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=8
    )

    heading_style = ParagraphStyle(
        "Heading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=8,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#334155")
    )

    table_style = ParagraphStyle(
        "Table",
        parent=body_style,
        fontSize=7,
        leading=8.5
    )

    story = []

    story.append(
        Paragraph(
            f"{sector} Sector Report",
            title_style
        )
    )

    story.append(
        Paragraph(
            f"Companies analysed: {len(df)}",
            body_style
        )
    )

    story.append(
        Spacer(1, 8)
    )

    story.append(
        Paragraph(
            "Sector Median KPIs",
            heading_style
        )
    )

    metrics = [
        (
            "Net Profit Margin",
            "net_profit_margin_pct",
            "%"
        ),
        (
            "Operating Profit Margin",
            "operating_profit_margin_pct",
            "%"
        ),
        (
            "ROE",
            "return_on_equity_pct",
            "%"
        ),
        (
            "ROCE",
            "return_on_capital_employed_pct",
            "%"
        ),
        (
            "Debt / Equity",
            "debt_to_equity",
            "x"
        ),
        (
            "Interest Coverage",
            "interest_coverage",
            "x"
        ),
        (
            "Asset Turnover",
            "asset_turnover",
            "x"
        ),
        (
            "Composite Quality Score",
            "composite_quality_score",
            ""
        )
    ]

    median_rows = [
        [
            Paragraph(
                "<b>Metric</b>",
                table_style
            ),
            Paragraph(
                "<b>Sector Median</b>",
                table_style
            )
        ]
    ]

    for label, column, suffix in metrics:

        if column not in df.columns:
            value = "N/A"
        else:
            values = pd.to_numeric(
                df[column],
                errors="coerce"
            )

            value = fmt(
                values.median(),
                suffix
            )

        median_rows.append(
            [
                Paragraph(
                    label,
                    table_style
                ),
                Paragraph(
                    value,
                    table_style
                )
            ]
        )

    median_table = Table(
        median_rows,
        colWidths=[
            100 * mm,
            70 * mm
        ]
    )

    median_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#0F172A")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#CBD5E1")
            ),
            (
                "BACKGROUND",
                (0, 1),
                (-1, -1),
                colors.HexColor("#F8FAFC")
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5
            )
        ])
    )

    story.append(
        median_table
    )

    story.append(
        Spacer(1, 12)
    )

    story.append(
        Paragraph(
            "Company-Level Metrics",
            heading_style
        )
    )

    headers = [
        "Company",
        "NPM",
        "OPM",
        "ROE",
        "ROCE",
        "D/E",
        "ICR",
        "Quality"
    ]

    company_rows = [
        [
            Paragraph(
                f"<b>{h}</b>",
                table_style
            )
            for h in headers
        ]
    ]

    for _, row in df.sort_values(
        "company_id"
    ).iterrows():

        company_rows.append(
            [
                Paragraph(
                    str(row["company_id"]),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "net_profit_margin_pct",
                            np.nan
                        ),
                        "%"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "operating_profit_margin_pct",
                            np.nan
                        ),
                        "%"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "return_on_equity_pct",
                            np.nan
                        ),
                        "%"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "return_on_capital_employed_pct",
                            np.nan
                        ),
                        "%"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "debt_to_equity",
                            np.nan
                        ),
                        "x"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "interest_coverage",
                            np.nan
                        ),
                        "x"
                    ),
                    table_style
                ),
                Paragraph(
                    fmt(
                        row.get(
                            "composite_quality_score",
                            np.nan
                        )
                    ),
                    table_style
                )
            ]
        )

    company_table = Table(
        company_rows,
        repeatRows=1,
        colWidths=[
            35 * mm,
            17 * mm,
            17 * mm,
            17 * mm,
            17 * mm,
            17 * mm,
            17 * mm,
            20 * mm
        ]
    )

    company_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#2563EB")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#CBD5E1")
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#F8FAFC")
                ]
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                4
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                4
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                4
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                4
            )
        ])
    )

    story.append(
        company_table
    )

    story.append(
        Spacer(1, 8)
    )

    story.append(
        Paragraph(
            "N100 Financial Intelligence • Sector Analytics",
            ParagraphStyle(
                "Footer",
                parent=body_style,
                alignment=TA_CENTER,
                textColor=colors.HexColor("#64748B")
            )
        )
    )

    doc.build(story)

    return filename


def main():
    print("Loading sector data...")

    data = prepare_data()

    print(
        f"Companies loaded: {data.company_id.nunique()}"
    )

    data = data[
        data["sector"].notna()
    ].copy()

    sectors = (
    data["sector"]
    .astype(str)
    .str.strip()
    .replace("", np.nan)
    .dropna()
    .unique()
)
    print(
        f"Sectors found: {len(sectors)}"
    )

    generated = []

    for sector in sorted(sectors):

        sector_df = data[
            data["sector"] == sector
        ].copy()

        print(
            f"Generating report: {sector}"
        )

        try:

            path = create_pdf(
                sector,
                sector_df
            )

            generated.append(path)

            print(
                f"Created: {path}"
            )

        except Exception as e:

            print(
                f"Failed: {sector} -> {e}"
            )

    print(
        "\nSector report generation completed."
    )

    print(
        f"Reports generated: {len(generated)}"
    )


if __name__ == "__main__":
    main()