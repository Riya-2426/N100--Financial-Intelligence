import sqlite3
from pathlib import Path

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


DB_PATH = Path("db/nifty100.db")
OUTPUT_PATH = Path("reports/portfolio/portfolio_summary.pdf")


def get_connection():
    return sqlite3.connect(DB_PATH)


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

    sectors = pd.read_sql_query(
        """
        SELECT
            company_id,
            broad_sector,
            sub_sector
        FROM sectors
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

    conn.close()

    return companies, sectors, ratios


def extract_year(value):
    value = str(value)

    match = pd.Series([value]).str.extract(
        r"(\d{4})"
    ).iloc[0, 0]

    if pd.isna(match):
        return None

    return int(match)


def prepare_data():
    companies, sectors, ratios = load_data()

    ratios["year_num"] = ratios["year"].apply(
        extract_year
    )

    ratios = ratios[
        ratios["year_num"].notna()
    ].copy()

    ratios["year_num"] = ratios["year_num"].astype(int)

    data = ratios.merge(
        companies,
        on="company_id",
        how="left"
    )

    data = data.merge(
        sectors,
        on="company_id",
        how="left"
    )

    data["company_name"] = data[
        "company_name"
    ].fillna(data["company_id"])

    return data


def latest_two_years(df):
    df = df.sort_values("year_num")

    if len(df) == 1:
        return df.iloc[-1], None

    return df.iloc[-1], df.iloc[-2]


def trend_arrow(latest, previous):
    if previous is None:
        return "→"

    if pd.isna(latest) or pd.isna(previous):
        return "→"

    if previous == 0:
        return "→"

    change = (
        (latest - previous)
        / abs(previous)
    ) * 100

    if change > 2:
        return "↑"

    if change < -2:
        return "↓"

    return "→"


def format_value(value, suffix=""):
    if pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):.2f}{suffix}"
    except:
        return "N/A"


def build_styles():
    styles = getSampleStyleSheet()

    title = ParagraphStyle(
        "PortfolioTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_LEFT,
        spaceAfter=4
    )

    company = ParagraphStyle(
        "Company",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.white
    )

    subtitle = ParagraphStyle(
        "Subtitle",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#CBD5E1")
    )

    section = ParagraphStyle(
        "Section",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=8,
        spaceAfter=7
    )

    body = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#334155")
    )

    metric = ParagraphStyle(
        "Metric",
        parent=body,
        fontSize=9,
        leading=11
    )

    footer = ParagraphStyle(
        "Footer",
        parent=body,
        fontSize=7,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#64748B")
    )

    return {
        "title": title,
        "company": company,
        "subtitle": subtitle,
        "section": section,
        "body": body,
        "metric": metric,
        "footer": footer
    }


def build_company_page(
    story,
    company_df,
    styles,
    page_number
):
    latest, previous = latest_two_years(
        company_df
    )

    company_id = latest["company_id"]
    company_name = latest["company_name"]

    sector = latest.get(
        "broad_sector",
        "N/A"
    )

    sub_sector = latest.get(
        "sub_sector",
        "N/A"
    )

    latest_year = latest["year_num"]

    header_data = [
        [
            Paragraph(
                f"<b>{company_name}</b>",
                styles["company"]
            )
        ],
        [
            Paragraph(
                f"{company_id} &nbsp; | &nbsp; "
                f"{sector} &nbsp; | &nbsp; "
                f"{sub_sector}",
                styles["subtitle"]
            )
        ]
    ]

    header = Table(
        header_data,
        colWidths=[186 * mm]
    )

    header.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#0F172A")
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                12
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                12
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                8
            )
        ])
    )

    story.append(header)
    story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            f"Latest Financial Snapshot — {latest_year}",
            styles["section"]
        )
    )

    metrics = [
        (
            "Net Profit Margin",
            "net_profit_margin_pct",
            "%",
            True
        ),
        (
            "Operating Profit Margin",
            "operating_profit_margin_pct",
            "%",
            True
        ),
        (
            "ROE",
            "return_on_equity_pct",
            "%",
            True
        ),
        (
            "ROCE",
            "return_on_capital_employed_pct",
            "%",
            True
        ),
        (
            "Debt / Equity",
            "debt_to_equity",
            "x",
            False
        ),
        (
            "Interest Coverage",
            "interest_coverage",
            "x",
            True
        )
    ]

    metric_rows = []

    for i in range(0, len(metrics), 3):
        row = []

        for label, column, suffix, higher_is_better in metrics[i:i + 3]:

            latest_value = latest.get(
                column,
                float("nan")
            )

            previous_value = None

            if previous is not None:
                previous_value = previous.get(
                    column,
                    float("nan")
                )

            arrow = trend_arrow(
                latest_value,
                previous_value
            )

            if not higher_is_better:
                if arrow == "↑":
                    arrow = "↓"
                elif arrow == "↓":
                    arrow = "↑"

            value_text = format_value(
                latest_value,
                suffix
            )

            cell = Paragraph(
                f"<b>{label}</b><br/>"
                f"<font size='15'><b>{value_text}</b></font> "
                f"{arrow}",
                styles["metric"]
            )

            row.append(cell)

        metric_rows.append(row)

    metric_table = Table(
        metric_rows,
        colWidths=[
            61 * mm,
            61 * mm,
            61 * mm
        ],
        rowHeights=25 * mm
    )

    metric_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                colors.HexColor("#F8FAFC")
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#CBD5E1")
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#CBD5E1")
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
                8
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6
            )
        ])
    )

    story.append(metric_table)

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "Growth & Quality Indicators",
            styles["section"]
        )
    )

    growth_metrics = [
        (
            "Revenue CAGR (5Y)",
            "revenue_cagr_5yr",
            "%"
        ),
        (
            "PAT CAGR (5Y)",
            "pat_cagr_5yr",
            "%"
        ),
        (
            "EPS CAGR (5Y)",
            "eps_cagr_5yr",
            "%"
        ),
        (
            "Asset Turnover",
            "asset_turnover",
            "x"
        ),
        (
            "Free Cash Flow",
            "free_cash_flow_cr",
            " Cr"
        ),
        (
            "Quality Score",
            "composite_quality_score",
            ""
        )
    ]

    growth_rows = [
        [
            Paragraph(
                "<b>Metric</b>",
                styles["body"]
            ),
            Paragraph(
                "<b>Value</b>",
                styles["body"]
            ),
            Paragraph(
                "<b>Trend</b>",
                styles["body"]
            )
        ]
    ]

    for label, column, suffix in growth_metrics:

        latest_value = latest.get(
            column,
            float("nan")
        )

        previous_value = None

        if previous is not None:
            previous_value = previous.get(
                column,
                float("nan")
            )

        arrow = trend_arrow(
            latest_value,
            previous_value
        )

        growth_rows.append(
            [
                Paragraph(
                    label,
                    styles["body"]
                ),
                Paragraph(
                    format_value(
                        latest_value,
                        suffix
                    ),
                    styles["body"]
                ),
                Paragraph(
                    arrow,
                    styles["body"]
                )
            ]
        )

    growth_table = Table(
        growth_rows,
        colWidths=[
            80 * mm,
            60 * mm,
            43 * mm
        ],
        repeatRows=1
    )

    growth_table.setStyle(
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
                0.4,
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

    story.append(growth_table)

    story.append(Spacer(1, 14))

    story.append(
        Paragraph(
            "Trend Legend",
            styles["section"]
        )
    )

    story.append(
        Paragraph(
            "↑ Improved by more than 2% &nbsp;&nbsp; "
            "↓ Declined by more than 2% &nbsp;&nbsp; "
            "→ Flat within 2%",
            styles["body"]
        )
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            f"Page {page_number} • N100 Financial Intelligence",
            styles["footer"]
        )
    )


def main():
    print("Loading portfolio data...")

    data = prepare_data()

    companies = sorted(
        data["company_id"]
        .dropna()
        .unique()
    )

    print(
        f"Companies available: {len(companies)}"
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    doc = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm
    )

    styles = build_styles()

    story = []

    for index, company_id in enumerate(
        companies,
        start=1
    ):

        print(
            f"Generating page {index}/{len(companies)}: {company_id}"
        )

        company_df = data[
            data["company_id"] == company_id
        ].copy()

        company_df = company_df.sort_values(
            "year_num"
        )

        build_company_page(
            story,
            company_df,
            styles,
            index
        )

        if index < len(companies):
            story.append(PageBreak())

    doc.build(story)

    print()
    print(
        f"Created: {OUTPUT_PATH}"
    )

    print(
        f"Pages generated: {len(companies)}"
    )


if __name__ == "__main__":
    main()