import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Peer Comparison",
    page_icon="📊",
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

background:linear-gradient(135deg,#2563EB,#7C3AED);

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

</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """

<div class="hero">

<h1>📊 Peer Comparison</h1>

<p>

Compare multiple Nifty 100 companies side-by-side using financial ratios and performance metrics.

</p>

</div>

""",
    unsafe_allow_html=True,
)


companies = get_companies()

ratios = get_all_ratios()

ratios = ratios[~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)]

ratios["year_num"] = ratios["year"].astype(str).str.extract(r"(\d{4})").astype(float)

ratios = ratios.sort_values(["company_id", "year_num"])

latest = ratios.groupby("company_id").tail(1)

df = latest.merge(companies, left_on="company_id", right_on="id", how="left")

df["return_on_equity_pct"] = df["return_on_equity_pct"].fillna(df["roe_percentage"])

df["return_on_capital_employed_pct"] = df["return_on_capital_employed_pct"].fillna(
    df["roce_percentage"]
)

df = df[df["return_on_equity_pct"].between(0, 200)]

df = df[df["return_on_capital_employed_pct"].between(0, 200)]
st.markdown("## 🏢 Select Companies")

company_names = sorted(df["company_name"].dropna().unique().tolist())

selected_companies = st.multiselect(
    "Choose 2 to 5 companies",
    options=company_names,
    default=company_names[:2],
    max_selections=5,
)

if len(selected_companies) < 2:

    st.warning("Please select at least 2 companies to compare.")

    st.stop()

comparison_df = df[df["company_name"].isin(selected_companies)].copy()

st.divider()
st.markdown("## 📋 Comparison Table")

columns = [
    "company_name",
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "debt_to_equity",
    "net_profit_margin_pct",
    "revenue_cagr_5yr",
    "composite_quality_score",
]

columns = [c for c in columns if c in comparison_df.columns]

table = comparison_df[columns].copy()

table = table.rename(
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

st.dataframe(table, use_container_width=True, hide_index=True)
st.divider()

st.markdown("## 🎯 Financial Radar Comparison")

metrics = {
    "ROE": "return_on_equity_pct",
    "ROCE": "return_on_capital_employed_pct",
    "Net Profit": "net_profit_margin_pct",
    "Revenue CAGR": "revenue_cagr_5yr",
    "Quality": "composite_quality_score",
}

available_metrics = {k: v for k, v in metrics.items() if v in comparison_df.columns}

fig = go.Figure()

for _, row in comparison_df.iterrows():

    values = []

    labels = []

    for label, column in available_metrics.items():

        value = row[column]

        if pd.isna(value):
            value = 0

        values.append(float(value))
        labels.append(label)

    values.append(values[0])
    labels.append(labels[0])

    fig.add_trace(
        go.Scatterpolar(r=values, theta=labels, fill="toself", name=row["company_name"])
    )

fig.update_layout(
    template="plotly_dark",
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    height=650,
    polar={"radialaxis": {"visible": True, "range": [0, 100]}},
    legend={"orientation": "h", "y": -0.15},
)

st.plotly_chart(fig, use_container_width=True)
st.divider()

st.markdown("## 📊 Financial Metrics Comparison")

left_chart, right_chart = st.columns(2)

with left_chart:

    fig = px.bar(
        comparison_df,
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
        comparison_df,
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
    left_chart, right_chart = st.columns(2)

if "revenue_cagr_5yr" in comparison_df.columns:

    with left_chart:

        fig = px.bar(
            comparison_df,
            x="company_name",
            y="revenue_cagr_5yr",
            color="company_name",
            text_auto=".2f",
        )

        fig.update_layout(
            title="Revenue CAGR",
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            showlegend=False,
            height=450,
            xaxis_title="",
            yaxis_title="%",
        )

        st.plotly_chart(fig, use_container_width=True)


if "composite_quality_score" in comparison_df.columns:

    with right_chart:

        fig = px.bar(
            comparison_df,
            x="company_name",
            y="composite_quality_score",
            color="company_name",
            text_auto=".2f",
        )

        fig.update_layout(
            title="Quality Score",
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            showlegend=False,
            height=450,
            xaxis_title="",
            yaxis_title="Score",
        )

        st.plotly_chart(fig, use_container_width=True)
        st.divider()

st.markdown("## 🏆 Winner Analysis")

c1, c2, c3, c4 = st.columns(4)

if len(comparison_df):

    roe_winner = comparison_df.loc[comparison_df["return_on_equity_pct"].idxmax()]

    roce_winner = comparison_df.loc[
        comparison_df["return_on_capital_employed_pct"].idxmax()
    ]

    quality_winner = comparison_df.loc[
        comparison_df["composite_quality_score"].idxmax()
    ]

    if "debt_to_equity" in comparison_df.columns:

        debt_df = comparison_df.dropna(subset=["debt_to_equity"])

        if len(debt_df):

            debt_winner = debt_df.loc[debt_df["debt_to_equity"].idxmin()]

        else:

            debt_winner = None

with c1:

    st.success(f"""
### 🥇 Highest ROE

{roe_winner['company_name']}

**{roe_winner['return_on_equity_pct']:.2f}%**
""")

with c2:

    st.info(f"""
### 🥇 Highest ROCE

{roce_winner['company_name']}

**{roce_winner['return_on_capital_employed_pct']:.2f}%**
""")

with c3:

    if debt_winner is not None:

        st.warning(f"""
### 🥇 Lowest Debt

{debt_winner['company_name']}

**{debt_winner['debt_to_equity']:.2f}**
""")

with c4:

    st.success(f"""
### ⭐ Best Quality

{quality_winner['company_name']}

**{quality_winner['composite_quality_score']:.2f}**
""")
    st.divider()

st.markdown("## 📥 Export Comparison")

export_table = table.copy()

csv = export_table.to_csv(index=False)

st.download_button(
    "⬇ Download Comparison CSV", csv, file_name="peer_comparison.csv", mime="text/csv"
)
st.divider()

st.markdown("## 📌 Summary")

st.info(f"""
You are currently comparing **{len(comparison_df)}** companies.

The comparison includes:

- ROE
- ROCE
- Debt / Equity
- Revenue CAGR
- Net Profit Margin
- Quality Score

Use the radar chart and comparison charts above to identify the strongest company across multiple financial parameters.
""")
st.divider()

st.markdown(
    """
<div style="text-align:center;color:#94A3B8;padding:20px;">

Built with ❤️ using Streamlit • Plotly • SQLite

<b>N100 Financial Intelligence Dashboard</b>

</div>
""",
    unsafe_allow_html=True,
)
