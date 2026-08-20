# N100 Financial Intelligence

An end-to-end financial intelligence and stock analysis platform built around the NIFTY 100 dataset.

The project combines:

- Excel-based financial data
- Data cleaning and normalization
- SQLite data storage
- Data-quality validation
- Financial KPI and ratio calculation
- CAGR analysis
- Cash-flow intelligence
- Peer comparison
- Sector analysis
- Valuation analysis
- Stock screening
- Portfolio statistics
- FastAPI REST APIs
- Streamlit interactive dashboard
- Automated testing
- PDF financial tearsheets
- Analyst documentation

---

**1. Project Objectives**

The main objective of the project is to transform raw NIFTY 100 financial data into an analytical platform that helps users:

- Analyze companies
- Compare financial performance
- Screen stocks using financial criteria
- Compare companies within peer groups
- Analyze sectors
- Study valuation metrics
- Analyze cash-flow quality
- Identify financial risk signals
- Generate company-level financial reports
- Access financial intelligence through APIs

---

**2. Major Features**

## Data Engineering

- Excel ingestion
- Data normalization
- Ticker normalization
- Year normalization
- SQLite database creation
- Automated validation
- Load audit
- Validation failure reports

## Data Quality

The ETL pipeline implements:

- DQ-01 to DQ-16 validation rules
- Duplicate detection
- Foreign-key validation
- Financial consistency checks
- URL validation
- EPS validation
- Stock-price validation
- Balance-sheet validation
- Cash-flow validation

## Financial Analytics

The project calculates:

- Net Profit Margin
- Operating Profit Margin
- ROE
- ROCE
- ROA
- Debt-to-Equity
- Interest Coverage Ratio
- Asset Turnover
- Free Cash Flow
- CFO Quality
- CapEx Intensity
- FCF Conversion
- Revenue CAGR
- PAT CAGR
- EPS CAGR
- Capital allocation patterns
- Valuation metrics
- Peer percentiles
- Portfolio statistics

## Stock Screener

The screener supports filters such as:

- Minimum ROE
- Maximum Debt-to-Equity
- Minimum Free Cash Flow
- Revenue CAGR
- PAT CAGR
- PE ratio
- Sorting by financial metrics

## Dashboard

The Streamlit dashboard provides screens for:

1. Home
2. Company Profile
3. Stock Screener
4. Peer Comparison
5. Financial Trends
6. Sector Analysis
7. Capital Allocation
8. Reports

## API

The FastAPI service provides REST endpoints for:

- Health
- Companies
- Screener
- Sectors
- Peers
- Portfolio
- Valuation
- Documents

---

**3. Project Structure**

