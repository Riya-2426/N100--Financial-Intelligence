import pandas as pd
import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Research Reports",
    page_icon="📑",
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
    background:linear-gradient(135deg,#7C3AED,#DB2777);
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
    color:#F3E8FF;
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

<h1>📑 Research Reports</h1>

<p>
Generate a comprehensive financial research report for Nifty 100 companies.
</p>

</div>
""",
    unsafe_allow_html=True,
)

companies = get_companies()

company_names = sorted(companies["company_name"].dropna().unique().tolist())

selected_company = st.selectbox("🏢 Select Company", company_names)

company = companies[companies["company_name"] == selected_company].iloc[0]

company_id = company["id"]

ratios = get_ratios(company_id)

profit_loss = get_pl(company_id)

balance_sheet = get_bs(company_id)

cash_flow = get_cf(company_id)

st.divider()

st.markdown("## 📊 Report Overview")
ratios = ratios[
    ~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)
].copy()

ratios["year_num"] = pd.to_numeric(
    ratios["year"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce"
)

ratios = ratios.sort_values("year_num")

if not ratios.empty:

    latest = ratios.iloc[-1]

else:

    latest = pd.Series(dtype="object")


roe = pd.to_numeric(latest.get("return_on_equity_pct"), errors="coerce")

if pd.isna(roe):

    roe = pd.to_numeric(company.get("roe_percentage"), errors="coerce")


roce = pd.to_numeric(latest.get("return_on_capital_employed_pct"), errors="coerce")

if pd.isna(roce):

    roce = pd.to_numeric(company.get("roce_percentage"), errors="coerce")


de = pd.to_numeric(latest.get("debt_to_equity"), errors="coerce")

npm = pd.to_numeric(latest.get("net_profit_margin_pct"), errors="coerce")

revenue_cagr = pd.to_numeric(latest.get("revenue_cagr_5yr"), errors="coerce")

quality = pd.to_numeric(latest.get("composite_quality_score"), errors="coerce")

st.markdown(f"### {selected_company}")

st.caption(f"Latest available financial year: " f"{latest.get('year', 'N/A')}")

c1, c2, c3 = st.columns(3)

with c1:

    st.metric("ROE", "N/A" if pd.isna(roe) else f"{roe:.2f}%")

with c2:

    st.metric("ROCE", "N/A" if pd.isna(roce) else f"{roce:.2f}%")

with c3:

    st.metric("Debt / Equity", "N/A" if pd.isna(de) else f"{de:.2f}")


c4, c5, c6 = st.columns(3)

with c4:

    st.metric("Net Profit Margin", "N/A" if pd.isna(npm) else f"{npm:.2f}%")

with c5:

    st.metric(
        "Revenue CAGR", "N/A" if pd.isna(revenue_cagr) else f"{revenue_cagr:.2f}%"
    )

with c6:

    st.metric("Quality Score", "N/A" if pd.isna(quality) else f"{quality:.2f}")

st.divider()
st.markdown("## 🏢 Company Information")

left, right = st.columns([2, 1])

with left:

    st.markdown(f"""
        ### {company["company_name"]}

        {company.get("about_company", "Company information not available.")}
        """)

with right:

    if pd.notna(company.get("website")):

        st.link_button("🌐 Company Website", company["website"])

    if pd.notna(company.get("nse_profile")):

        st.link_button("📈 NSE Profile", company["nse_profile"])

    if pd.notna(company.get("bse_profile")):

        st.link_button("🏦 BSE Profile", company["bse_profile"])

st.divider()

st.markdown("## 📈 Historical Performance")

if not ratios.empty:

    trend_columns = []

    for col in [
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "net_profit_margin_pct",
    ]:

        if col in ratios.columns:
            trend_columns.append(col)

    if trend_columns:

        trend_df = ratios[["year"] + trend_columns].copy()

        trend_df = trend_df.dropna(subset=trend_columns, how="all")

        rename_map = {
            "return_on_equity_pct": "ROE",
            "return_on_capital_employed_pct": "ROCE",
            "net_profit_margin_pct": "Net Profit Margin",
        }

        trend_df = trend_df.rename(columns=rename_map)

        available_metrics = [
            col
            for col in ["ROE", "ROCE", "Net Profit Margin"]
            if col in trend_df.columns
        ]

        selected_metrics = st.multiselect(
            "Select Metrics", available_metrics, default=available_metrics
        )

        if selected_metrics:

            plot_df = trend_df[["year"] + selected_metrics].copy()

            plot_df = plot_df.melt(
                id_vars="year", var_name="Metric", value_name="Value"
            )

            fig = px.line(plot_df, x="year", y="Value", color="Metric", markers=True)

            fig.update_layout(
                template="plotly_dark",
                height=480,
                paper_bgcolor="#08111F",
                plot_bgcolor="#08111F",
                xaxis_title="Year",
                yaxis_title="Percentage",
                legend_title="",
            )

            st.plotly_chart(fig, use_container_width=True)

        else:

            st.info("Select at least one metric.")

    else:

        st.info("Historical ratio data is not available.")

else:

    st.info("No historical financial data available.")
    st.divider()

st.markdown("## ⚖️ Capital Structure & Risk")

c1, c2, c3 = st.columns(3)

with c1:

    if pd.isna(de):

        st.metric("Debt / Equity", "N/A")

    else:

        st.metric("Debt / Equity", f"{de:.2f}")

with c2:

    if pd.isna(roe):

        st.metric("Return on Equity", "N/A")

    else:

        st.metric("Return on Equity", f"{roe:.2f}%")

with c3:

    if pd.isna(roce):

        st.metric("Return on Capital", "N/A")

    else:

        st.metric("Return on Capital", f"{roce:.2f}%")


if pd.isna(de):

    risk_level = "Data unavailable"
    risk_message = "Debt / Equity data is not available for this company."

elif de <= 0.5:

    risk_level = "Low Leverage"
    risk_message = "The company has relatively low financial leverage."

elif de <= 1.5:

    risk_level = "Moderate Leverage"
    risk_message = "The company has a moderate level of financial leverage."

else:

    risk_level = "High Leverage"
    risk_message = "The company has relatively high financial leverage."


st.markdown("### 🛡️ Leverage Assessment")

if risk_level == "Low Leverage":

    st.success(f"🟢 **{risk_level}** — {risk_message}")

elif risk_level == "Moderate Leverage":

    st.warning(f"🟡 **{risk_level}** — {risk_message}")

elif risk_level == "High Leverage":

    st.error(f"🔴 **{risk_level}** — {risk_message}")

else:

    st.info(f"ℹ️ **{risk_level}** — {risk_message}")


st.divider()

st.markdown("## 📊 Capital Efficiency")

efficiency_df = pd.DataFrame(
    {
        "Metric": ["ROE", "ROCE"],
        "Value": [roe if not pd.isna(roe) else 0, roce if not pd.isna(roce) else 0],
    }
)

fig = px.bar(efficiency_df, x="Metric", y="Value", text="Value")

fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")

fig.update_layout(
    template="plotly_dark",
    height=400,
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    yaxis_title="Percentage",
    xaxis_title="",
)

st.plotly_chart(fig, use_container_width=True)
st.divider()

st.markdown("## 📝 Analyst Assessment")

strengths = []

risks = []

if not pd.isna(roe):

    if roe >= 20:
        strengths.append(
            f"Strong ROE of {roe:.2f}% indicates efficient use of shareholder capital."
        )

    elif roe < 10:
        risks.append(f"ROE of {roe:.2f}% is relatively low.")


if not pd.isna(roce):

    if roce >= 15:
        strengths.append(
            f"Healthy ROCE of {roce:.2f}% indicates efficient capital utilization."
        )

    elif roce < 10:
        risks.append(
            f"ROCE of {roce:.2f}% indicates relatively low capital efficiency."
        )


if not pd.isna(de):

    if de <= 0.5:
        strengths.append(
            f"Low Debt / Equity of {de:.2f} indicates conservative leverage."
        )

    elif de > 1.5:
        risks.append(
            f"High Debt / Equity of {de:.2f} indicates elevated leverage risk."
        )


if not pd.isna(npm):

    if npm >= 15:
        strengths.append(
            f"Net profit margin of {npm:.2f}% indicates strong profitability."
        )

    elif npm < 5:
        risks.append(f"Net profit margin of {npm:.2f}% is relatively low.")


if not pd.isna(revenue_cagr):

    if revenue_cagr >= 10:
        strengths.append(
            f"Revenue CAGR of {revenue_cagr:.2f}% indicates healthy historical growth."
        )

    elif revenue_cagr < 0:
        risks.append(
            f"Revenue CAGR of {revenue_cagr:.2f}% indicates historical revenue contraction."
        )


if not strengths:

    strengths.append("Insufficient data to identify major financial strengths.")


if not risks:

    risks.append("No major risk indicator was identified from the available metrics.")


left, right = st.columns(2)

with left:

    st.markdown("### 💪 Key Strengths")

    for item in strengths:

        st.success(item)


with right:

    st.markdown("### ⚠️ Key Risks")

    for item in risks:

        st.warning(item)


st.divider()

st.markdown("## 📌 Research Summary")

summary_parts = []

summary_parts.append(
    f"**{selected_company}** is being evaluated using its latest available financial ratios."
)

if not pd.isna(roe):

    summary_parts.append(f"The company reports an ROE of **{roe:.2f}%**.")

if not pd.isna(roce):

    summary_parts.append(f"ROCE stands at **{roce:.2f}%**.")

if not pd.isna(de):

    summary_parts.append(
        f"Debt / Equity is **{de:.2f}**, indicating **{risk_level.lower()}**."
    )

if not pd.isna(npm):

    summary_parts.append(f"Net profit margin is **{npm:.2f}%**.")

if not pd.isna(revenue_cagr):

    summary_parts.append(f"Five-year revenue CAGR is **{revenue_cagr:.2f}%**.")

if not pd.isna(quality):

    summary_parts.append(f"The composite quality score is **{quality:.2f}**.")


st.info(" ".join(summary_parts))


st.divider()

st.markdown("## 📥 Download Research Report")

report_data = {
    "Company": [selected_company],
    "ROE (%)": [None if pd.isna(roe) else round(roe, 2)],
    "ROCE (%)": [None if pd.isna(roce) else round(roce, 2)],
    "Debt / Equity": [None if pd.isna(de) else round(de, 2)],
    "Net Profit Margin (%)": [None if pd.isna(npm) else round(npm, 2)],
    "Revenue CAGR (%)": [None if pd.isna(revenue_cagr) else round(revenue_cagr, 2)],
    "Quality Score": [None if pd.isna(quality) else round(quality, 2)],
    "Risk Level": [risk_level],
}

report_df = pd.DataFrame(report_data)

csv_report = report_df.to_csv(index=False).encode("utf-8")


st.download_button(
    label="⬇️ Download Research Report",
    data=csv_report,
    file_name=f"{selected_company}_research_report.csv",
    mime="text/csv",
)


st.divider()

st.markdown(
    """
<div style="
    text-align:center;
    padding:25px;
    color:#94A3B8;
">

📑 N100 Financial Intelligence Research Report

Built using <b>Streamlit • Plotly • SQLite</b>

</div>
""",
    unsafe_allow_html=True,
)
