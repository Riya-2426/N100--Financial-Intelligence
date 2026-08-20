from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


BASE_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_FILE = DOCS_DIR / "analyst_guide.pdf"


def add_page_number(canvas, document):
    """Add the page number and project name to each PDF page."""
    canvas.saveState()

    width, height = A4

    canvas.setFont("Helvetica", 8)
    canvas.drawString(
        0.65 * inch,
        0.4 * inch,
        "N100 Financial Intelligence",
    )

    canvas.drawRightString(
        width - 0.65 * inch,
        0.4 * inch,
        f"Page {document.page}",
    )

    canvas.restoreState()


def make_styles():
    """Create the paragraph styles used by the analyst guide."""
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="GuideTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=31,
            alignment=TA_CENTER,
            spaceAfter=20,
        )
    )

    styles.add(
        ParagraphStyle(
            name="GuideSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=18,
            alignment=TA_CENTER,
            spaceAfter=14,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Chapter",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=24,
            spaceBefore=8,
            spaceAfter=15,
        )
    )

    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            spaceBefore=10,
            spaceAfter=7,
        )
    )

    styles.add(
        ParagraphStyle(
            name="BodyGuide",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.7,
            leading=14,
            spaceAfter=7,
        )
    )

    styles.add(
        ParagraphStyle(
            name="BulletGuide",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            leftIndent=15,
            firstLineIndent=-8,
            spaceAfter=4,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallGuide",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            spaceAfter=5,
        )
    )

    return styles


def p(text, styles):
    """Create a normal guide paragraph."""
    return Paragraph(text, styles["BodyGuide"])


def bullet(text, styles):
    """Create a bullet paragraph."""
    return Paragraph(f"• {text}", styles["BulletGuide"])


def heading(text, styles):
    """Create a chapter heading."""
    return Paragraph(text, styles["Chapter"])


def section(text, styles):
    """Create a section heading."""
    return Paragraph(text, styles["Section"])


def code_block(text, styles):
    """Create a formatted command/code block."""
    return Preformatted(
        text.strip(),
        ParagraphStyle(
            name="CodeBlock",
            fontName="Courier",
            fontSize=7.8,
            leading=10,
            leftIndent=8,
            rightIndent=8,
            spaceBefore=5,
            spaceAfter=9,
            backColor=colors.HexColor("#F3F4F6"),
            borderColor=colors.HexColor("#D1D5DB"),
            borderWidth=0.5,
            borderPadding=7,
        ),
    )


def make_table(data, widths=None):
    """Create a styled table for the guide."""
    table = Table(data, colWidths=widths, repeatRows=1)

    table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#1F2937"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (-1, -1),
                    "Helvetica",
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#D1D5DB"),
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
            ]
        )
    )

    return table