```text
N100 Financial Intelligence/
│
├── config/
│   └── screener_config.yaml
│
├── data/
│   ├── raw/
│   └── output/
│
├── db/
│   ├── create_database.py
│   └── nifty100.db
│
├── docs/
│   ├── analyst_guide.pdf
│   └── openapi.json
│
├── output/
│   ├── screener_output.xlsx
│   ├── portfolio_stats.csv
│   ├── cashflow_intelligence.xlsx
│   ├── distress_alerts.csv
│   └── final_deliverables/
│
├── reports/
│   ├── batch_tearsheet.py
│   ├── portfolio_summary.py
│   ├── sector_report.py
│   ├── tearsheet.py
│   └── pytest_report.html
│
├── scripts/
│   ├── add_docstrings.py
│   └── openapi_to_postman.py
│
├── src/
│   ├── analytics/
│   ├── api/
│   ├── dashboard/
│   ├── etl/
│   ├── nlp/
│   └── screener/
│
├── tests/
│   ├── etl/
│   ├── integration/
│   └── kpi/
│
├── requirements.txt
└── README.md

**4. Environment Setup**
Create virtual environment
Windows PowerShell:

python -m venv venv

Activate it:
.\venv\Scripts\Activate.ps1
If PowerShell blocks activation:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
Then:
.\venv\Scripts\Activate.ps1

**5. Install Dependencies**

Install the project dependencies:

pip install -r requirements.txt

Important packages include:

pandas
numpy
openpyxl
matplotlib
scikit-learn
fastapi
uvicorn
streamlit
pytest
pydantic

**6.For HTML test reports, install:**

pip install pytest-html

Environment Configuration

The project uses environment configuration for database and data paths.

Example:

DATABASE_PATH=db/nifty100.db
RAW_DATA=data/raw
OUTPUT_PATH=data/output
LOG_LEVEL=INFO

Make sure the database and raw-data directories exist before running the ETL pipeline.

**7. ETL Pipeline**

The ETL pipeline loads raw Excel files, validates them, normalizes values and stores the cleaned data in SQLite.

Run the ETL pipeline

From the project root:

python -m src.etl.load_data

or, if using the project loader entry point:

python src/etl/load_data.py

The pipeline produces:

SQLite database
Load audit
Validation results
Validation failure files

The main database is:
db/nifty100.db

**8. Verify SQLite Database**

Check the database tables:

python -c "import sqlite3; c=sqlite3.connect('db/nifty100.db'); print(c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()); c.close()"

Check table structure:

python -c "import sqlite3; c=sqlite3.connect('db/nifty100.db'); print(c.execute('PRAGMA table_info(financial_ratios)').fetchall()); c.close()"

**9. Financial Analytics**

The analytics modules calculate financial KPIs and intelligence.

Examples include:

src/analytics/ratios.py
src/analytics/cagr.py
src/analytics/leverage.py
src/analytics/cashflows_kpi.py
src/analytics/peer_comparison.py
src/analytics/portfolio_stats.py
src/analytics/valuation.py

Analytics outputs are stored in the output/ directory.

**10. Run the Stock Screener**

The screener engine is located at:
src/screener/engine.py

Run it using:
python src/screener/engine.py

The screener can generate:
output/screener_output.xlsx

**11. Run the FastAPI Backend**

Start the API server:
python -m uvicorn src.api.main:app --port 8000

Using:
python -m uvicorn
is recommended because it works even when the uvicorn executable is not available directly on the PATH.
The API will be available at:
http://127.0.0.1:8000

**12. API Documentation**

FastAPI automatically provides Swagger documentation.

Open:
http://127.0.0.1:8000/docs

OpenAPI JSON:
http://127.0.0.1:8000/openapi.json

A saved OpenAPI specification is available at:
docs/openapi.json

**13. API Examples**
Health Check
curl http://127.0.0.1:8000/api/v1/health
Companies
curl http://127.0.0.1:8000/api/v1/companies
Screener
curl http://127.0.0.1:8000/api/v1/screener
Screener with ROE filter
curl "http://127.0.0.1:8000/api/v1/screener?min_roe=15"
Screener with Debt-to-Equity filter
curl "http://127.0.0.1:8000/api/v1/screener?max_de=2"
Screener with FCF filter
curl "http://127.0.0.1:8000/api/v1/screener?min_fcf=100"
Sector API
curl http://127.0.0.1:8000/api/v1/sectors
Valuation API
curl http://127.0.0.1:8000/api/v1/valuation

**14. Run the Streamlit Dashboard**

Start the dashboard with:
python -m streamlit run src/dashboard/app.py

The dashboard normally opens at:
http://localhost:8501

If it does not open automatically, copy the URL displayed in the terminal into your browser.

**15. Dashboard Navigation**
Home
Provides an overview of the financial intelligence platform and key market statistics.

Company Profile
Allows users to select a company and inspect:

Company information
Financial metrics
Ratios
Valuation
Financial history
Stock Screener

Allows users to filter companies using financial criteria.

Typical workflow:
Open Stock Screener.
Select desired filters.
Apply the filters.
Review matching companies.
Sort results using available metrics.
Select a company for further analysis.
Peer Comparison

Allows comparison of companies belonging to the same peer group.

Users can examine:
ROE
ROCE
Valuation
Financial performance
Percentile rankings
Financial Trends

Displays historical financial performance and trends.

Sector Analysis
Allows users to analyze financial characteristics at sector level.

Capital Allocation
Shows capital allocation patterns and cash-flow intelligence.

Reports
Provides access to generated company and portfolio reports.

**16. Generate PDF Tearsheets**

Company tearsheets can be generated using:
python reports/tearsheet.py

Batch tearsheets can be generated using:
python reports/batch_tearsheet.py

Portfolio summary reports:
python reports/portfolio_summary.py

Sector reports:
python reports/sector_report.py

Generated reports are stored in the configured output/report directories.

**17. Run the Test Suite**

Run all tests:
pytest tests/ -v

Collect tests without running them:
pytest tests/ --collect-only -q

The project contains more than 100 automated tests covering:
ETL
Data normalization
Data validation
Financial KPIs
CAGR
Cash-flow analysis
Leverage
Ratio calculations
Screener API integration

**18. Generate HTML Test Report**

Install the HTML reporting plugin:
pip install pytest-html

Create the reports directory:
New-Item -ItemType Directory -Force reports

Generate the report:
pytest tests/ --html=reports/pytest_report.html --self-contained-html

The generated report will be:
reports/pytest_report.html

Open it in a browser to review the complete test execution.

**19. Integration Testing**

The project includes an integration test verifying that the Streamlit screener data is consistent with the FastAPI screener endpoint.

Run:
pytest tests/integration/test_screener.py -v

The integration test verifies:
API availability
API response structure
Company count
Company IDs
Latest financial rows
ROE filtering
Debt-to-equity filtering
FCF filtering
Revenue CAGR filtering
PAT CAGR filtering
Input validation
Sorting
Company-name consistency

**20. Code Formatting**

The project uses Black for code formatting.

Run:
black src/ tests/

Check formatting without modifying files:
black --check src/ tests/

**21. Linting**

The project uses Ruff for static code analysis.

Run:
ruff check src/ tests/

Automatically fix supported issues:
ruff check src/ tests/ --fix

Run the final check again:
ruff check src/ tests/

The final goal is:
All checks passed!

**22. Documentation**

The analyst guide is available at:
docs/analyst_guide.pdf

It contains information about:
Streamlit dashboard usage
Screener usage
Dashboard navigation
PDF tearsheet generation
API usage
curl examples
Troubleshooting
23. Troubleshooting
Uvicorn command not found

If:
uvicorn : The term 'uvicorn' is not recognized

appears, use:
python -m uvicorn src.api.main:app --port 8000
API returns 404

Check the API routes:
http://127.0.0.1:8000/docs

Make sure the FastAPI server is running.

Streamlit cannot connect to API

Start FastAPI first:
python -m uvicorn src.api.main:app --port 8000

Then start Streamlit:
python -m streamlit run src/dashboard/app.py
pytest-html argument not recognized

Install:
pip install pytest-html

Then run:
pytest tests/ --html=reports/pytest_report.html --self-contained-html
Database not found

Verify:
db/nifty100.db
exists.

If it does not, run the ETL pipeline again.

OpenAPI file cannot be created

Make sure the docs directory exists:
New-Item -ItemType Directory -Force docs

Then generate the OpenAPI file again.

Import errors

Make sure the virtual environment is active:
.\venv\Scripts\Activate.ps1

Then install dependencies:
pip install -r requirements.txt

**24. Final Validation Checklist**

Before final submission:
pytest tests/ -v
black --check src/ tests/
ruff check src/ tests/

Verify:
docs/analyst_guide.pdf
docs/openapi.json
reports/pytest_report.html
db/nifty100.db

Verify the FastAPI server:
python -m uvicorn src.api.main:app --port 8000

Verify the Streamlit dashboard:
python -m streamlit run src/dashboard/app.py
25. Final Deliverables

All final project deliverables should be archived under:
output/final_deliverables/

The archive should contain the required project documentation, reports, database, API specification, test report and other final submission artifacts.

**26. Project Status**
Sprint 1 — Data Foundation
 Environment setup
 Excel loader
 Data normalization
 SQLite database
 Data validation
 ETL pipeline
 Load audit
 Validation report
Analytics
 Financial ratios
 Leverage analysis
 CAGR engine
 Cash-flow intelligence
 Peer analysis
 Sector analysis
 Valuation
 Portfolio statistics
 Stock screener
Application
 FastAPI backend
 Streamlit dashboard
 Screener integration
 PDF reports
 API documentation
Testing
 Unit tests
 KPI tests
 ETL tests
 Integration tests
 HTML test report
Documentation
 Analyst guide
 README
 OpenAPI specification
 Code docstrings