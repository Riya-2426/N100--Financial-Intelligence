import pandas as pd
import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Sector Analysis",
    page_icon="🏭",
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

background:linear-gradient(135deg,#059669,#2563EB);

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

<h1>🏭 Sector Analysis</h1>

<p>

Analyze companies sector-wise using financial ratios and quality metrics.

</p>

</div>

""",
    unsafe_allow_html=True,
)

companies = get_companies()

ratios = get_all_ratios()

sectors = get_sectors()
ratios = ratios[~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)]

ratios["year_num"] = ratios["year"].astype(str).str.extract(r"(\d{4})").astype(float)

latest = ratios.sort_values("year_num").groupby("company_id").tail(1)

df = latest.merge(companies, left_on="company_id", right_on="id", how="left")

df = df.merge(sectors, on="company_id", how="left")

df["return_on_equity_pct"] = df["return_on_equity_pct"].fillna(df["roe_percentage"])

df["return_on_capital_employed_pct"] = df["return_on_capital_employed_pct"].fillna(
    df["roce_percentage"]
)

df = df[df["return_on_equity_pct"].between(0, 200)]

df = df[df["return_on_capital_employed_pct"].between(0, 200)]

sector_column = None

for col in ["sector", "broad_sector", "industry"]:
    if col in df.columns:
        sector_column = col
        break

if sector_column is None:

    st.error("Sector column not found.")

    st.stop()

sector_list = sorted(df[sector_column].dropna().unique().tolist())

selected_sector = st.selectbox("🏭 Select Sector", sector_list)

sector_df = df[df[sector_column] == selected_sector].copy()

st.divider()
companies_count = len(sector_df)

avg_roe = sector_df["return_on_equity_pct"].mean()

avg_roce = sector_df["return_on_capital_employed_pct"].mean()

avg_quality = None

if "composite_quality_score" in sector_df.columns:

    avg_quality = sector_df["composite_quality_score"].mean()

st.markdown("## 📦 Sector Overview")

c1, c2, c3, c4 = st.columns(4)

with c1:

    st.metric("Companies", companies_count)

with c2:

    st.metric("Average ROE", f"{avg_roe:.2f}%")

with c3:

    st.metric("Average ROCE", f"{avg_roce:.2f}%")

with c4:

    if avg_quality is not None and not pd.isna(avg_quality):

        st.metric("Average Quality", f"{avg_quality:.2f}")

    else:

        st.metric("Average Quality", "N/A")

st.divider()
st.markdown("## 📋 Companies in Sector")

table_columns = [
    "company_name",
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "debt_to_equity",
    "net_profit_margin_pct",
    "revenue_cagr_5yr",
    "composite_quality_score",
]

table_columns = [c for c in table_columns if c in sector_df.columns]

table_df = sector_df[table_columns].copy()

table_df = table_df.rename(
    columns={
        "company_name": "Company",
        "return_on_equity_pct": "ROE %",
        "return_on_capital_employed_pct": "ROCE %",
        "debt_to_equity": "Debt/Equity",
        "net_profit_margin_pct": "Net Profit %",
        "revenue_cagr_5yr": "Revenue CAGR %",
        "composite_quality_score": "Quality Score",
    }
)

st.dataframe(table_df, use_container_width=True, hide_index=True)

st.divider()
st.markdown("## 📊 Sector Performance")

left_chart, right_chart = st.columns(2)

with left_chart:

    fig = px.bar(
        sector_df,
        x="company_name",
        y="return_on_equity_pct",
        color="company_name",
        text_auto=".2f",
    )

    fig.update_layout(
        title="ROE Comparison",
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#08111F",
        showlegend=False,
        height=450,
        xaxis_title="",
        yaxis_title="ROE %",
    )

    st.plotly_chart(fig, use_container_width=True)


with right_chart:

    fig = px.bar(
        sector_df,
        x="company_name",
        y="return_on_capital_employed_pct",
        color="company_name",
        text_auto=".2f",
    )

    fig.update_layout(
        title="ROCE Comparison",
        template="plotly_dark",
        paper_bgcolor="#08111F",
        plot_bgcolor="#08111F",
        showlegend=False,
        height=450,
        xaxis_title="",
        yaxis_title="ROCE %",
    )

    st.plotly_chart(fig, use_container_width=True)
    st.divider()

st.markdown("## 🥧 Company Distribution")

distribution = sector_df["company_name"].value_counts().reset_index()

distribution.columns = ["Company", "Count"]

fig = px.pie(distribution, names="Company", values="Count", hole=0.55)

fig.update_layout(
    template="plotly_dark", paper_bgcolor="#08111F", plot_bgcolor="#08111F", height=550
)

st.plotly_chart(fig, use_container_width=True)
st.divider()

st.markdown("## 🏆 Sector Leaders")

c1, c2, c3 = st.columns(3)

roe_winner = sector_df.loc[sector_df["return_on_equity_pct"].idxmax()]

roce_winner = sector_df.loc[sector_df["return_on_capital_employed_pct"].idxmax()]

quality_winner = None

if (
    "composite_quality_score" in sector_df.columns
    and sector_df["composite_quality_score"].notna().any()
):

    quality_winner = sector_df.loc[sector_df["composite_quality_score"].idxmax()]

with c1:

    st.success(f"""
### 🥇 Highest ROE

**{roe_winner['company_name']}**

ROE : **{roe_winner['return_on_equity_pct']:.2f}%**
""")

with c2:

    st.info(f"""
### 🥇 Highest ROCE

**{roce_winner['company_name']}**

ROCE : **{roce_winner['return_on_capital_employed_pct']:.2f}%**
""")

with c3:

    if quality_winner is not None:

        st.warning(f"""
### ⭐ Best Quality

**{quality_winner['company_name']}**

Score : **{quality_winner['composite_quality_score']:.2f}**
""")
        st.divider()

st.markdown("## 📥 Export Sector Data")

csv = table_df.to_csv(index=False)

st.download_button(
    "⬇ Download Sector Companies",
    data=csv,
    file_name=f"{selected_sector}_companies.csv",
    mime="text/csv",
)
st.divider()

st.markdown("## 📌 Sector Summary")

st.info(f"""

### {selected_sector}

📦 Companies : **{companies_count}**

📈 Average ROE : **{avg_roe:.2f}%**

📈 Average ROCE : **{avg_roce:.2f}%**

⭐ Average Quality : **{"N/A" if avg_quality is None or pd.isna(avg_quality) else f"{avg_quality:.2f}"}**

""")
st.divider()

st.markdown(
    """
<div style="text-align:center;padding:20px;color:#94A3B8;">

🏭 Sector Analysis Dashboard

Built using <b>Streamlit • Plotly • SQLite</b>

</div>
""",
    unsafe_allow_html=True,
)
