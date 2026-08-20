import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.db import *

st.set_page_config(
    page_title="Company Profile",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>

@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@300;400;500;600;700;800&display=swap');

html,
body,
[class*="css"]{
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

padding:32px;

border-radius:22px;

margin-bottom:25px;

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

.profile-card{

background:#111827;

border-radius:20px;

padding:22px;

border:1px solid #1F2937;

box-shadow:0 10px 25px rgba(0,0,0,.25);

}

div[data-testid="stMetric"]{

background:#111827;

border:1px solid #1F2937;

padding:15px;

border-radius:18px;

box-shadow:0 10px 25px rgba(0,0,0,.25);

}

</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="hero">

<h1>🏢 Company Profile</h1>

<p>
Detailed Financial Analysis of Nifty 100 Companies
</p>

</div>
""",
    unsafe_allow_html=True,
)

companies = get_companies()

company_names = sorted(companies["company_name"].tolist())

selected_company = st.selectbox("🔍 Search Company", company_names)

company = companies[companies["company_name"] == selected_company].iloc[0]

company_id = company["id"]

ratios = get_ratios(company_id)

pl = get_pl(company_id)

bs = get_bs(company_id)

cf = get_cf(company_id)

if not ratios.empty:

    ratios = ratios[~ratios["year"].astype(str).str.contains("TTM", case=False)]

    latest = ratios.iloc[-1]

else:

    latest = pd.Series(dtype="object")

roe = latest.get("return_on_equity_pct")

if pd.isna(roe):
    roe = company["roe_percentage"]

roce = latest.get("return_on_capital_employed_pct")

if pd.isna(roce):
    roce = company["roce_percentage"]

de = latest.get("debt_to_equity")
npm = latest.get("net_profit_margin_pct")
rev = latest.get("revenue_cagr_5yr")
quality = latest.get("composite_quality_score")

left, right = st.columns([1, 4])

with left:

    initials = ""

    for word in company["company_name"].split()[:2]:
        initials += word[0].upper()

    st.markdown(
        f"""
    <div style="
    width:170px;
    height:170px;
    border-radius:22px;
    background:linear-gradient(135deg,#2563EB,#7C3AED);
    display:flex;
    align-items:center;
    justify-content:center;
    color:white;
    font-size:60px;
    font-weight:800;
    margin:auto;
    box-shadow:0 12px 30px rgba(37,99,235,.40);
    ">
    {initials}
    </div>
    """,
        unsafe_allow_html=True,
    )

with right:

    st.markdown(f"## {company['company_name']}")

    st.write(company["about_company"])

    b1, b2, b3 = st.columns(3)

    with b1:
        st.link_button("🌐 Website", company["website"])

    with b2:
        st.link_button("📈 NSE", company["nse_profile"])

    with b3:
        st.link_button("🏦 BSE", company["bse_profile"])

st.divider()
st.markdown("## 📊 Financial Snapshot")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric("ROE", "N/A" if pd.isna(roe) else f"{roe:.2f}%")

with c2:
    st.metric("ROCE", "N/A" if pd.isna(roce) else f"{roce:.2f}%")

with c3:
    st.metric("Debt / Equity", "N/A" if pd.isna(de) else f"{de:.2f}")

st.write("")

c4, c5, c6 = st.columns(3)

with c4:
    st.metric("Net Profit Margin", "N/A" if pd.isna(npm) else f"{npm:.2f}%")

with c5:
    st.metric("Revenue CAGR (5Y)", "N/A" if pd.isna(rev) else f"{rev:.2f}%")

with c6:
    st.metric("Quality Score", "N/A" if pd.isna(quality) else f"{quality:.2f}")

st.write("")
st.divider()

st.markdown("## 📋 Company Information")

left, right = st.columns([1, 1])

with left:

    info_df = pd.DataFrame(
        {
            "Field": ["Face Value", "Book Value", "ROE (Company)", "ROCE (Company)"],
            "Value": [
                company["face_value"],
                company["book_value"],
                company["roe_percentage"],
                company["roce_percentage"],
            ],
        }
    )

    st.dataframe(info_df, use_container_width=True, hide_index=True)

with right:

    st.markdown("### 📌 Quick Summary")

    st.info(f"""
**Company:** {company['company_name']}

**Face Value:** {company['face_value']}

**Book Value:** {company['book_value']}

**ROE:** {company['roe_percentage']}%

**ROCE:** {company['roce_percentage']}%
""")

st.write("")
st.divider()
st.markdown("## 📈 Financial Performance")

left_chart, right_chart = st.columns(2)

with left_chart:

    st.markdown("#### Revenue vs Net Profit")

    revenue_col = None
    profit_col = None

    if not pl.empty:

        for col in pl.columns:

            c = col.lower()

            if revenue_col is None and ("sales" in c or "revenue" in c):
                revenue_col = col

            if profit_col is None and ("net" in c and "profit" in c):
                profit_col = col

        if revenue_col and profit_col:

            fig = go.Figure()

            fig.add_trace(
                go.Bar(
                    x=pl["year"],
                    y=pl[revenue_col],
                    name="Revenue",
                    marker_color="#3B82F6",
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=pl["year"],
                    y=pl[profit_col],
                    mode="lines+markers",
                    name="Net Profit",
                    line={"color": "#22C55E", "width": 4},
                    marker={"size": 8},
                )
            )

            fig.update_layout(
                template="plotly_dark",
                height=430,
                paper_bgcolor="#08111F",
                plot_bgcolor="#08111F",
                legend={"orientation": "h"},
                margin={"l": 20, "r": 20, "t": 30, "b": 20},
            )

            st.plotly_chart(fig, use_container_width=True)

        else:

            st.info("Revenue / Net Profit columns not found.")

    else:

        st.info("Profit & Loss data not available.")


with right_chart:

    st.markdown("#### ROE vs ROCE Trend")

    if not ratios.empty:

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=ratios["year"],
                y=ratios["return_on_equity_pct"],
                mode="lines+markers",
                name="ROE",
                line={"color": "#3B82F6", "width": 4},
            )
        )

        fig.add_trace(
            go.Scatter(
                x=ratios["year"],
                y=ratios["return_on_capital_employed_pct"],
                mode="lines+markers",
                name="ROCE",
                line={"color": "#F59E0B", "width": 4},
            )
        )

        fig.update_layout(
            template="plotly_dark",
            height=430,
            paper_bgcolor="#08111F",
            plot_bgcolor="#08111F",
            legend={"orientation": "h"},
            margin={"l": 20, "r": 20, "t": 30, "b": 20},
        )

        st.plotly_chart(fig, use_container_width=True)

    else:

        st.info("Financial ratio data unavailable.")
st.write("")
st.markdown("## 📊 Financial Ratio Trend")

ratio_options = [
    "return_on_equity_pct",
    "return_on_capital_employed_pct",
    "net_profit_margin_pct",
    "debt_to_equity",
    "revenue_cagr_5yr",
    "composite_quality_score",
]

available = [x for x in ratio_options if x in ratios.columns]

selected_ratio = st.selectbox("Select Ratio", available)

fig = px.line(ratios, x="year", y=selected_ratio, markers=True)

fig.update_traces(line_color="#06B6D4", line_width=4)

fig.update_layout(
    template="plotly_dark",
    height=420,
    paper_bgcolor="#08111F",
    plot_bgcolor="#08111F",
    margin={"l": 20, "r": 20, "t": 30, "b": 20},
)

st.plotly_chart(fig, use_container_width=True)

st.divider()
st.markdown("## 🟢 Strengths & Weaknesses")

pros_cons = pd.read_sql_query(
    """
    SELECT *
    FROM prosandcons
    WHERE company_id=?
    """,
    get_connection(),
    params=[company_id],
)

left, right = st.columns(2)

with left:

    st.success("### ✅ Strengths")

    if not pros_cons.empty:

        pros = str(pros_cons.iloc[0]["pros"]).split("|")

        for p in pros:

            if p.strip():

                st.markdown(f"- {p.strip()}")

    else:

        st.info("No strengths available.")


with right:

    st.error("### ❌ Weaknesses")

    if not pros_cons.empty:

        cons = str(pros_cons.iloc[0]["cons"]).split("|")

        for c in cons:

            if c.strip():

                st.markdown(f"- {c.strip()}")

    else:

        st.info("No weaknesses available.")

st.divider()
st.markdown("## 💰 Cash Flow Overview")

if not cf.empty:

    latest_cf = cf.iloc[-1]

    numeric_cols = []

    for col in cf.columns:

        if col not in ["company_id", "year"]:

            try:
                float(latest_cf[col])
                numeric_cols.append(col)
            except (TypeError, ValueError):
                pass

    if numeric_cols:

        show_cols = numeric_cols[:5]

        cols = st.columns(len(show_cols))

        for i, col in enumerate(show_cols):

            cols[i].metric(col.replace("_", " ").title(), f"{latest_cf[col]:,.2f}")

    st.dataframe(cf, use_container_width=True, hide_index=True)

else:

    st.info("Cash Flow data unavailable.")

st.divider()
st.markdown("## 🏦 Balance Sheet")

if not bs.empty:

    latest_bs = bs.iloc[-1]

    numeric_cols = []

    for col in bs.columns:

        if col not in ["company_id", "year"]:

            try:
                float(latest_bs[col])
                numeric_cols.append(col)
            except (TypeError, ValueError):
                pass

    if numeric_cols:

        cols = st.columns(min(5, len(numeric_cols)))

        for i, col in enumerate(numeric_cols[:5]):

            cols[i].metric(col.replace("_", " ").title(), f"{latest_bs[col]:,.2f}")

    st.dataframe(bs, use_container_width=True, hide_index=True)

else:

    st.info("Balance Sheet unavailable.")

st.divider()
st.markdown("## ⭐ Financial Health Score")

score = 0 if pd.isna(quality) else quality

fig = go.Figure(
    go.Indicator(
        mode="gauge+number",
        value=score,
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#2563EB"},
            "steps": [
                {"range": [0, 40], "color": "#EF4444"},
                {"range": [40, 70], "color": "#F59E0B"},
                {"range": [70, 100], "color": "#22C55E"},
            ],
        },
    )
)

fig.update_layout(
    template="plotly_dark", height=350, paper_bgcolor="#08111F", plot_bgcolor="#08111F"
)

st.plotly_chart(fig, use_container_width=True)
st.divider()

st.markdown(
    """
<div style='text-align:center;color:#94A3B8;padding:15px;'>

Built with ❤️ using Streamlit • Plotly • SQLite

N100 Financial Intelligence Dashboard

</div>
""",
    unsafe_allow_html=True,
)
