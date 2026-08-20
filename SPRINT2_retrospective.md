### Sprint Goal

Develop the Financial Ratio Engine to calculate and populate key financial KPIs for the Nifty 100 companies while handling missing data, edge cases, and validation.

### What We Completed
Implemented profitability ratios including ROE, ROCE, ROA, Net Profit Margin, and Operating Profit Margin.
Implemented leverage and efficiency metrics including Debt-to-Equity, Interest Coverage Ratio, Asset Turnover, and Net Debt.
Developed CAGR calculations for Revenue, PAT, and EPS across 3-year, 5-year, and 10-year periods.
Implemented cash-flow KPIs including Free Cash Flow, CFO Quality, CapEx, FCF Conversion, and capital allocation classification.
Populated the financial_ratios SQLite table with 1,164 financial ratio records.
Implemented edge-case handling for zero values, missing values, negative values, debt-free companies, and insufficient historical data.
Added and executed financial ratio validation and unit-testing workflows.

### Challenges Faced
Handling inconsistent and missing financial data across different companies and years.
Managing calculations involving zero or negative denominators.
Handling companies with no debt, where traditional leverage or interest coverage calculations can behave differently.
Dealing with incomplete historical data while calculating CAGR metrics.
Maintaining consistency between Excel source data and the SQLite database.

### Key Learnings
Learned how to build a financial KPI calculation engine using Python and Pandas.
Improved understanding of fundamental financial metrics such as ROE, ROCE, D/E, ICR, FCF, and CAGR.
Learned how to handle real-world financial data edge cases instead of relying only on clean datasets.
Improved skills in SQLite database management, ETL pipelines, validation, and automated testing.
Learned how calculated KPIs can later be used for financial screening and investment comparison.

### Sprint Outcome
Sprint 2 successfully delivered a functional Financial Ratio Engine with 1,164 populated records, major financial KPIs, CAGR calculations, cash-flow analytics, edge-case handling, and database integration. The foundation was successfully prepared for Sprint 3's Screener and Peer Comparison Engine.