def build_document():
    """Build the complete analyst guide PDF."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    styles = make_styles()

    doc = SimpleDocTemplate(
        str(OUTPUT_FILE),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="N100 Financial Intelligence - Analyst Guide",
        author="N100 Financial Intelligence",
    )

    story = []

    # ============================================================
    # PAGE 1 — TITLE
    # ============================================================

    story.append(Spacer(1, 1.2 * inch))

    story.append(
        Paragraph(
            "N100 Financial Intelligence",
            styles["GuideTitle"],
        )
    )

    story.append(
        Paragraph(
            "Analyst Guide",
            styles["GuideTitle"],
        )
    )

    story.append(
        Paragraph(
            "Streamlit Dashboard • Financial Analytics • Smart Screener • REST API • Reports",
            styles["GuideSubtitle"],
        )
    )

    story.append(Spacer(1, 0.4 * inch))

    story.append(
        p(
            "<b>Purpose:</b> This guide explains how analysts can use, operate, "
            "and troubleshoot the N100 Financial Intelligence platform. The "
            "system combines financial data ingestion, validation, KPI "
            "calculation, screening, peer comparison, sector analysis, "
            "portfolio analytics, reports, and an API.",
            styles,
        )
    )

    story.append(Spacer(1, 0.3 * inch))

    story.append(
        make_table(
            [
                ["Component", "Purpose"],
                ["ETL", "Load, clean, normalize and validate financial data"],
                ["Analytics", "Calculate financial KPIs and intelligence"],
                ["Screener", "Filter and rank companies"],
                ["Dashboard", "Interactive analyst interface"],
                ["API", "Programmatic access to analytics"],
                ["Reports", "PDF and portfolio reporting"],
            ],
            [1.4 * inch, 4.8 * inch],
        )
    )

    story.append(Spacer(1, 0.4 * inch))

    story.append(
        Paragraph(
            "Version: Final Day 44 Documentation",
            styles["GuideSubtitle"],
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 2 — PROJECT OVERVIEW
    # ============================================================

    story.append(heading("1. Project Overview", styles))

    story.append(
        p(
            "N100 Financial Intelligence is an analyst-oriented financial "
            "intelligence platform built around a validated SQLite database "
            "containing company, financial statement, market, peer, document "
            "and KPI information.",
            styles,
        )
    )

    story.append(section("1.1 System Architecture", styles))

    story.append(
        make_table(
            [
                ["Layer", "Main responsibility"],
                ["Raw Data", "Excel and supporting source files"],
                ["ETL", "Loading, normalization and validation"],
                ["Database", "SQLite financial data store"],
                ["Analytics", "Ratios, CAGR, cash flow, valuation and peers"],
                ["Screener", "Financial filtering and ranking"],
                ["API", "FastAPI endpoints for programmatic access"],
                ["Dashboard", "Streamlit analyst interface"],
                ["Reports", "Tearsheets, portfolio and sector reports"],
            ],
            [1.5 * inch, 4.7 * inch],
        )
    )

    story.append(section("1.2 Core Capabilities", styles))

    for item in [
        "Financial statement analysis.",
        "Profitability, leverage and efficiency ratios.",
        "Revenue, PAT and EPS CAGR calculations.",
        "Free cash flow and cash-flow quality analysis.",
        "Capital allocation classification.",
        "Peer-group comparison and percentile analysis.",
        "Valuation metrics.",
        "Interactive company screening.",
        "Sector and portfolio analytics.",
        "REST API access.",
        "PDF report generation.",
    ]:
        story.append(bullet(item, styles))

    story.append(section("1.3 Important Project Directories", styles))

    story.append(
        make_table(
            [
                ["Directory", "Purpose"],
                ["data/raw", "Original input files"],
                ["db", "SQLite database"],
                ["src/etl", "Data ingestion and validation"],
                ["src/analytics", "Financial calculations"],
                ["src/api", "FastAPI application"],
                ["src/dashboard", "Streamlit application"],
                ["src/screener", "Screener engine"],
                ["tests", "Automated tests"],
                ["output", "Generated analytics and reports"],
                ["docs", "Documentation"],
            ],
            [1.8 * inch, 4.4 * inch],
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 3 — SETUP
    # ============================================================

    story.append(heading("2. Installation and Setup", styles))

    story.append(section("2.1 Open the Project", styles))

    story.append(
        p(
            "Open PowerShell in the project root. All commands in this guide "
            "assume that the current directory is the N100 Financial "
            "Intelligence project directory.",
            styles,
        )
    )

    code = r"""
