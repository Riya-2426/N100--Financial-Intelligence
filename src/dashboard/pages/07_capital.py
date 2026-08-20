import pandas as pd
import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Capital Analysis",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>

@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@300;400;500;600;700;800&display=swap');

html,body,[class*="css"]{
    font-family:'Manrope',sans-serif;
}

.stApp{
    background:#08111F;
}

header{
    visibility:hidden;
}

footer{
    visibility:hidden;
}

#MainMenu{
    visibility:hidden;
}

.hero{
    background:linear-gradient(135deg,#7C3AED,#2563EB);
    padding:35px;
    border-radius:22px;
    margin-bottom:30px;
    box-shadow:0 15px 40px rgba(0,0,0,.35);
}

.hero h1{
    color:white;
    font-size:42px;
    font-weight:800;
    margin-bottom:8px;
}

.hero p{
    color:#E2E8F0;
    font-size:18px;
}

div[data-testid="stMetric"]{
    background:#111827;
    border-radius:18px;
    padding:18px;
    border:1px solid #1F2937;
}

</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="hero">

<h1>🏦 Capital Analysis</h1>

<p>
Analyze debt, equity, leverage and capital efficiency across Nifty 100 companies.
</p>

</div>
""",
    unsafe_allow_html=True,
)

companies = get_companies()

ratios = get_all_ratios()

balance_sheet = get_bs() if "get_all_bs" in globals() else pd.DataFrame()
# ============================================================
# PART 2 — CAPITAL DATA PREPARATION + KPIs
# ============================================================

# Remove TTM rows
ratios = ratios[
    ~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)
].copy()


# Convert year into numeric value
ratios["year_num"] = pd.to_numeric(
    ratios["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
)


# Get latest available year for every company
latest = ratios.sort_values("year_num").groupby("company_id").tail(1)


# Merge company information
capital_df = latest.merge(companies, left_on="company_id", right_on="id", how="left")


# ------------------------------------------------------------
# ROE
# ------------------------------------------------------------

if "return_on_equity_pct" in capital_df.columns:

    capital_df["return_on_equity_pct"] = pd.to_numeric(
        capital_df["return_on_equity_pct"], errors="coerce"
    )

else:

    capital_df["return_on_equity_pct"] = pd.NA


if "roe_percentage" in capital_df.columns:

    capital_df["return_on_equity_pct"] = capital_df["return_on_equity_pct"].fillna(
        pd.to_numeric(capital_df["roe_percentage"], errors="coerce")
    )


# ------------------------------------------------------------
# ROCE
# ------------------------------------------------------------

if "return_on_capital_employed_pct" in capital_df.columns:

    capital_df["return_on_capital_employed_pct"] = pd.to_numeric(
        capital_df["return_on_capital_employed_pct"], errors="coerce"
    )

else:

    capital_df["return_on_capital_employed_pct"] = pd.NA


if "roce_percentage" in capital_df.columns:

    capital_df["return_on_capital_employed_pct"] = capital_df[
        "return_on_capital_employed_pct"
    ].fillna(pd.to_numeric(capital_df["roce_percentage"], errors="coerce"))


# ------------------------------------------------------------
# Debt / Equity
# ------------------------------------------------------------

if "debt_to_equity" in capital_df.columns:

    capital_df["debt_to_equity"] = pd.to_numeric(
        capital_df["debt_to_equity"], errors="coerce"
    )

else:

    capital_df["debt_to_equity"] = pd.NA


# ------------------------------------------------------------
# Quality Score
# ------------------------------------------------------------

if "composite_quality_score" in capital_df.columns:

    capital_df["composite_quality_score"] = pd.to_numeric(
        capital_df["composite_quality_score"], errors="coerce"
    )

else:

    capital_df["composite_quality_score"] = pd.NA


# Keep only valid companies
capital_df = capital_df[capital_df["company_name"].notna()].copy()


# ------------------------------------------------------------
# CAPITAL KPIs
# ------------------------------------------------------------

total_companies = capital_df["company_id"].nunique()

avg_de = capital_df["debt_to_equity"].mean()

avg_roe = capital_df["return_on_equity_pct"].mean()

avg_roce = capital_df["return_on_capital_employed_pct"].mean()

avg_quality = capital_df["composite_quality_score"].mean()


# ------------------------------------------------------------
# DISPLAY
# ------------------------------------------------------------

st.divider()

st.markdown("## 🏦 Capital Structure Overview")

c1, c2, c3, c4 = st.columns(4)


with c1:

    st.metric("Companies", total_companies)


with c2:

    st.metric("Average Debt / Equity", "N/A" if pd.isna(avg_de) else f"{avg_de:.2f}")


with c3:

    st.metric("Average ROE", "N/A" if pd.isna(avg_roe) else f"{avg_roe:.2f}%")


with c4:

    st.metric("Average ROCE", "N/A" if pd.isna(avg_roce) else f"{avg_roce:.2f}%")


st.divider()
# ============================================================
# PART 3 — CAPITAL EFFICIENCY ANALYSIS
# ============================================================

st.markdown("## 📊 Capital Efficiency Analysis")

# ------------------------------------------------------------
# Prepare clean data for charts
# ------------------------------------------------------------

chart_df = capital_df[
    [
        "company_name",
        "debt_to_equity",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "composite_quality_score",
    ]
].copy()


chart_df = chart_df.dropna(
    subset=["debt_to_equity", "return_on_equity_pct", "return_on_capital_employed_pct"]
)


# Remove extreme outliers from ROE/ROCE
# so that the chart remains readable

chart_df = chart_df[chart_df["return_on_equity_pct"].between(0, 200)]

chart_df = chart_df[chart_df["return_on_capital_employed_pct"].between(0, 200)]

chart_df = chart_df[chart_df["debt_to_equity"].between(0, 10)]


# ------------------------------------------------------------
# Debt / Equity vs ROE
# ------------------------------------------------------------

st.markdown("### ⚖️ Debt / Equity vs ROE")

fig_debt_roe = px.scatter(
    chart_df,
    x="debt_to_equity",
    y="return_on_equity_pct",
    hover_name="company_name",
    size="composite_quality_score",
    title="Leverage vs Return on Equity",
    labels={
        "debt_to_equity": "Debt / Equity",
        "return_on_equity_pct": "ROE (%)",
        "composite_quality_score": "Quality Score",
    },
)

fig_debt_roe.update_layout(
    template="plotly_dark",
    height=500,
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
)

st.plotly_chart(fig_debt_roe, use_container_width=True)


st.divider()


# ------------------------------------------------------------
# ROE vs ROCE
# ------------------------------------------------------------

st.markdown("### 📈 ROE vs ROCE")

fig_roe_roce = px.scatter(
    chart_df,
    x="return_on_equity_pct",
    y="return_on_capital_employed_pct",
    hover_name="company_name",
    size="composite_quality_score",
    title="Return on Equity vs Return on Capital Employed",
    labels={
        "return_on_equity_pct": "ROE (%)",
        "return_on_capital_employed_pct": "ROCE (%)",
        "composite_quality_score": "Quality Score",
    },
)

fig_roe_roce.update_layout(
    template="plotly_dark",
    height=500,
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
)

st.plotly_chart(fig_roe_roce, use_container_width=True)


st.divider()


# ------------------------------------------------------------
# Top Capital Efficient Companies
# ------------------------------------------------------------

st.markdown("## 🏆 Top Capital Efficient Companies")

top_capital = (
    chart_df.assign(
        capital_efficiency=(
            chart_df["return_on_equity_pct"]
            + chart_df["return_on_capital_employed_pct"]
        )
        / 2
    )
    .sort_values("capital_efficiency", ascending=False)
    .head(10)
)


display_top = top_capital[
    [
        "company_name",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "debt_to_equity",
        "capital_efficiency",
    ]
].copy()


display_top.columns = [
    "Company",
    "ROE (%)",
    "ROCE (%)",
    "Debt / Equity",
    "Capital Efficiency",
]


display_top = display_top.round(
    {"ROE (%)": 2, "ROCE (%)": 2, "Debt / Equity": 2, "Capital Efficiency": 2}
)


st.dataframe(display_top, use_container_width=True, hide_index=True)
st.markdown("## ⚠️ Capital Risk Analysis")

risk_df = capital_df[
    [
        "company_name",
        "debt_to_equity",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
    ]
].copy()

risk_df = risk_df.dropna(subset=["debt_to_equity"])

risk_df = risk_df[risk_df["debt_to_equity"] >= 0].copy()


def classify_risk(value):
    """Classify risk."""
    if value <= 0.5:
        return "Low Leverage"
    elif value <= 1.5:
        return "Moderate Leverage"
    else:
        return "High Leverage"


risk_df["Risk Level"] = risk_df["debt_to_equity"].apply(classify_risk)

low_count = (risk_df["Risk Level"] == "Low Leverage").sum()
moderate_count = (risk_df["Risk Level"] == "Moderate Leverage").sum()
high_count = (risk_df["Risk Level"] == "High Leverage").sum()

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("🟢 Low Leverage", low_count)

with c2:
    st.metric("🟡 Moderate Leverage", moderate_count)

with c3:
    st.metric("🔴 High Leverage", high_count)

st.divider()

st.markdown("### 🔴 Highest Debt / Equity")

high_debt = risk_df.sort_values("debt_to_equity", ascending=False).head(10).copy()

high_debt.columns = ["Company", "Debt / Equity", "ROE (%)", "ROCE (%)", "Risk Level"]

high_debt = high_debt.round({"Debt / Equity": 2, "ROE (%)": 2, "ROCE (%)": 2})

st.dataframe(high_debt, use_container_width=True, hide_index=True)

st.divider()

st.markdown("### 🟢 Lowest Debt / Equity")

low_debt = risk_df.sort_values("debt_to_equity", ascending=True).head(10).copy()

low_debt.columns = ["Company", "Debt / Equity", "ROE (%)", "ROCE (%)", "Risk Level"]

low_debt = low_debt.round({"Debt / Equity": 2, "ROE (%)": 2, "ROCE (%)": 2})

st.dataframe(low_debt, use_container_width=True, hide_index=True)
st.markdown("## 📊 Debt / Equity Distribution")

de_chart = risk_df.copy()

fig_de = px.histogram(
    de_chart,
    x="debt_to_equity",
    nbins=20,
    title="Distribution of Debt / Equity",
    labels={"debt_to_equity": "Debt / Equity", "count": "Number of Companies"},
)

fig_de.update_layout(
    template="plotly_dark",
    height=450,
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
)

st.plotly_chart(fig_de, use_container_width=True)

st.divider()

st.markdown("## 📋 Capital Analysis Dataset")

export_df = risk_df.copy()

export_df = export_df.rename(
    columns={
        "company_name": "Company",
        "debt_to_equity": "Debt / Equity",
        "return_on_equity_pct": "ROE (%)",
        "return_on_capital_employed_pct": "ROCE (%)",
        "Risk Level": "Risk Level",
    }
)

export_df = export_df.round({"Debt / Equity": 2, "ROE (%)": 2, "ROCE (%)": 2})

st.dataframe(export_df, use_container_width=True, hide_index=True)

csv_data = export_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download Capital Analysis CSV",
    data=csv_data,
    file_name="capital_analysis.csv",
    mime="text/csv",
)

st.success(f"Capital analysis completed for {len(export_df)} companies.")
