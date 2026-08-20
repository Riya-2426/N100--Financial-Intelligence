import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE = BASE_DIR / "db" / "nifty100.db"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "peer_comparison.xlsx"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


METRICS = {
    "ROE": "return_on_equity_pct",
    "ROCE": "return_on_capital_employed_pct",
    "NPM": "net_profit_margin_pct",
    "D/E": "debt_to_equity",
    "FCF": "free_cash_flow_cr",
    "PAT CAGR 5yr": "pat_cagr_5yr",
    "Revenue CAGR 5yr": "revenue_cagr_5yr",
    "EPS CAGR 5yr": "eps_cagr_5yr",
    "Interest Coverage": "interest_coverage",
    "Asset Turnover": "asset_turnover",
}


PERCENTILE_METRICS = {
    "ROE": "ROE",
    "ROCE": "ROCE",
    "NPM": "Net Profit Margin",
    "D/E": "D/E",
    "FCF": "FCF",
    "PAT CAGR 5yr": "PAT CAGR 5yr",
    "Revenue CAGR 5yr": "Revenue CAGR 5yr",
    "EPS CAGR 5yr": "EPS CAGR 5yr",
    "Interest Coverage": "Interest Coverage",
    "Asset Turnover": "Asset Turnover",
}


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE)


def load_peer_percentiles():
    """Load peer percentiles."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT
            company_id,
            peer_group_name,
            metric,
            value,
            percentile_rank,
            year
        FROM peer_percentiles
        """,
        conn,
    )

    conn.close()

    return df


def load_financial_ratios():
    """Load financial ratios."""
    conn = get_connection()

    df = pd.read_sql_query("SELECT * FROM financial_ratios", conn)

    conn.close()

    return df


def load_companies():
    """Load companies."""
    conn = get_connection()

    df = pd.read_sql_query(
        """
        SELECT
            id AS company_id,
            company_name
        FROM companies
        """,
        conn,
    )

    conn.close()

    return df


def year_sort_key(value):
    """Year sort key."""
    value = str(value).strip()

    if value.upper() == "TTM":
        return 999999

    digits = "".join(ch for ch in value if ch.isdigit())

    if len(digits) >= 4:
        try:
            return int(digits[-4:])
        except ValueError:
            pass

    return 0


def get_latest_non_null_data(df):
    """Get latest non null data."""
    result = []

    for company_id, group in df.groupby("company_id"):

        group = group.copy()
        group["_year_sort"] = group["year"].apply(year_sort_key)

        for metric_column in METRICS.values():

            valid = group[group[metric_column].notna()].copy()

            if valid.empty:
                continue

            valid = valid.sort_values("_year_sort")

            latest_row = valid.iloc[-1]

            result.append(
                {
                    "company_id": company_id,
                    "metric_column": metric_column,
                    "value": latest_row[metric_column],
                    "year": latest_row["year"],
                }
            )

    return pd.DataFrame(result)


def build_peer_report(peer_group, peer_percentiles, financial_ratios, companies):
    """Build peer report."""
    group_percentiles = peer_percentiles[
        peer_percentiles["peer_group_name"] == peer_group
    ].copy()

    group_companies = group_percentiles["company_id"].unique()

    financial_group = financial_ratios[
        financial_ratios["company_id"].isin(group_companies)
    ].copy()

    rows = []

    for company_id in group_companies:

        company_row = {"company_id": company_id}

        company_name = companies[companies["company_id"] == company_id]

        if company_name.empty:
            company_row["company_name"] = company_id
        else:
            company_row["company_name"] = company_name.iloc[0]["company_name"]

        company_data = financial_group[
            financial_group["company_id"] == company_id
        ].copy()

        company_data["_year_sort"] = company_data["year"].apply(year_sort_key)

        for metric_name, column_name in METRICS.items():

            valid = company_data[company_data[column_name].notna()].copy()

            if valid.empty:
                company_row[metric_name] = None
                continue

            valid = valid.sort_values("_year_sort")

            company_row[metric_name] = valid.iloc[-1][column_name]

        company_percentiles = group_percentiles[
            group_percentiles["company_id"] == company_id
        ]

        for metric_name, peer_metric_name in PERCENTILE_METRICS.items():

            row = company_percentiles[company_percentiles["metric"] == peer_metric_name]

            percentile_column = f"{metric_name} Percentile"

            if row.empty:
                company_row[percentile_column] = None
            else:
                company_row[percentile_column] = row.iloc[0]["percentile_rank"]

        rows.append(company_row)

    result = pd.DataFrame(rows)

    return result


def add_summary_row(ws, df):
    """Add summary row."""
    row_number = ws.max_row + 1

    ws.cell(row=row_number, column=1, value="PEER GROUP MEDIAN")

    ws.cell(row=row_number, column=2, value="")

    for col in range(3, ws.max_column + 1):

        values = []

        for row in range(2, row_number):

            value = ws.cell(row=row, column=col).value

            if isinstance(value, (int, float)):
                values.append(value)

        if values:
            ws.cell(row=row_number, column=col, value=sum(values) / len(values))

    summary_fill = PatternFill(fill_type="solid", fgColor="D9E1F2")

    for col in range(1, ws.max_column + 1):
        cell = ws.cell(row=row_number, column=col)

        cell.fill = summary_fill
        cell.font = Font(bold=True)

        cell.border = Border(top=Side(style="thin"))