cd "C:\Users\HP\OneDrive\Desktop\N100 Financial Intelligence"
"""
    story.append(code_block(code, styles))

    story.append(section("2.2 Activate the Virtual Environment", styles))

    story.append(
        p(
            "Use the project's virtual environment before running Python "
            "commands. This ensures that the correct versions of FastAPI, "
            "Streamlit, pandas, pytest and other packages are used.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
.\venv\Scripts\Activate.ps1
""",
            styles,
        )
    )

    story.append(section("2.3 Install Dependencies", styles))

    story.append(
        code_block(
            r"""
python -m pip install -r requirements.txt
""",
            styles,
        )
    )

    story.append(section("2.4 Verify Python", styles))

    story.append(
        code_block(
            r"""
python --version
python -m pip --version
""",
            styles,
        )
    )

    story.append(section("2.5 Database", styles))

    story.append(
        p(
            "The main SQLite database is stored at "
            "<b>db/nifty100.db</b>. It contains normalized financial "
            "information used by the analytics, API and dashboard layers.",
            styles,
        )
    )

    story.append(section("2.6 Configuration", styles))

    story.append(
        p(
            "The project uses configuration files and environment settings "
            "for paths and runtime behavior. When troubleshooting, verify "
            "that database and output paths point to the project directory.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 4 — ETL
    # ============================================================

    story.append(heading("3. Running the ETL Pipeline", styles))

    story.append(
        p(
            "The ETL pipeline converts raw financial files into validated "
            "records in the SQLite database. The pipeline is important because "
            "all downstream analytics depend on consistent data.",
            styles,
        )
    )

    story.append(section("3.1 ETL Flow", styles))

    story.append(
        code_block(
            r"""
Raw Excel Files
       |
       v
Excel Loader
       |
       v
Normalization
       |
       v
Data Quality Validation
       |
       v
SQLite Database
       |
       v
Analytics / API / Dashboard
""",
            styles,
        )
    )

    story.append(section("3.2 Run Data Loading", styles))

    story.append(
        code_block(
            r"""
python -m src.etl.load_data
""",
            styles,
        )
    )

    story.append(section("3.3 Data Quality Validation", styles))

    story.append(
        p(
            "The validator checks structural and financial consistency. "
            "Examples include duplicate records, invalid foreign keys, "
            "balance-sheet inconsistencies, invalid URLs, invalid financial "
            "values and other data-quality conditions.",
            styles,
        )
    )

    story.append(
        make_table(
            [
                ["Rule family", "Example"],
                ["Primary key", "Duplicate identifiers"],
                ["Company-year", "Duplicate company/year records"],
                ["Foreign key", "Unknown company references"],
                ["Financial", "Negative sales or invalid ratios"],
                ["URL", "Invalid document or website URL"],
                ["Market data", "Invalid stock price"],
            ],
            [1.7 * inch, 4.5 * inch],
        )
    )

    story.append(section("3.4 Verify the Database", styles))

    story.append(
        code_block(
            r"""
python -c "import sqlite3; c=sqlite3.connect('db/nifty100.db'); print(c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()); c.close()"
""",
            styles,
        )
    )

    story.append(
        p(
            "Do not manually modify the production database unless the "
            "change is part of the project's controlled data workflow.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 5 — DASHBOARD
    # ============================================================

    story.append(heading("4. Streamlit Dashboard", styles))

    story.append(section("4.1 Start the Dashboard", styles))

    story.append(
        code_block(
            r"""
streamlit run src/dashboard/app.py
""",
            styles,
        )
    )

    story.append(
        p(
            "Streamlit opens the analyst interface in a browser. If it does "
            "not open automatically, use the local URL printed in the terminal.",
            styles,
        )
    )

    story.append(section("4.2 Dashboard Navigation", styles))

    story.append(
        make_table(
            [
                ["Screen", "What the analyst uses it for"],
                ["Home", "Market and system overview"],
                ["Profile", "Individual company analysis"],
                ["Screener", "Filter and rank companies"],
                ["Peers", "Compare companies with peer groups"],
                ["Trends", "Analyze historical financial trends"],
                ["Sector", "Analyze sector-level performance"],
                ["Capital", "Review capital allocation behavior"],
                ["Reports", "Generate and access reports"],
            ],
            [1.2 * inch, 5.0 * inch],
        )
    )

    story.append(section("4.3 Home Screen", styles))

    for item in [
        "Review the overall platform status.",
        "Understand the available analytics modules.",
        "Use the navigation controls to move to detailed screens.",
        "Confirm that the application has loaded successfully.",
    ]:
        story.append(bullet(item, styles))

    story.append(section("4.4 Analyst Workflow", styles))

    story.append(
        code_block(
            r"""
Home
  |
  +--> Profile --> Company details
  |
  +--> Screener --> Shortlist
  |
  +--> Peers --> Relative comparison
  |
  +--> Trends --> Historical analysis
  |
  +--> Sector --> Sector context
  |
  +--> Reports --> Export analysis
""",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 6 — SCREENER
    # ============================================================

    story.append(heading("5. Smart Stock Screener", styles))

    story.append(
        p(
            "The Smart Screener is designed to narrow the N100 universe "
            "using financial quality, growth, leverage and cash-flow criteria.",
            styles,
        )
    )

    story.append(section("5.1 Available Filters", styles))

    story.append(
        make_table(
            [
                ["Filter", "Interpretation"],
                ["Minimum ROE", "Minimum return generated on shareholder equity"],
                ["Maximum Debt/Equity", "Limits financial leverage"],
                ["Minimum FCF", "Requires minimum free cash flow"],
                ["Revenue CAGR", "Screens historical revenue growth"],
                ["PAT CAGR", "Screens historical profit growth"],
                ["PE", "Valuation multiple filter"],
                ["Sorting", "Ranks the resulting companies"],
            ],
            [1.8 * inch, 4.4 * inch],
        )
    )

    story.append(section("5.2 Example Screening Strategy", styles))

    story.append(
        p(
            "An analyst looking for financially strong growth companies could "
            "start with a positive ROE threshold, a reasonable maximum "
            "debt-to-equity ratio and positive free cash flow. CAGR filters "
            "can then be used to focus the resulting list on companies with "
            "consistent historical growth.",
            styles,
        )
    )

    story.append(section("5.3 Interpreting Results", styles))

    for item in [
        "Do not interpret one metric in isolation.",
        "Compare profitability with leverage.",
        "Check cash flow quality alongside reported earnings.",
        "Use peer and sector screens to establish context.",
        "Use valuation metrics after evaluating business quality.",
    ]:
        story.append(bullet(item, styles))

    story.append(section("5.4 API and Dashboard Consistency", styles))

    story.append(
        p(
            "The project contains an integration test that compares screener "
            "results returned by the API with the data used by the Streamlit "
            "screener. This helps prevent the dashboard and API from silently "
            "using inconsistent datasets.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 7 — OTHER DASHBOARD SCREENS
    # ============================================================

    story.append(heading("6. Dashboard Screens in Detail", styles))

    story.append(section("6.1 Company Profile", styles))

    story.append(
        p(
            "Use the Profile screen when the analysis starts with a specific "
            "company. Review company information, financial history, ratios, "
            "market information and available documents.",
            styles,
        )
    )

    story.append(section("6.2 Peer Comparison", styles))

    story.append(
        p(
            "Peer analysis compares a company against companies belonging to "
            "the same peer group. Percentile ranks help identify whether a "
            "company is relatively strong or weak on a metric.",
            styles,
        )
    )

    story.append(section("6.3 Trends", styles))

    story.append(
        p(
            "The Trends screen is useful for understanding changes over time. "
            "Analysts should examine revenue, profitability, cash flow, "
            "leverage and other available indicators rather than relying on "
            "a single year.",
            styles,
        )
    )

    story.append(section("6.4 Sector Analysis", styles))

    story.append(
        p(
            "Sector analysis provides context for company-level metrics. "
            "A ROE or leverage value that appears unusual at the overall "
            "market level may be normal for a particular sector.",
            styles,
        )
    )

    story.append(section("6.5 Capital Allocation", styles))

    story.append(
        p(
            "Capital allocation analysis examines how companies deploy cash "
            "through reinvestment, debt changes, shareholder distributions "
            "and other patterns.",
            styles,
        )
    )

    story.append(section("6.6 Reports Screen", styles))

    story.append(
        p(
            "The Reports screen provides access to generated analyst reports "
            "and supports the reporting workflow described in the next section.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 8 — REPORTS
    # ============================================================

    story.append(heading("7. PDF Tearsheets and Reports", styles))

    story.append(
        p(
            "Tearsheets provide a compact, analyst-friendly summary of "
            "financial information for a company or group of companies.",
            styles,
        )
    )

    story.append(section("7.1 Individual Tearsheet", styles))

    story.append(
        p(
            "Use the individual tearsheet workflow when you need a report "
            "for one company. The report can be used for review, presentation "
            "or offline analysis.",
            styles,
        )
    )

    story.append(section("7.2 Batch Tearsheets", styles))

    story.append(
        p(
            "Batch generation creates reports for multiple companies. This is "
            "useful when a shortlist from the screener needs to be converted "
            "into a collection of analyst reports.",
            styles,
        )
    )

    story.append(section("7.3 Portfolio Summary", styles))

    story.append(
        p(
            "The portfolio summary consolidates portfolio-level information "
            "and statistics so analysts can review the characteristics of a "
            "collection of companies.",
            styles,
        )
    )

    story.append(section("7.4 Sector Report", styles))

    story.append(
        p(
            "Sector reports summarize financial characteristics at the sector "
            "level and help analysts understand relative performance.",
            styles,
        )
    )

    story.append(section("7.5 Typical Reporting Workflow", styles))

    story.append(
        code_block(
            r"""
Run ETL
   |
Run analytics
   |
Open dashboard
   |
Run screener
   |
Select companies
   |
Generate tearsheets
   |
Review PDF reports
   |
Archive final deliverables
""",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 9 — API
    # ============================================================

    story.append(heading("8. REST API Guide", styles))

    story.append(
        p(
            "The project exposes financial intelligence through a FastAPI "
            "application. This allows analysts and other software to consume "
            "the same data without using the Streamlit interface.",
            styles,
        )
    )

    story.append(section("8.1 Start the API", styles))

    story.append(
        code_block(
            r"""
python -m uvicorn src.api.main:app --port 8000
""",
            styles,
        )
    )

    story.append(section("8.2 Health Check", styles))

    story.append(
        code_block(
            r"""
curl http://127.0.0.1:8000/api/v1/health
""",
            styles,
        )
    )

    story.append(section("8.3 Screener Endpoint", styles))

    story.append(
        code_block(
            r"""
curl http://127.0.0.1:8000/api/v1/screener
""",
            styles,
        )
    )

    story.append(section("8.4 Screener With Filters", styles))

    story.append(
        code_block(
            r"""
curl "http://127.0.0.1:8000/api/v1/screener?min_roe=15"
""",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
curl "http://127.0.0.1:8000/api/v1/screener?max_de=2&min_fcf=100"
""",
            styles,
        )
    )

    story.append(section("8.5 Interactive API Documentation", styles))

    story.append(
        code_block(
            r"""
http://127.0.0.1:8000/docs

http://127.0.0.1:8000/openapi.json
""",
            styles,
        )
    )

    story.append(
        p(
            "The OpenAPI document can be used to understand endpoint "
            "parameters, response structures and available API operations.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 10 — TESTING
    # ============================================================

    story.append(heading("9. Testing and Quality Assurance", styles))

    story.append(
        p(
            "The project uses pytest for automated testing. Tests cover ETL "
            "loading, normalization, data validation, financial KPIs and "
            "API/dashboard integration.",
            styles,
        )
    )

    story.append(section("9.1 Run the Complete Test Suite", styles))

    story.append(
        code_block(
            r"""
python -m pytest tests/ -v
""",
            styles,
        )
    )

    story.append(section("9.2 Integration Tests", styles))

    story.append(
        code_block(
            r"""
python -m pytest tests/integration/test_screener.py -v
""",
            styles,
        )
    )

    story.append(
        p(
            "The screener integration suite verifies that the API returns "
            "successful responses, expected structures, correct filters, "
            "sorting behavior and consistency with dashboard data.",
            styles,
        )
    )

    story.append(section("9.3 HTML Test Report", styles))

    story.append(
        p(
            "The HTML report requires the pytest-html plugin.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
python -m pip install pytest-html

New-Item -ItemType Directory -Force reports

python -m pytest tests/ --html=reports/pytest_report.html --self-contained-html
""",
            styles,
        )
    )

    story.append(section("9.4 Expected Final Result", styles))

    story.append(
        p(
            "The final test suite should show at least 60 collected tests and "
            "zero failures. Before creating the final deliverables archive, "
            "always rerun the complete suite.",
            styles,
        )
    )

    story.append(PageBreak())

    # ============================================================
    # PAGE 11 — TROUBLESHOOTING
    # ============================================================

    story.append(heading("10. Troubleshooting", styles))

    story.append(section("10.1 Uvicorn Is Not Recognized", styles))

    story.append(
        p(
            "Instead of invoking the executable directly, use Python's module "
            "runner. This is more reliable when the virtual environment PATH "
            "is not correctly configured.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
python -m uvicorn src.api.main:app --port 8000
""",
            styles,
        )
    )

    story.append(section("10.2 API Returns 404", styles))

    story.append(
        p(
            "Check the API prefix. The project API uses the <b>/api/v1</b> "
            "prefix for its routers.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
Correct:
http://127.0.0.1:8000/api/v1/screener

Incorrect:
http://127.0.0.1:8000/screener
""",
            styles,
        )
    )

    story.append(section("10.3 Database Not Found", styles))

    story.append(
        p(
            "Run commands from the project root and verify that "
            "<b>db/nifty100.db</b> exists.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
Test-Path db/nifty100.db
""",
            styles,
        )
    )

    story.append(section("10.4 Python Import Error", styles))

    story.append(
        p(
            "Prefer module execution from the project root.",
            styles,
        )
    )

    story.append(
        code_block(
            r"""
python -m src.etl.load_data
python -m uvicorn src.api.main:app --port 8000
""",
            styles,
        )
    )

    story.append(section("10.5 pytest HTML Option Not Recognized", styles))

    story.append(
        code_block(
            r"""
python -m pip install pytest-html
""",
            styles,
        )
    )

    story.append(section("10.6 Screener Integration Failure", styles))

    story.append(
        p(
            "The project uses ticker strings such as ABB, TCS and TITAN as "
            "company identifiers. Integration tests must compare these IDs "
            "as strings rather than converting them to integers.",
            styles,
        )
    )

    story.append(section("10.7 Empty Dashboard Data", styles))

    for item in [
        "Verify that db/nifty100.db exists.",
        "Verify that the required tables contain records.",
        "Rerun the ETL if source data has changed.",
        "Restart Streamlit after changing backend files.",
        "Check the terminal for Python exceptions.",
    ]:
        story.append(bullet(item, styles))

    story.append(PageBreak())

    # ============================================================
    # PAGE 12 — FINAL OPERATING CHECKLIST
    # ============================================================

    story.append(heading("11. Analyst Operating Checklist", styles))

    story.append(
        p(
            "Use the following checklist before considering an analysis or "
            "release complete.",
            styles,
        )
    )

    checklist = [
        ["Check", "Expected result"],
        ["Virtual environment", "Activated"],
        ["Database", "db/nifty100.db exists"],
        ["ETL", "Loads and validates successfully"],
        ["Analytics", "KPI calculations completed"],
        ["API", "Starts on port 8000"],
        ["API health", "Health endpoint responds"],
        ["Dashboard", "Streamlit starts successfully"],
        ["Screener", "Filters return expected results"],
        ["Integration tests", "All screener tests pass"],
        ["Full tests", "At least 60 tests, 0 failures"],
        ["PDF reports", "Reports generated successfully"],
        ["Documentation", "Analyst guide available"],
        ["Code quality", "Black and Ruff clean"],
        ["Final archive", "23 deliverables present"],
    ]

    story.append(
        make_table(
            checklist,
            [2.2 * inch, 4.0 * inch],
        )
    )

    story.append(Spacer(1, 0.3 * inch))

    story.append(section("11.1 Recommended Analyst Workflow", styles))

    story.append(
        code_block(
            r"""
1. Confirm database is available.
2. Open the Streamlit dashboard.
3. Start with Home for system context.
4. Use Profile for individual companies.
5. Use Screener to build a shortlist.
6. Compare shortlisted companies with Peers.
7. Check historical Trends.
8. Review Sector context.
9. Examine Capital Allocation.
10. Generate PDF tearsheets.
11. Validate important results through the API.
12. Archive the final reports and deliverables.
""",
            styles,
        )
    )

    story.append(section("11.2 Final Notes", styles))

    story.append(
        p(
            "The platform is intended to support financial analysis rather "
            "than replace analyst judgment. Screening results should be "
            "interpreted together with company fundamentals, peer context, "
            "sector conditions, historical trends and valuation.",
            styles,
        )
    )

    story.append(
        p(
            "<b>End of Analyst Guide.</b>",
            styles,
        )
    )

    doc.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    print(f"Created: {OUTPUT_FILE}")


if __name__ == "__main__":
    build_document()