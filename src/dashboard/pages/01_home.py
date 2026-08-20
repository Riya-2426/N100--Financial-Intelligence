from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Nifty 100 Financial Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>

@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"]{
font-family:'Manrope',sans-serif;
}

.stApp{
background:#08121F;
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

section[data-testid="stSidebar"]{
background:#0F172A;
border-right:1px solid #1E293B;
}

.hero{

padding:35px;

border-radius:20px;

background:linear-gradient(135deg,#2563EB,#7C3AED);

box-shadow:0 12px 35px rgba(0,0,0,.30);

}

.hero h1{

color:white;

font-size:42px;

font-weight:800;

margin-bottom:5px;

}

.hero p{

color:#E2E8F0;

font-size:18px;

}

div[data-testid="stMetric"]{

background:#111827;

padding:15px;

border-radius:18px;

border:1px solid #1F2937;

box-shadow:0 10px 25px rgba(0,0,0,.25);

}

</style>
""",
    unsafe_allow_html=True,
)

companies = get_companies()

ratios = get_all_ratios()

sectors = get_sectors()

years = sorted(ratios["year"].dropna().unique(), reverse=True)

selected_year = st.sidebar.selectbox("Financial Year", years)

latest = ratios[ratios["year"] == selected_year]

st.sidebar.title("Dashboard Controls")

st.sidebar.metric("Companies", len(companies))

st.sidebar.metric("Financial Records", len(ratios))

st.sidebar.metric("Year", selected_year)

st.sidebar.markdown("---")

st.sidebar.success("N100 Financial Intelligence")

st.sidebar.write("Python")

st.sidebar.write("SQLite")

st.sidebar.write("Plotly")

st.sidebar.write("Streamlit")

st.sidebar.write("Pandas")

current = datetime.now(timezone.utc).strftime("%d %b %Y  |  %I:%M %p")
current = datetime.now(
    ZoneInfo("Asia/Kolkata")
).strftime("%d %b %Y  |  %I:%M %p")

st.markdown(
    """
<div class="hero">

<h1>📈 Nifty 100 Financial Analytics Dashboard</h1>

<p>
Professional Equity Research Platform
</p>

</div>
""",
    unsafe_allow_html=True,
)

left, right = st.columns([7, 2])

with right:

    st.info(current)

st.write("")

avg_roe = latest["return_on_equity_pct"].mean()

avg_roce = latest["return_on_capital_employed_pct"].mean()

avg_npm = latest["net_profit_margin_pct"].mean()

avg_de = latest["debt_to_equity"].mean()

avg_rev = latest["revenue_cagr_5yr"].mean()

avg_score = latest["composite_quality_score"].mean()

highest_roe = latest["return_on_equity_pct"].max()

highest_score = latest["composite_quality_score"].max()

highest_growth = latest["revenue_cagr_5yr"].max()

st.subheader("📊 Market Overview")

c1, c2, c3, c4, c5, c6 = st.columns(6)

c1.metric("Average ROE", f"{avg_roe:.2f}%")

c2.metric("Average ROCE", f"{avg_roce:.2f}%")

c3.metric("Net Profit Margin", f"{avg_npm:.2f}%")

c4.metric("Debt / Equity", f"{avg_de:.2f}")

c5.metric("Revenue CAGR", f"{avg_rev:.2f}%")

c6.metric("Quality Score", f"{avg_score:.2f}")

st.write("")

l, r = st.columns([2, 1])

with l:

    st.markdown("### Market Snapshot")

    st.write(f"**Companies Covered :** {len(companies)}")

    st.write(f"**Financial Year :** {selected_year}")

    st.write(f"**Financial Records :** {len(latest)}")

    st.write(
        "This dashboard provides financial insights for all Nifty 100 companies including profitability, leverage, growth, quality and capital efficiency."
    )

with r:

    st.metric("Highest ROE", f"{highest_roe:.2f}%")

    st.metric("Highest Quality Score", f"{highest_score:.2f}")

    st.metric("Highest Revenue CAGR", f"{highest_growth:.2f}%")

st.write("")
st.markdown("---")

st.markdown("## 📊 Market Analytics")

left, right = st.columns(2)

with left:

    st.markdown("### 🏭 Sector Distribution")

    sector_df = companies.merge(
        sectors, left_on="id", right_on="company_id", how="left"
    )

    sector_count = (
        sector_df.groupby("broad_sector").size().reset_index(name="Companies")
    )

    fig = px.pie(
        sector_count,
        names="broad_sector",
        values="Companies",
        hole=0.65,
        color_discrete_sequence=px.colors.qualitative.Bold,
    )

    fig.update_traces(textinfo="percent+label", pull=[0.02] * len(sector_count))

    fig.update_layout(
        height=470,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        legend_title="",
    )

    st.plotly_chart(fig, use_container_width=True)

with right:

    st.markdown("### ⭐ Top 10 Companies by Quality Score")

    top_quality = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("composite_quality_score", ascending=False)
        .head(10)
    )

    fig = px.bar(
        top_quality,
        x="composite_quality_score",
        y="company_name",
        orientation="h",
        color="composite_quality_score",
        color_continuous_scale="viridis",
    )

    fig.update_layout(
        height=470,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        yaxis_title="",
        xaxis_title="Quality Score",
    )

    fig.update_yaxes(categoryorder="total ascending")

    st.plotly_chart(fig, use_container_width=True)

st.write("")

left, right = st.columns(2)

with left:

    st.markdown("### 📈 ROE Distribution")

    fig = px.histogram(
        latest, x="return_on_equity_pct", nbins=25, color_discrete_sequence=["#3B82F6"]
    )

    fig.update_layout(
        height=430,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        xaxis_title="ROE %",
        yaxis_title="Companies",
    )

    st.plotly_chart(fig, use_container_width=True)

with right:

    st.markdown("### 🚀 Revenue CAGR Leaders")

    growth = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("revenue_cagr_5yr", ascending=False)
        .head(10)
    )

    fig = px.bar(
        growth,
        x="company_name",
        y="revenue_cagr_5yr",
        color="revenue_cagr_5yr",
        color_continuous_scale="Turbo",
    )

    fig.update_layout(
        height=430,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        xaxis_title="",
        yaxis_title="Revenue CAGR (%)",
    )

    fig.update_xaxes(tickangle=-40)

    st.plotly_chart(fig, use_container_width=True)

st.write("")
st.markdown("---")

st.markdown("## 📌 Financial Insights")

left, right = st.columns(2)

with left:

    st.markdown("### 🎯 ROE vs Debt / Equity")

    scatter_df = latest.merge(
        companies, left_on="company_id", right_on="id", how="left"
    )

    fig = px.scatter(
        scatter_df,
        x="debt_to_equity",
        y="return_on_equity_pct",
        color="composite_quality_score",
        hover_name="company_name",
        size="composite_quality_score",
        color_continuous_scale="Turbo",
    )

    fig.update_layout(
        height=500,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        xaxis_title="Debt / Equity",
        yaxis_title="ROE (%)",
    )

    st.plotly_chart(fig, use_container_width=True)

with right:

    st.markdown("### 🔥 Composite Score Distribution")

    fig = px.histogram(
        latest,
        x="composite_quality_score",
        nbins=20,
        color_discrete_sequence=["#8B5CF6"],
    )

    fig.update_layout(
        height=500,
        paper_bgcolor="#08121F",
        plot_bgcolor="#08121F",
        font_color="white",
        xaxis_title="Composite Score",
        yaxis_title="Companies",
    )

    st.plotly_chart(fig, use_container_width=True)

st.write("")

st.markdown("## 🏆 Company Rankings")

left, right = st.columns(2)

with left:

    st.markdown("### 🚀 Top 10 ROE")

    top10 = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("return_on_equity_pct", ascending=False)[
            ["company_name", "return_on_equity_pct", "composite_quality_score"]
        ]
        .head(10)
    )

    st.dataframe(top10, use_container_width=True, hide_index=True)

with right:

    st.markdown("### 📉 Lowest Debt Companies")

    debtfree = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("debt_to_equity")[
            ["company_name", "debt_to_equity", "return_on_equity_pct"]
        ]
        .head(10)
    )

    st.dataframe(debtfree, use_container_width=True, hide_index=True)

st.write("")

st.markdown("## 📋 Financial Summary")

summary = latest.merge(companies, left_on="company_id", right_on="id")[
    [
        "company_name",
        "return_on_equity_pct",
        "return_on_capital_employed_pct",
        "net_profit_margin_pct",
        "debt_to_equity",
        "revenue_cagr_5yr",
        "composite_quality_score",
    ]
].sort_values("composite_quality_score", ascending=False)

summary.columns = [
    "Company",
    "ROE %",
    "ROCE %",
    "Net Margin %",
    "Debt/Equity",
    "Revenue CAGR %",
    "Quality Score",
]

st.dataframe(summary, use_container_width=True, height=550, hide_index=True)

st.write("")

st.markdown("---")

st.markdown(
    """
<div style='text-align:center;color:#94A3B8;padding:15px;'>

Built with ❤️ using Streamlit • Plotly • SQLite • Pandas

</div>
""",
    unsafe_allow_html=True,
)

st.write("")

st.markdown("## 📌 Key Insights")

col1, col2 = st.columns(2)

with col1:

    highest_roe_company = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("return_on_equity_pct", ascending=False)
        .iloc[0]
    )

    st.success(f"""
### 🏆 Best ROE Company

**{highest_roe_company['company_name']}**

ROE : **{highest_roe_company['return_on_equity_pct']:.2f}%**
""")

    highest_growth_company = (
        latest.merge(companies, left_on="company_id", right_on="id")
        .sort_values("revenue_cagr_5yr", ascending=False)
        .iloc[0]
    )

    st.info(f"""
### 🚀 Highest Revenue Growth

**{highest_growth_company['company_name']}**

Revenue CAGR : **{highest_growth_company['revenue_cagr_5yr']:.2f}%**
""")

with col2:

    debtfree = latest[latest["debt_to_equity"] <= 0.05]

    st.metric("Debt Free Companies", len(debtfree))

    excellent = latest[latest["composite_quality_score"] >= 80]

    st.metric("Excellent Quality Companies", len(excellent))

    st.metric(
        "Average Quality Score", f"{latest['composite_quality_score'].mean():.2f}"
    )

st.write("")

st.markdown("---")

st.caption(
    "N100 Financial Intelligence Dashboard | Streamlit • Plotly • SQLite • Pandas"
)
