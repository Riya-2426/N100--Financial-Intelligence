import sqlite3
from pathlib import Path

import pandas as pd

DATABASE_PATH = Path("db/nifty100.db")
OUTPUT_DIR = Path("output")

OUTPUT_FILE = OUTPUT_DIR / "pros_cons_generated.csv"


def get_connection():
    """Get connection."""
    return sqlite3.connect(DATABASE_PATH)


def load_data():
    """Load data."""
    conn = get_connection()

    ratios = pd.read_sql_query(
        """
        SELECT *
        FROM financial_ratios
        """,
        conn,
    )

    pl = pd.read_sql_query(
        """
        SELECT *
        FROM profitandloss
        """,
        conn,
    )

    bs = pd.read_sql_query(
        """
        SELECT *
        FROM balancesheet
        """,
        conn,
    )

    cf = pd.read_sql_query(
        """
        SELECT *
        FROM cashflow
        """,
        conn,
    )

    market = pd.read_sql_query(
        """
        SELECT *
        FROM market_cap
        """,
        conn,
    )

    companies = pd.read_sql_query(
        """
        SELECT
            id AS company_id,
            company_name
        FROM companies
        """,
        conn,
    )

    conn.close()

    return ratios, pl, bs, cf, market, companies


def clean_year(df):
    """Clean year."""
    df = df.copy()

    df["year_num"] = pd.to_numeric(
        df["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
    )

    df = df[df["year_num"].notna()]

    return df


def latest_rows(df):
    """Latest rows."""
    df = clean_year(df)

    return (
        df.sort_values(["company_id", "year_num"]).groupby("company_id").tail(1).copy()
    )


def consecutive_positive_count(series):
    """Consecutive positive count."""
    values = series.dropna().tolist()

    count = 0

    for value in reversed(values):

        if value > 0:
            count += 1
        else:
            break

    return count


def consecutive_negative_count(series):
    """Consecutive negative count."""
    values = series.dropna().tolist()

    count = 0

    for value in reversed(values):

        if value < 0:
            count += 1
        else:
            break

    return count


def improving_three_years(series):
    """Improving three years."""
    values = series.dropna().tail(4).tolist()

    if len(values) < 4:
        return False

    return (
        values[-3] > values[-4] and values[-2] > values[-3] and values[-1] > values[-2]
    )


def declining_three_years(series):
    """Declining three years."""
    values = series.dropna().tail(4).tolist()

    if len(values) < 4:
        return False

    return (
        values[-3] < values[-4] and values[-2] < values[-3] and values[-1] < values[-2]
    )


def rising_three_years(series):
    """Rising three years."""
    values = series.dropna().tail(4).tolist()

    if len(values) < 4:
        return False

    return (
        values[-3] > values[-4] and values[-2] > values[-3] and values[-1] > values[-2]
    )


def generate_pros(company_id, ratios, pl, bs, market):
    """Generate pros."""
    results = []

    r = ratios[ratios["company_id"] == company_id].sort_values("year")

    p = pl[pl["company_id"] == company_id].sort_values("year")

    b = bs[bs["company_id"] == company_id].sort_values("year")

    m = market[market["company_id"] == company_id].sort_values("year")

    if r.empty:
        return results

    latest_r = r.iloc[-1]
    latest_p = p.iloc[-1] if not p.empty else None
    b.iloc[-1] if not b.empty else None
    latest_m = m.iloc[-1] if not m.empty else None

    roe_series = pd.to_numeric(r["return_on_equity_pct"], errors="coerce")

    fcf_series = pd.to_numeric(r["free_cash_flow_cr"], errors="coerce")

    roe_positive = roe_series.dropna().tail(3)

    if len(roe_positive) >= 3 and (roe_positive > 20).all():

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_01",
                "text": (
                    "Consistently high return on equity "
                    "above 20% demonstrates exceptional "
                    "capital efficiency"
                ),
                "confidence_pct": min(100, 60 + (float(roe_positive.mean()) - 20)),
            }
        )

    positive_fcf_years = consecutive_positive_count(fcf_series)

    if positive_fcf_years >= 5:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_02",
                "text": (
                    "Strong free cash flow generation "
                    "over 5 years signals healthy "
                    "business fundamentals"
                ),
                "confidence_pct": 90,
            }
        )

    if latest_r["debt_to_equity"] == 0:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_03",
                "text": (
                    "Debt-free balance sheet provides "
                    "financial flexibility and eliminates "
                    "interest burden"
                ),
                "confidence_pct": 95,
            }
        )

    revenue_cagr = latest_r["revenue_cagr_5yr"]

    if pd.notna(revenue_cagr) and revenue_cagr > 15:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_04",
                "text": (
                    "Revenue growing at above 15% CAGR "
                    "over 5 years reflects strong "
                    "business momentum"
                ),
                "confidence_pct": min(100, 70 + (revenue_cagr - 15)),
            }
        )

    if (
        latest_p is not None
        and pd.notna(latest_p["opm_percentage"])
        and latest_p["opm_percentage"] > 25
    ):

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_05",
                "text": (
                    "Operating profit margin above 25% "
                    "indicates strong pricing power "
                    "and cost discipline"
                ),
                "confidence_pct": min(100, 70 + (latest_p["opm_percentage"] - 25)),
            }
        )

    pat_cagr = latest_r["pat_cagr_5yr"]

    if pd.notna(pat_cagr) and pat_cagr > 20:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_06",
                "text": (
                    "Net profit compounding at above "
                    "20% over 5 years creates significant "
                    "shareholder value"
                ),
                "confidence_pct": min(100, 70 + (pat_cagr - 20)),
            }
        )

    icr = latest_r["interest_coverage"]
    de = latest_r["debt_to_equity"]

    if pd.notna(icr) and (icr > 10 or de == 0):

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_07",
                "text": (
                    "Very high interest coverage ratio "
                    "reflects negligible financial stress "
                    "from debt servicing"
                ),
                "confidence_pct": 90,
            }
        )

    if latest_m is not None:

        dividend_yield = latest_m["dividend_yield_pct"]

        latest_fcf = latest_r["free_cash_flow_cr"]

        if (
            pd.notna(dividend_yield)
            and dividend_yield > 2
            and pd.notna(latest_fcf)
            and latest_fcf > 0
        ):

            results.append(
                {
                    "type": "pro",
                    "rule_id": "PRO_08",
                    "text": (
                        "Consistent dividend yield above 2% "
                        "backed by positive free cash flow"
                    ),
                    "confidence_pct": 85,
                }
            )

    eps_cagr = latest_r["eps_cagr_5yr"]

    if pd.notna(eps_cagr) and eps_cagr > 15:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_09",
                "text": (
                    "Earnings per share growing above "
                    "15% CAGR indicates strong earnings "
                    "quality and compounding"
                ),
                "confidence_pct": min(100, 70 + (eps_cagr - 15)),
            }
        )

    if improving_three_years(roe_series):

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_10",
                "text": (
                    "Return on equity improving for "
                    "3 consecutive years shows "
                    "strengthening business quality"
                ),
                "confidence_pct": 85,
            }
        )

    if pd.notna(revenue_cagr) and pd.notna(pat_cagr) and pat_cagr > revenue_cagr:

        results.append(
            {
                "type": "pro",
                "rule_id": "PRO_11",
                "text": (
                    "Revenue growing slower than profits "
                    "shows improving operating leverage "
                    "and scale benefits"
                ),
                "confidence_pct": 80,
            }
        )

    if not b.empty and len(b) >= 2:

        assets = pd.to_numeric(b["total_assets"], errors="coerce")

        borrowings = pd.to_numeric(b["borrowings"], errors="coerce")

        if (
            assets.iloc[-1] > assets.iloc[0]
            and borrowings.iloc[-1] < borrowings.iloc[0]
        ):

            results.append(
                {
                    "type": "pro",
                    "rule_id": "PRO_12",
                    "text": (
                        "Growing asset base funded by "
                        "internal accruals reflects "
                        "self-sustaining growth"
                    ),
                    "confidence_pct": 80,
                }
            )

    return results


