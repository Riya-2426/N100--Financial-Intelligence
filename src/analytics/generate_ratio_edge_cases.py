import os
from datetime import datetime
from zoneinfo import ZoneInfo

from src.analytics.compute_ratios import (
    compute_basic_ratios,
    compute_cagr,
    compute_cashflow_kpis,
    compute_quality_score,
    prepare_data,
)

OUTPUT_FILE = "output/ratio_edge_cases.log"


def classify_anomaly(diff):
    """Classify anomaly."""
    if diff > 20:
        return "Data Source Issue"
    elif diff > 10:
        return "Version Difference"
    else:
        return "Formula Discrepancy"


def generate_log():
    """Generate log."""
    df = prepare_data()

    df = compute_basic_ratios(df)
    df = compute_cagr(df)
    df = compute_cashflow_kpis(df)
    df = compute_quality_score(df)

    os.makedirs("output", exist_ok=True)

    total = 0

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

        f.write("=" * 70 + "\n")
        f.write("RATIO EDGE CASE REPORT\n")
        f.write("=" * 70 + "\n")
        f.write(
        f"Generated : {datetime.now(ZoneInfo('Asia/Kolkata'))}\n\n"
        )

        # ---------------- ROCE ----------------

        f.write("RETURN ON CAPITAL EMPLOYED ANOMALIES\n")
        f.write("-" * 70 + "\n")

        roce_df = df.drop_duplicates(subset=["company_id"])

        for _, row in roce_df.iterrows():

            calc = row["return_on_capital_employed_pct"]
            source = row["roce_percentage"]

            if calc is None or source is None:
                continue

            diff = abs(calc - source)

            if diff > 5:

                category = classify_anomaly(diff)

                f.write(
                    f"{row['company_id']:<12}"
                    f"Computed={calc:8.2f}   "
                    f"Source={source:8.2f}   "
                    f"Diff={diff:6.2f}%   "
                    f"{category}\n"
                )

                total += 1

        # ---------------- ROE ----------------

        f.write("\n")
        f.write("RETURN ON EQUITY ANOMALIES\n")
        f.write("-" * 70 + "\n")

        roe_df = df.drop_duplicates(subset=["company_id"])

        for _, row in roe_df.iterrows():

            calc = row["return_on_equity_pct"]
            source = row["roe_percentage"]

            if calc is None or source is None:
                continue

            diff = abs(calc - source)

            if diff > 5:

                category = classify_anomaly(diff)

                f.write(
                    f"{row['company_id']:<12}"
                    f"Computed={calc:8.2f}   "
                    f"Source={source:8.2f}   "
                    f"Diff={diff:6.2f}%   "
                    f"{category}\n"
                )

                total += 1

        f.write("\n")
        f.write("=" * 70 + "\n")
        f.write(f"TOTAL ANOMALIES : {total}\n")
        f.write("=" * 70 + "\n")

    print("=" * 60)
    print("Ratio Edge Case Log Generated")
    print("=" * 60)
    print(f"Total anomalies : {total}")
    print(f"Saved to : {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_log()
