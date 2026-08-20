--Query 1 -> Total Companies
SELECT COUNT(*) AS total_companies
FROM companies;

--Query 2-> Companies By Sector
SELECT
    broad_sector,
    COUNT(*) AS total_companies
FROM sectors
GROUP BY broad_sector
ORDER BY total_companies DESC;

--Query 3-> TOP 10 Companies By ROE
SELECT
    company_name,
    roe_percentage
FROM companies
ORDER BY roe_percentage DESC
LIMIT 10;

--Query 4-> Highest Market Cap
SELECT
    company_id,
    MAX(market_cap_crore) AS highest_market_cap
FROM market_cap
GROUP BY company_id
ORDER BY highest_market_cap DESC
LIMIT 10;

--Query 5-> Average OPM
SELECT
AVG(opm_percentage)
FROM profitandloss;

--Query 6-> Top Sales
SELECT
company_id,
MAX(sales)
FROM profitandloss
GROUP BY company_id
ORDER BY MAX(sales) DESC
LIMIT 10;

--Query 7-> Companies with Highest Debt
SELECT
company_id,
MAX(total_debt_cr)
FROM financial_ratios
GROUP BY company_id
ORDER BY MAX(total_debt_cr) DESC
LIMIT 10;

--Query 8-> Number of Annual Reports
SELECT
company_id,
COUNT(*)
FROM documents
GROUP BY company_id
ORDER BY COUNT(*) DESC;

--Query 9-> Average Closing Price
SELECT
company_id,
COUNT(*)
FROM documents
GROUP BY company_id
ORDER BY COUNT(*) DESC;

--Query 10-> Companies Missing Analysis
SELECT
c.id,
c.company_name
FROM companies c
LEFT JOIN analysis a
ON c.id=a.company_id
WHERE a.company_id IS NULL;
