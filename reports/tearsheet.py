import sqlite3
from pathlib import Path

import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Image
)


DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("reports/tearsheets")
CHART_DIR = Path("reports/charts")

PAGE_WIDTH, PAGE_HEIGHT = A4

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
GREEN = colors.HexColor("#16A34A")
RED = colors.HexColor("#DC2626")
LIGHT_BLUE = colors.HexColor("#EFF6FF")
LIGHT_GREEN = colors.HexColor("#F0FDF4")
LIGHT_RED = colors.HexColor("#FEF2F2")
MID_GRAY = colors.HexColor("#64748B")
DARK = colors.HexColor("#1E293B")
WHITE = colors.white


def get_connection():
    return sqlite3.connect(DATABASE_PATH)


def load_data(company_id):
    conn = get_connection()

    company = pd.read_sql_query(
        """
        SELECT *
        FROM companies
        WHERE id = ?
        """,
        conn,
        params=[company_id]
    )

    pl = pd.read_sql_query(
        """
        SELECT *
        FROM profitandloss
        WHERE company_id = ?
        ORDER BY year
        """,
        conn,
        params=[company_id]
    )

    bs = pd.read_sql_query(
        """
        SELECT *
        FROM balancesheet
        WHERE company_id = ?
        ORDER BY year
        """,
        conn,
        params=[company_id]
    )

    cf = pd.read_sql_query(
        """
        SELECT *
        FROM cashflow
        WHERE company_id = ?
        ORDER BY year
        """,
        conn,
        params=[company_id]
    )

    ratios = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        WHERE company_id = ?
        ORDER BY year
        """,
        conn,
        params=[company_id]
    )

    conn.close()

    return company, pl, bs, cf, ratios


def load_sector(company_id):
    conn = get_connection()

    tables = pd.read_sql_query(
        """
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        """,
        conn
    )

    sector = "Unknown"

    if "sectors" in tables["name"].tolist():
        df = pd.read_sql_query(
            """
            SELECT *
            FROM sectors
            WHERE company_id = ?
            """,
            conn,
            params=[company_id]
        )

        if not df.empty:
            for column in ["sector", "sector_name"]:
                if column in df.columns:
                    sector = str(df.iloc[-1][column])
                    break

    conn.close()

    return sector


def load_pros_cons(company_id):
    file = Path("output/pros_cons_generated.csv")

    if not file.exists():
        return [], []

    df = pd.read_csv(file)

    df = df[
        df["company_id"].astype(str) == str(company_id)
    ].copy()

    if df.empty:
        return [], []

    pros = df[
        df["type"].astype(str).str.lower() == "pro"
    ].sort_values(
        "confidence_pct",
        ascending=False
    )

    cons = df[
        df["type"].astype(str).str.lower() == "con"
    ].sort_values(
        "confidence_pct",
        ascending=False
    )

    return (
        pros["text"].head(5).tolist(),
        cons["text"].head(5).tolist()
    )


def load_capital_allocation(company_id):
    file = Path("output/capital_allocation.csv")

    if not file.exists():
        return "Unknown"

    df = pd.read_csv(file)

    df = df[
        df["company_id"].astype(str) == str(company_id)
    ].copy()

    if df.empty:
        return "Unknown"

    df["year_num"] = pd.to_numeric(
        df["year"]
        .astype(str)
        .str.extract(r"(\d{4})")[0],
        errors="coerce"
    )

    historical = df[
        df["year_num"].notna()
    ].copy()

    if historical.empty:
        return "Unknown"

    latest = (
        historical
        .sort_values("year_num")
        .iloc[-1]
    )

    return str(latest["pattern_label"])


def numeric(series):
    return pd.to_numeric(
        series,
        errors="coerce"
    )


def format_number(value):
    if pd.isna(value):
        return "N/A"

    value = float(value)

    if abs(value) >= 100000:
        return f"{value / 100000:.1f}L Cr"

    if abs(value) >= 1000:
        return f"{value / 1000:.1f}K Cr"

    return f"{value:,.1f}"


def format_percent(value):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):.1f}%"


def format_multiple(value):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):.2f}x"


def create_revenue_profit_chart(pl, company_id):
    df = pl.copy()

    if df.empty:
        return None

    df["year_num"] = pd.to_numeric(
        df["year"]
        .astype(str)
        .str.extract(r"(\d{4})")[0],
        errors="coerce"
    )

    df["sales"] = numeric(df["sales"])
    df["net_profit"] = numeric(df["net_profit"])

    df = df[
        df["year_num"].notna()
    ].sort_values(
        "year_num"
    ).tail(10)

    if df.empty:
        return None

    x = np.arange(len(df))
    width = 0.38

    fig, ax = plt.subplots(
        figsize=(10, 3.2)
    )

    ax.bar(
        x - width / 2,
        df["sales"].fillna(0),
        width,
        label="Revenue"
    )

    ax.bar(
        x + width / 2,
        df["net_profit"].fillna(0),
        width,
        label="Net Profit"
    )

    ax.set_xticks(x)
    ax.set_xticklabels(
        df["year_num"].astype(int)
    )

    ax.set_ylabel("₹ Crore")
    ax.set_title(
        "10-Year Revenue & Net Profit",
        loc="left",
        fontsize=12,
        fontweight="bold"
    )

    ax.legend(
        frameon=False,
        loc="upper left"
    )

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.spines[
        ["top", "right"]
    ].set_visible(False)

    fig.tight_layout()

    path = (
        CHART_DIR /
        f"{company_id}_revenue_profit.png"
    )

    fig.savefig(
        path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    return path


def create_roe_roce_chart(ratios, company_id):
    df = ratios.copy()

    if df.empty:
        return None

    df["year_num"] = pd.to_numeric(
        df["year"]
        .astype(str)
        .str.extract(r"(\d{4})")[0],
        errors="coerce"
    )

    df["roe"] = numeric(
        df["return_on_equity_pct"]
    )

    df["roce"] = numeric(
        df["return_on_capital_employed_pct"]
    )

    df = df[
        df["year_num"].notna()
    ].sort_values(
        "year_num"
    ).tail(10)

    if df.empty:
        return None

    fig, ax = plt.subplots(
        figsize=(10, 3.0)
    )

    ax.plot(
        df["year_num"],
        df["roe"],
        marker="o",
        linewidth=2,
        label="ROE"
    )

    ax.plot(
        df["year_num"],
        df["roce"],
        marker="o",
        linewidth=2,
        label="ROCE"
    )

    ax.set_ylabel("Percentage")

    ax.set_title(
        "ROE & ROCE Trend",
        loc="left",
        fontsize=12,
        fontweight="bold"
    )

    ax.legend(
        frameon=False
    )

    ax.grid(
        alpha=0.2
    )

    ax.spines[
        ["top", "right"]
    ].set_visible(False)

    fig.tight_layout()

    path = (
        CHART_DIR /
        f"{company_id}_roe_roce.png"
    )

    fig.savefig(
        path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    return path


def create_balance_sheet_chart(bs, company_id):
    df = bs.copy()

    if df.empty:
        return None

    df["year_num"] = pd.to_numeric(
        df["year"]
        .astype(str)
        .str.extract(r"(\d{4})")[0],
        errors="coerce"
    )

    columns = [
        "reserves",
        "borrowings",
        "other_liabilities"
    ]

    for column in columns:
        if column in df.columns:
            df[column] = numeric(
                df[column]
            )
        else:
            df[column] = 0

    df = df[
        df["year_num"].notna()
    ].sort_values(
        "year_num"
    ).tail(10)

    if df.empty:
        return None

    fig, ax = plt.subplots(
        figsize=(10, 3.2)
    )

    reserves = df["reserves"].fillna(0)
    borrowings = df["borrowings"].fillna(0)
    other = df["other_liabilities"].fillna(0)

    ax.bar(
        df["year_num"],
        reserves,
        label="Equity / Reserves"
    )

    ax.bar(
        df["year_num"],
        borrowings,
        bottom=reserves,
        label="Borrowings"
    )

    ax.bar(
        df["year_num"],
        other,
        bottom=reserves + borrowings,
        label="Other Liabilities"
    )

    ax.set_title(
        "Balance Sheet Composition",
        loc="left",
        fontsize=12,
        fontweight="bold"
    )

    ax.set_ylabel("₹ Crore")

    ax.legend(
        frameon=False,
        fontsize=8
    )

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.spines[
        ["top", "right"]
    ].set_visible(False)

    fig.tight_layout()

    path = (
        CHART_DIR /
        f"{company_id}_balance_sheet.png"
    )

    fig.savefig(
        path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    return path


def create_cashflow_chart(cf, company_id):
    if cf.empty:
        return None

    df = cf.copy()

    df["cfo"] = numeric(
        df["operating_activity"]
    )

    df["cfi"] = numeric(
        df["investing_activity"]
    )

    df["cff"] = numeric(
        df["financing_activity"]
    )

    df["net"] = numeric(
        df["net_cash_flow"]
    )

    df = df.dropna(
        subset=["cfo"]
    )

    if df.empty:
        return None

    latest = df.iloc[-1]

    labels = [
        "CFO",
        "CFI",
        "CFF",
        "Net Cash Flow"
    ]

    values = [
        latest["cfo"],
        latest["cfi"],
        latest["cff"],
        latest["net"]
    ]

    fig, ax = plt.subplots(
        figsize=(8, 2.8)
    )

    ax.bar(
        labels,
        values
    )

    ax.axhline(
        0,
        linewidth=0.8
    )

    ax.set_title(
        "Latest-Year Cash Flow",
        loc="left",
        fontsize=12,
        fontweight="bold"
    )

    ax.set_ylabel("₹ Crore")

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.spines[
        ["top", "right"]
    ].set_visible(False)

    fig.tight_layout()

    path = (
        CHART_DIR /
        f"{company_id}_cashflow.png"
    )

    fig.savefig(
        path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    return path


def build_pdf(company_id):
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    CHART_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    (
        company,
        pl,
        bs,
        cf,
        ratios
    ) = load_data(company_id)

    if company.empty:
        raise ValueError(
            f"Company not found: {company_id}"
        )

    sector = load_sector(
        company_id
    )

    pros, cons = load_pros_cons(
        company_id
    )

    capital_pattern = (
        load_capital_allocation(
            company_id
        )
    )

    company_name = str(
        company.iloc[0].get(
            "company_name",
            company_id
        )
    )

    ticker = company_id

    revenue_chart = (
        create_revenue_profit_chart(
            pl,
            company_id
        )
    )

    roe_chart = (
        create_roe_roce_chart(
            ratios,
            company_id
        )
    )

    balance_chart = (
        create_balance_sheet_chart(
            bs,
            company_id
        )
    )

    cashflow_chart = (
        create_cashflow_chart(
            cf,
            company_id
        )
    )

    latest_pl = (
        pl.iloc[-1]
        if not pl.empty
        else pd.Series()
    )

    latest_ratios = (
        ratios.iloc[-1]
        if not ratios.empty
        else pd.Series()
    )

    kpis = [
        (
            "Revenue",
            format_number(
                latest_pl.get(
                    "sales",
                    np.nan
                )
            )
        ),
        (
            "Net Profit",
            format_number(
                latest_pl.get(
                    "net_profit",
                    np.nan
                )
            )
        ),
        (
            "ROE",
            format_percent(
                latest_ratios.get(
                    "return_on_equity_pct",
                    np.nan
                )
            )
        ),
        (
            "ROCE",
            format_percent(
                latest_ratios.get(
                    "return_on_capital_employed_pct",
                    np.nan
                )
            )
        ),
        (
            "Debt / Equity",
            format_multiple(
                latest_ratios.get(
                    "debt_to_equity",
                    np.nan
                )
            )
        ),
        (
            "FCF",
            format_number(
                latest_ratios.get(
                    "free_cash_flow_cr",
                    np.nan
                )
            )
        )
    ]

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=23,
        textColor=WHITE,
        alignment=TA_LEFT,
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        "SubtitleCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#CBD5E1")
    )

    section_style = ParagraphStyle(
        "SectionCustom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=NAVY,
        spaceBefore=5,
        spaceAfter=6
    )

    card_title_style = ParagraphStyle(
        "CardTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=MID_GRAY
    )

    card_value_style = ParagraphStyle(
        "CardValue",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=NAVY,
        leading=18
    )

    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=DARK
    )

    bullet_style = ParagraphStyle(
        "BulletCustom",
        parent=body_style,
        leftIndent=10,
        firstLineIndent=-7,
        spaceAfter=4
    )

    small_style = ParagraphStyle(
        "Small",
        parent=body_style,
        fontSize=7.5,
        leading=9.5
    )

    doc_path = (
        OUTPUT_DIR /
        f"{company_id}_tearsheet.pdf"
    )

    doc = SimpleDocTemplate(
        str(doc_path),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=12 * mm
    )

    story = []

    header = Table(
        [[
            Paragraph(
                company_name,
                title_style
            ),
            Paragraph(
                f"{ticker}  |  {sector}",
                subtitle_style
            )
        ]],
        colWidths=[
            110 * mm,
            60 * mm
        ]
    )

    header.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                NAVY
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
                10
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                10
            )
        ])
    )

    story.append(header)
    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "Key Financial Indicators",
            section_style
        )
    )

    kpi_rows = []

    for i in range(0, 6, 3):
        row = []

        for title, value in kpis[i:i + 3]:
            cell = [
                Paragraph(
                    title,
                    card_title_style
                ),
                Spacer(1, 3),
                Paragraph(
                    value,
                    card_value_style
                )
            ]

            row.append(cell)

        kpi_rows.append(row)

    kpi_table = Table(
        kpi_rows,
        colWidths=[
            56 * mm,
            56 * mm,
            56 * mm
        ],
        rowHeights=[
            22 * mm,
            22 * mm
        ]
    )

    kpi_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                LIGHT_BLUE
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#DBEAFE")
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#DBEAFE")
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
                10
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                10
            )
        ])
    )

    story.append(kpi_table)
    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "Historical Performance",
            section_style
        )
    )

    if revenue_chart:
        story.append(
            Image(
                str(revenue_chart),
                width=175 * mm,
                height=55 * mm
            )
        )

    story.append(Spacer(1, 4))

    if roe_chart:
        story.append(
            Image(
                str(roe_chart),
                width=175 * mm,
                height=52 * mm
            )
        )

    story.append(PageBreak())

    story.append(
        Paragraph(
            "Balance Sheet & Cash Flow Intelligence",
            section_style
        )
    )

    if balance_chart:
        story.append(
            Image(
                str(balance_chart),
                width=175 * mm,
                height=53 * mm
            )
        )

    story.append(Spacer(1, 5))

    if cashflow_chart:
        story.append(
            Image(
                str(cashflow_chart),
                width=150 * mm,
                height=48 * mm
            )
        )

    story.append(Spacer(1, 6))

    pros_data = []

    if pros:
        for item in pros:
            pros_data.append(
                Paragraph(
                    f"• {item}",
                    bullet_style
                )
            )
    else:
        pros_data.append(
            Paragraph(
                "• No significant positive signals detected.",
                bullet_style
            )
        )

    cons_data = []

    if cons:
        for item in cons:
            cons_data.append(
                Paragraph(
                    f"• {item}",
                    bullet_style
                )
            )
    else:
        cons_data.append(
            Paragraph(
                "• No significant risk signals detected.",
                bullet_style
            )
        )

    pros_header_style = ParagraphStyle(
        "ProsHeader",
        parent=section_style,
        textColor=GREEN
    )

    cons_header_style = ParagraphStyle(
        "ConsHeader",
        parent=section_style,
        textColor=RED
    )

    pros_table = Table(
        [[
            Paragraph(
                "PROS",
                pros_header_style
            )
        ], [
            pros_data
        ]],
        colWidths=[
            85 * mm
        ]
    )

    pros_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                LIGHT_GREEN
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#BBF7D0")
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
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            )
        ])
    )

    cons_table = Table(
        [[
            Paragraph(
                "CONS",
                cons_header_style
            )
        ], [
            cons_data
        ]],
        colWidths=[
            85 * mm
        ]
    )

    cons_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                LIGHT_RED
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#FECACA")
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
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            )
        ])
    )

    pros_cons_table = Table(
        [[
            pros_table,
            cons_table
        ]],
        colWidths=[
            87 * mm,
            87 * mm
        ]
    )

    pros_cons_table.setStyle(
        TableStyle([
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                0
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                4
            )
        ])
    )

    story.append(
        pros_cons_table
    )

    story.append(Spacer(1, 8))

    badge_title_style = ParagraphStyle(
        "BadgeTitle",
        parent=small_style,
        textColor=WHITE,
        fontName="Helvetica-Bold"
    )

    badge_value_style = ParagraphStyle(
        "BadgeValue",
        parent=body_style,
        textColor=WHITE,
        fontName="Helvetica-Bold",
        alignment=TA_CENTER
    )

    badge = Table(
        [[
            Paragraph(
                "CAPITAL ALLOCATION",
                badge_title_style
            ),
            Paragraph(
                capital_pattern,
                badge_value_style
            )
        ]],
        colWidths=[
            70 * mm,
            105 * mm
        ]
    )

    badge.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, -1),
                BLUE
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
                10
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                10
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

    story.append(badge)

    story.append(
        Spacer(1, 7)
    )

    footer_style = ParagraphStyle(
        "Footer",
        parent=small_style,
        alignment=TA_CENTER,
        textColor=MID_GRAY
    )

    story.append(
        Paragraph(
            "N100 Financial Intelligence • Generated from financial analytics database",
            footer_style
        )
    )

    doc.build(story)

    return doc_path


def main():
    test_companies = [
        "TCS",
        "HDFCBANK",
        "RELIANCE",
        "SUNPHARMA",
        "TATASTEEL"
    ]

    for company_id in test_companies:
        print(f"Generating tearsheet for {company_id}...")

        try:
            path = build_pdf(company_id)
            print(f"Created: {path}")
        except Exception as e:
            print(f"Failed: {company_id} -> {e}")

    print("\n5-company tearsheet testing completed.")


if __name__ == "__main__":
    main()