def find_benchmark_row(df):
    """Find benchmark row."""
    if "Composite Score" in df.columns:
        numeric = pd.to_numeric(df["Composite Score"], errors="coerce")

        if numeric.notna().any():
            return numeric.idxmax()

    return df.index[0]


def format_sheet(ws, df, benchmark_index):
    """Format sheet."""
    header_fill = PatternFill(fill_type="solid", fgColor="1F4E78")

    header_font = Font(color="FFFFFF", bold=True)

    green_fill = PatternFill(fill_type="solid", fgColor="C6EFCE")

    yellow_fill = PatternFill(fill_type="solid", fgColor="FFEB9C")

    red_fill = PatternFill(fill_type="solid", fgColor="FFC7CE")

    benchmark_fill = PatternFill(fill_type="solid", fgColor="FFD966")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    percentile_columns = []

    for col in range(1, ws.max_column + 1):

        header = ws.cell(row=1, column=col).value

        if isinstance(header, str) and header.endswith("Percentile"):
            percentile_columns.append(col)

    for row in range(2, ws.max_row + 1):

        if row == ws.max_row:
            continue

        for col in percentile_columns:

            cell = ws.cell(row=row, column=col)

            value = cell.value

            if value is None:
                continue

            try:
                value = float(value)
            except (TypeError, ValueError):
                continue

            if value >= 0.75:
                cell.fill = green_fill

            elif value <= 0.25:
                cell.fill = red_fill

            else:
                cell.fill = yellow_fill

    benchmark_excel_row = benchmark_index + 2

    for col in range(1, ws.max_column + 1):

        cell = ws.cell(row=benchmark_excel_row, column=col)

        cell.fill = benchmark_fill
        cell.font = Font(bold=True)

    ws.freeze_panes = "C2"

    ws.auto_filter.ref = ws.dimensions

    ws.row_dimensions[1].height = 30

    for column_cells in ws.columns:

        column_letter = get_column_letter(column_cells[0].column)

        max_length = 0

        for cell in column_cells:

            if cell.value is not None:
                max_length = max(max_length, len(str(cell.value)))

        ws.column_dimensions[column_letter].width = min(max(max_length + 2, 12), 30)

    for row in range(2, ws.max_row + 1):

        for col in range(3, ws.max_column + 1):

            cell = ws.cell(row=row, column=col)

            if isinstance(cell.value, (int, float)):

                header = ws.cell(row=1, column=col).value

                if isinstance(header, str) and header.endswith("Percentile"):
                    cell.number_format = "0.00%"

                else:
                    cell.number_format = "0.00"


def create_excel_report(peer_percentiles, financial_ratios, companies):
    """Create excel report."""
    peer_groups = sorted(peer_percentiles["peer_group_name"].dropna().unique())

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:

        for peer_group in peer_groups:

            print(f"Generating sheet: {peer_group}")

            df = build_peer_report(
                peer_group, peer_percentiles, financial_ratios, companies
            )

            benchmark_index = find_benchmark_row(df)

            df.to_excel(writer, sheet_name=peer_group[:31], index=False)

    workbook = load_workbook(OUTPUT_FILE)

    for peer_group in peer_groups:

        sheet_name = peer_group[:31]

        ws = workbook[sheet_name]

        df = build_peer_report(
            peer_group, peer_percentiles, financial_ratios, companies
        )

        benchmark_index = find_benchmark_row(df)

        add_summary_row(ws, df)

        format_sheet(ws, df, benchmark_index)

    workbook.save(OUTPUT_FILE)

    return peer_groups


def main():
    """Main."""
    print("=" * 60)
    print("SPRINT 3 — DAY 20")
    print("PEER COMPARISON EXCEL REPORT")
    print("=" * 60)

    print(f"\nDatabase:\n{DATABASE}")

    print(f"\nOutput:\n{OUTPUT_FILE}")

    peer_percentiles = load_peer_percentiles()
    financial_ratios = load_financial_ratios()
    companies = load_companies()

    print(f"\nPeer percentile rows : " f"{len(peer_percentiles)}")

    print(f"Financial ratio rows : " f"{len(financial_ratios)}")

    print(f"Companies             : " f"{len(companies)}")

    peer_groups = create_excel_report(peer_percentiles, financial_ratios, companies)

    print("\n" + "=" * 60)
    print("DAY 20 — PEER COMPARISON REPORT COMPLETED")
    print("=" * 60)

    print(f"\nSheets generated : {len(peer_groups)}")

    for group in peer_groups:
        print(f"  ✓ {group}")

    print(f"\nFile created:\n{OUTPUT_FILE}")

    print("\nDone.")


if __name__ == "__main__":
    main()