def generate_cons(company_id, ratios, pl, bs, market):
    """Generate cons."""
    results = []

    r = ratios[ratios["company_id"] == company_id].sort_values("year")

    p = pl[pl["company_id"] == company_id].sort_values("year")

    bs[bs["company_id"] == company_id].sort_values("year")

    if r.empty:
        return results

    latest_r = r.iloc[-1]
    latest_p = p.iloc[-1] if not p.empty else None

    de = latest_r["debt_to_equity"]

    if pd.notna(de) and de > 2:

        results.append(
            {
                "type": "con",
                "rule_id": "CON_01",
                "text": (
                    f"Debt-to-equity ratio of {de:.2f} "
                    "is elevated for a non-financial "
                    "company and warrants monitoring"
                ),
                "confidence_pct": min(100, 70 + (de - 2) * 10),
            }
        )

    fcf_series = pd.to_numeric(r["free_cash_flow_cr"], errors="coerce")

    if consecutive_negative_count(fcf_series) >= 3:

        results.append(
            {
                "type": "con",
                "rule_id": "CON_02",
                "text": (
                    "Free cash flow negative for "
                    "3 consecutive years raises concern "
                    "about cash generation quality"
                ),
                "confidence_pct": 90,
            }
        )

    opm_series = pd.to_numeric(p["opm_percentage"], errors="coerce")

    if declining_three_years(opm_series):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_03",
                "text": (
                    "Operating margins declining for "
                    "3 consecutive years suggest "
                    "pricing or cost pressure"
                ),
                "confidence_pct": 90,
            }
        )

    if (
        latest_p is not None
        and pd.notna(latest_p["net_profit"])
        and latest_p["net_profit"] < 0
    ):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_04",
                "text": (
                    "Company reported a net loss " "in the most recent financial year"
                ),
                "confidence_pct": 95,
            }
        )

    sales_series = pd.to_numeric(p["sales"], errors="coerce")

    if len(sales_series.dropna()) >= 3 and (
        sales_series.iloc[-1] < sales_series.iloc[-2] < sales_series.iloc[-3]
    ):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_05",
                "text": (
                    "Revenue contraction over 2 "
                    "consecutive years indicates demand "
                    "weakness or market share loss"
                ),
                "confidence_pct": 85,
            }
        )

    icr = latest_r["interest_coverage"]

    if pd.notna(icr) and icr < 1.5:

        results.append(
            {
                "type": "con",
                "rule_id": "CON_06",
                "text": (
                    "Interest coverage ratio below 1.5x "
                    "indicates the company is at risk "
                    "of not meeting its debt obligations"
                ),
                "confidence_pct": 95,
            }
        )

    if (
        latest_p is not None
        and pd.notna(latest_p["dividend_payout"])
        and latest_p["dividend_payout"] > 100
    ):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_07",
                "text": (
                    "Dividend payout ratio above 100% "
                    "means the company is paying dividends "
                    "from reserves, which is unsustainable"
                ),
                "confidence_pct": 90,
            }
        )

    de_series = pd.to_numeric(r["debt_to_equity"], errors="coerce")

    if rising_three_years(de_series):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_08",
                "text": (
                    "Rising debt-to-equity ratio over "
                    "3 years suggests increasing "
                    "financial leverage risk"
                ),
                "confidence_pct": 90,
            }
        )

    eps_series = pd.to_numeric(p["eps"], errors="coerce")

    if len(eps_series.dropna()) >= 4 and (
        eps_series.iloc[-1]
        < eps_series.iloc[-2]
        < eps_series.iloc[-3]
        < eps_series.iloc[-4]
    ):

        results.append(
            {
                "type": "con",
                "rule_id": "CON_09",
                "text": (
                    "Earnings per share declining for "
                    "3 consecutive years reflects "
                    "deteriorating profitability"
                ),
                "confidence_pct": 90,
            }
        )

    roce = latest_r["return_on_capital_employed_pct"]

    if pd.notna(roce) and roce < 10:

        results.append(
            {
                "type": "con",
                "rule_id": "CON_10",
                "text": (
                    "Return on capital employed below "
                    "10% suggests the business is not "
                    "generating sufficient returns "
                    "on invested capital"
                ),
                "confidence_pct": min(100, 70 + (10 - roce) * 3),
            }
        )

    revenue_cagr = latest_r["revenue_cagr_5yr"]

    if pd.notna(revenue_cagr) and revenue_cagr < 5:

        results.append(
            {
                "type": "con",
                "rule_id": "CON_12",
                "text": (
                    "Revenue growing at below 5% over "
                    "5 years lags inflation and suggests "
                    "limited business momentum"
                ),
                "confidence_pct": 85,
            }
        )

    return results


