import pandas as pd
import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Stock Screener",
    page_icon="📊",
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
    background:linear-gradient(135deg,#0F766E,#2563EB);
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
<h1>📊 Smart Stock Screener</h1>
<p>
Filter and discover the best performing Nifty 100 companies using financial ratios.
</p>
</div>
""",
    unsafe_allow_html=True,
)


companies = get_companies()
ratios = get_all_ratios()
sectors = get_sectors()
ratios = ratios.copy()

ratios = ratios[~ratios["year"].astype(str).str.contains("TTM", case=False, na=False)]

ratios["year_num"] = ratios["year"].astype(str).str.extract(r"(\d{4})").astype(float)

ratios = ratios.sort_values(["company_id", "year_num"])

latest = ratios.groupby("company_id", as_index=False).tail(1)

df = latest.merge(companies, left_on="company_id", right_on="id", how="left")

if not sectors.empty:
    df = df.merge(sectors, on="company_id", how="left")

df["return_on_equity_pct"] = df["return_on_equity_pct"].fillna(df["roe_percentage"])

df["return_on_capital_employed_pct"] = df["return_on_capital_employed_pct"].fillna(
    df["roce_percentage"]
)

numeric_cols = [
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "debt_to_equity",
    "net_profit_margin_pct",
    "revenue_cagr_5yr",
    "composite_quality_score",
]

for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

df = df[
    (df["return_on_equity_pct"].isna()) | (df["return_on_equity_pct"].between(0, 200))
]

df = df[
    (df["return_on_capital_employed_pct"].isna())
    | (df["return_on_capital_employed_pct"].between(0, 200))
]

df = df.reset_index(drop=True)
st.sidebar.header("⚙️ Filters")

search = st.sidebar.text_input("🔍 Search Company")

sector_column = None

possible_sector_columns = ["broad_sector", "sector", "industry"]

for col in possible_sector_columns:

    if col in df.columns:

        sector_column = col

        break

if sector_column:

    sectors = ["All"] + sorted(df[sector_column].dropna().unique().tolist())

    selected_sector = st.sidebar.selectbox("Sector", sectors)

else:

    selected_sector = "All"

roe = st.sidebar.slider("Minimum ROE", 0, 100, 15)

roce = st.sidebar.slider("Minimum ROCE", 0, 100, 15)

debt = st.sidebar.slider("Maximum Debt/Equity", 0.0, 5.0, 2.0)

quality = st.sidebar.slider("Minimum Quality Score", 0, 100, 50)
filtered_df = df.copy()

if search:

    filtered_df = filtered_df[
        filtered_df["company_name"].str.contains(search, case=False, na=False)
    ]

if sector_column and selected_sector != "All":

    filtered_df = filtered_df[filtered_df[sector_column] == selected_sector]

filtered_df = filtered_df[filtered_df["return_on_equity_pct"] >= roe]

filtered_df = filtered_df[filtered_df["return_on_capital_employed_pct"] >= roce]

if "debt_to_equity" in filtered_df.columns:

    filtered_df = filtered_df[
        (filtered_df["debt_to_equity"].isna()) | (filtered_df["debt_to_equity"] <= debt)
    ]

if "composite_quality_score" in filtered_df.columns:

    filtered_df = filtered_df[
        (filtered_df["composite_quality_score"].isna())
        | (filtered_df["composite_quality_score"] >= quality)
    ]
st.markdown("## 📋 Matching Companies")

st.info(f"Found **{len(filtered_df)}** companies matching your filters.")

st.divider()
columns_to_show = [
    "company_name",
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "debt_to_equity",
    "net_profit_margin_pct",
    "revenue_cagr_5yr",
    "composite_quality_score",
]

if sector_column:
    columns_to_show.insert(1, sector_column)

columns_to_show = [col for col in columns_to_show if col in filtered_df.columns]

table_df = filtered_df[columns_to_show].copy()

table_df = table_df.rename(
    columns={
        "company_name": "Company",
        "return_on_equity_pct": "ROE %",
        "return_on_capital_employed_pct": "ROCE %",
        "debt_to_equity": "Debt/Equity",
        "net_profit_margin_pct": "Net Profit %",
        "revenue_cagr_5yr": "Revenue CAGR %",
        "composite_quality_score": "Quality Score",
        sector_column: "Sector" if sector_column else "",
    }
)
st.dataframe(table_df, use_container_width=True, hide_index=True)
st.write("")
st.divider()
st.markdown("## 📈 Financial Visualization")

left_chart, right_chart = st.columns(2)

with left_chart:

    if (
        "debt_to_equity" in filtered_df.columns
        and "return_on_equity_pct" in filtered_df.columns
    ):

        scatter_df = filtered_df.copy()

        scatter_df = scatter_df.dropna(
            subset=["debt_to_equity", "return_on_equity_pct"]
        )

        fig = px.scatter(
            scatter_df,
            x="debt_to_equity",
            y="return_on_equity_pct",
            hover_name="company_name",
            color="composite_quality_score",
            size="composite_quality_score",
            color_continuous_scale="Viridis",
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=500,
            xaxis_title="Debt / Equity",
            yaxis_title="ROE %",
        )

        st.plotly_chart(fig, use_container_width=True)

with right_chart:

    if sector_column:

        sector_count = (
            filtered_df.groupby(sector_column).size().reset_index(name="Companies")
        )

        fig = px.pie(sector_count, names=sector_column, values="Companies", hole=0.55)

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=500,
        )

        st.plotly_chart(fig, use_container_width=True)
st.write("")
st.divider()

csv = table_df.to_csv(index=False)

st.download_button(
    "⬇ Download Screened Companies",
    data=csv,
    file_name="screened_companies.csv",
    mime="text/csv",
)
st.write("")
st.divider()

st.markdown("## 🏆 Top Performing Companies")

top_df = filtered_df.copy()

sort_column = "composite_quality_score"

if sort_column not in top_df.columns:
    sort_column = "return_on_equity_pct"

top_df = top_df.sort_values(sort_column, ascending=False).head(10)

cols = st.columns(2)

for i, (_, row) in enumerate(top_df.iterrows()):

    col = cols[i % 2]

    with col:

        st.container(border=True)

        st.markdown(f"### {row['company_name']}")

        if sector_column:
            st.caption(f"🏭 {row[sector_column]}")

        c1, c2, c3 = st.columns(3)

        with c1:

            roe = row.get("return_on_equity_pct", None)

            st.metric("ROE", "N/A" if pd.isna(roe) else f"{roe:.2f}%")

        with c2:

            roce = row.get("return_on_capital_employed_pct", None)

            st.metric("ROCE", "N/A" if pd.isna(roce) else f"{roce:.2f}%")

        with c3:

            quality = row.get("composite_quality_score", None)

            st.metric("Quality", "N/A" if pd.isna(quality) else f"{quality:.2f}")

        st.write("")
        st.divider()

st.markdown("## 📌 Dashboard Summary")

c1, c2, c3 = st.columns(3)

with c1:

    st.success(f"""
### 📦 Companies

{len(filtered_df)}

Companies matched your filters.
""")

with c2:

    best_company = top_df.iloc[0]["company_name"] if len(top_df) else "-"

    st.info(f"""
### ⭐ Best Company

{best_company}
""")

with c3:

    avg_quality = filtered_df["composite_quality_score"].mean()

    st.warning(f"""
### 📊 Avg Quality

{avg_quality:.2f}
""")
    st.write("")
st.divider()

st.markdown(
    """
<div style="text-align:center;color:#94A3B8;padding:20px;font-size:15px;">

Built with ❤️ using Streamlit • Plotly • SQLite

N100 Financial Intelligence Dashboard

</div>
""",
    unsafe_allow_html=True,
)
