import pandas as pd
import plotly.express as px
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Financial Trends",
    page_icon="📈",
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

background:linear-gradient(135deg,#2563EB,#0F766E);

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

<h1>📈 Financial Trends</h1>

<p>

Visualize the historical financial performance of Nifty 100 companies.

</p>

</div>

""",
    unsafe_allow_html=True,
)

companies = get_companies()
company_names = sorted(companies["company_name"].tolist())

selected_company = st.selectbox("🏢 Select Company", company_names)

company = companies[companies["company_name"] == selected_company].iloc[0]

company_id = company["id"]

profit_loss = get_pl(company_id)

balance_sheet = get_bs(company_id)

cash_flow = get_cf(company_id)
st.divider()


def prepare_statement(df):
    """Prepare statement."""
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    if "year" in df.columns:

        df = df[~df["year"].astype(str).str.contains("TTM", case=False, na=False)]

        df["year_num"] = df["year"].astype(str).str.extract(r"(\d{4})").astype(float)

        df = df.sort_values("year_num")

    return df


profit_loss = prepare_statement(profit_loss)

balance_sheet = prepare_statement(balance_sheet)

cash_flow = prepare_statement(cash_flow)


st.markdown("## 📑 Financial Statements")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("Profit & Loss Records", len(profit_loss))

with c2:
    st.metric("Balance Sheet Records", len(balance_sheet))

with c3:
    st.metric("Cash Flow Records", len(cash_flow))

st.divider()
st.markdown("## 💰 Revenue Trend")

if not profit_loss.empty:

    revenue_col = None

    possible_cols = [
        "sales",
        "revenue",
        "total_income",
        "income",
        "sales_cr",
        "revenue_cr",
    ]

    for col in possible_cols:
        if col in profit_loss.columns:
            revenue_col = col
            break

    if revenue_col:

        fig = px.line(
            profit_loss, x="year", y=revenue_col, markers=True, title="Revenue Growth"
        )

        fig.update_layout(
            height=450,
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            font_color="white",
            title_font_size=22,
            xaxis_title="Year",
            yaxis_title="Revenue",
            margin={"l": 20, "r": 20, "t": 50, "b": 20},
        )

        fig.update_traces(line={"width": 4, "color": "#3B82F6"}, marker={"size": 9})

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.warning("Revenue column not found.")

else:

    st.info("No Profit & Loss data available.")
st.divider()

left_chart, right_chart = st.columns(2)

with left_chart:

    st.markdown("## 📈 Net Profit Trend")

    profit_col = None

    possible_profit_cols = [
        "net_profit",
        "profit_after_tax",
        "pat",
        "netprofit",
        "profit",
    ]

    for col in possible_profit_cols:
        if col in profit_loss.columns:
            profit_col = col
            break

    if profit_col:

        fig = px.line(profit_loss, x="year", y=profit_col, markers=True)

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=420,
            xaxis_title="Year",
            yaxis_title="Net Profit",
        )

        fig.update_traces(line={"width": 4, "color": "#22C55E"}, marker={"size": 8})

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.info("Net Profit column not found.")


with right_chart:

    st.markdown("## 📊 EPS Trend")

    eps_col = None

    possible_eps_cols = ["eps", "earnings_per_share", "basic_eps"]

    for col in possible_eps_cols:
        if col in profit_loss.columns:
            eps_col = col
            break

    if eps_col:

        fig = px.bar(profit_loss, x="year", y=eps_col, text_auto=".2f")

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=420,
            xaxis_title="Year",
            yaxis_title="EPS",
        )

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.info("EPS column not found.")
    st.divider()

left_chart, right_chart = st.columns(2)

with left_chart:

    st.markdown("## 🏦 Net Worth Trend")

    networth_col = None

    possible_networth_cols = [
        "net_worth",
        "shareholders_funds",
        "shareholders_equity",
        "total_equity",
        "equity_share_capital",
    ]

    for col in possible_networth_cols:
        if col in balance_sheet.columns:
            networth_col = col
            break

    if networth_col:

        fig = px.area(balance_sheet, x="year", y=networth_col)

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=430,
            xaxis_title="Year",
            yaxis_title="Net Worth",
        )

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.info("Net Worth column not found.")


with right_chart:

    st.markdown("## 💸 Operating Cash Flow")

    cash_col = None

    possible_cash_cols = [
        "cash_from_operating_activity",
        "cash_from_operations",
        "operating_cash_flow",
        "cash_flow_from_operations",
        "net_cash_flow",
    ]

    for col in possible_cash_cols:
        if col in cash_flow.columns:
            cash_col = col
            break

    if cash_col:

        fig = px.bar(cash_flow, x="year", y=cash_col, text_auto=".2f")

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            height=430,
            xaxis_title="Year",
            yaxis_title="Cash Flow",
        )

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.info("Operating Cash Flow column not found.")
    st.divider()

st.markdown("## 📥 Download Financial Data")

download_df = profit_loss.copy()

csv = download_df.to_csv(index=False)

st.download_button(
    "⬇ Download Profit & Loss CSV",
    data=csv,
    file_name=f"{selected_company}_profit_loss.csv",
    mime="text/csv",
)
st.divider()

st.markdown("## 🌟 Financial Highlights")

c1, c2, c3 = st.columns(3)

with c1:

    if not profit_loss.empty and revenue_col:

        idx = profit_loss[revenue_col].idxmax()

        best = profit_loss.loc[idx]

        st.success(f"""
### 💰 Highest Revenue

**Year:** {best['year']}

**Value:** {best[revenue_col]:,.2f}
""")


with c2:

    if not profit_loss.empty and profit_col:

        idx = profit_loss[profit_col].idxmax()

        best = profit_loss.loc[idx]

        st.info(f"""
### 📈 Highest Profit

**Year:** {best['year']}

**Value:** {best[profit_col]:,.2f}
""")


with c3:

    if not profit_loss.empty and eps_col:

        idx = profit_loss[eps_col].idxmax()

        best = profit_loss.loc[idx]

        st.warning(f"""
### 🏆 Highest EPS

**Year:** {best['year']}

**Value:** {best[eps_col]:.2f}
""")
        st.divider()

st.markdown("## 📄 Profit & Loss Statement")

st.dataframe(profit_loss, use_container_width=True, hide_index=True)
st.divider()

st.markdown(
    """
<div style="text-align:center;padding:25px;color:#94A3B8;">

📈 Financial Trends Dashboard

Built using <b>Streamlit • Plotly • SQLite</b>

</div>
""",
    unsafe_allow_html=True,
)
