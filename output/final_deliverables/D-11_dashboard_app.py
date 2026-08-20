import streamlit as st

st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>

@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Manrope', sans-serif;
}

.home-wrapper {
    padding: 45px 20px 20px 20px;
}

.home-hero {
    background: linear-gradient(
        135deg,
        #0F766E 0%,
        #2563EB 55%,
        #7C3AED 100%
    );
    border-radius: 28px;
    padding: 55px 50px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.35);
    margin-bottom: 35px;
}

.home-title {
    color: white;
    font-size: 52px;
    font-weight: 800;
    margin: 0;
    line-height: 1.1;
}

.home-subtitle {
    color: #E0F2FE;
    font-size: 19px;
    margin-top: 18px;
    line-height: 1.6;
    max-width: 850px;
}

.home-badge {
    display: inline-block;
    background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.25);
    color: white;
    padding: 8px 16px;
    border-radius: 30px;
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 22px;
}

.section-title {
    color: white;
    font-size: 28px;
    font-weight: 750;
    margin-top: 25px;
    margin-bottom: 20px;
}

.info-card {
    background: #111827;
    border: 1px solid #1F2937;
    border-radius: 20px;
    padding: 25px;
    min-height: 165px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.20);
}

.info-icon {
    font-size: 32px;
    margin-bottom: 12px;
}

.info-title {
    color: #F8FAFC;
    font-size: 19px;
    font-weight: 700;
    margin-bottom: 8px;
}

.info-text {
    color: #94A3B8;
    font-size: 14px;
    line-height: 1.6;
}

.footer-box {
    margin-top: 45px;
    padding: 25px;
    text-align: center;
    border-top: 1px solid #1F2937;
    color: #64748B;
    font-size: 14px;
}

</style>
""",
    unsafe_allow_html=True,
)


st.markdown(
    """
<div class="home-wrapper">

<div class="home-hero">

<div class="home-badge">
📊 N100 FINANCIAL INTELLIGENCE
</div>

<div class="home-title">
Nifty 100 Analytics Dashboard
</div>

<div class="home-subtitle">
A comprehensive financial intelligence platform for analysing
Nifty 100 companies through financial ratios, profitability,
capital structure, sector performance and historical trends.
</div>

</div>

<div class="section-title">
🚀 Explore the Dashboard
</div>

</div>
""",
    unsafe_allow_html=True,
)


c1, c2, c3 = st.columns(3)

with c1:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">🏢</div>
        <div class="info-title">Company Profile</div>
        <div class="info-text">
            Explore detailed company information, financial
            ratios and key performance indicators.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

with c2:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">🔍</div>
        <div class="info-title">Smart Screener</div>
        <div class="info-text">
            Filter and identify companies using profitability,
            leverage and financial quality metrics.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

with c3:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">📈</div>
        <div class="info-title">Financial Trends</div>
        <div class="info-text">
            Analyse historical financial performance and
            understand how key ratios change over time.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )


st.write("")


c4, c5, c6 = st.columns(3)

with c4:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">🏭</div>
        <div class="info-title">Sector Analysis</div>
        <div class="info-text">
            Compare financial performance across different
            sectors of the Nifty 100 universe.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

with c5:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">🏦</div>
        <div class="info-title">Capital Analysis</div>
        <div class="info-text">
            Evaluate debt, leverage, capital efficiency and
            financial risk across companies.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

with c6:
    st.markdown(
        """
    <div class="info-card">
        <div class="info-icon">📑</div>
        <div class="info-title">Research Reports</div>
        <div class="info-text">
            Generate company-level research summaries with
            strengths, risks and important financial metrics.
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )


st.markdown(
    """
<div class="footer-box">

Use the <b>sidebar</b> to navigate between different
financial intelligence modules.

<br><br>

N100 Financial Intelligence • Data Analytics Project

</div>
""",
    unsafe_allow_html=True,
)