def generate_output():
    """Generate output."""
    ratios, pl, bs, _cf, market, companies = load_data()

    output_rows = []

    for company_id in companies["company_id"]:

        pros = generate_pros(company_id, ratios, pl, bs, market)

        cons = generate_cons(company_id, ratios, pl, bs, market)

        for item in pros + cons:

            if item["confidence_pct"] > 60:

                output_rows.append(
                    {
                        "company_id": company_id,
                        "type": item["type"],
                        "rule_id": item["rule_id"],
                        "text": item["text"],
                        "confidence_pct": round(item["confidence_pct"], 2),
                    }
                )

    output = pd.DataFrame(
        output_rows, columns=["company_id", "type", "rule_id", "text", "confidence_pct"]
    )

    return output


def main():
    """Main."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating pros and cons...")

    output = generate_output()

    output.to_csv(OUTPUT_FILE, index=False)

    companies = pd.read_sql_query(
        """
        SELECT id AS company_id
        FROM companies
        """,
        get_connection(),
    )

    pro_counts = output[output["type"] == "pro"].groupby("company_id").size()

    con_counts = output[output["type"] == "con"].groupby("company_id").size()

    companies_with_pro = sum(
        company_id in pro_counts.index for company_id in companies["company_id"]
    )

    companies_with_con = sum(
        company_id in con_counts.index for company_id in companies["company_id"]
    )

    print(f"\nCompanies: {len(companies)}")

    print(f"Companies with at least 1 pro: " f"{companies_with_pro}")

    print(f"Companies with at least 1 con: " f"{companies_with_con}")

    print(f"Total generated signals: " f"{len(output)}")

    print(f"\nCreated: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
