-- ============================================================
-- SETUP
-- ============================================================

CREATE DATABASE IF NOT EXISTS digital_payments;
USE digital_payments;

-- ============================================================
-- VERIFY DATA
-- ============================================================

SELECT COUNT(*) AS total_rows FROM transactions;

SELECT * FROM transactions ORDER BY date DESC LIMIT 5;

-- ============================================================
-- QUERY 1: Monthly UPI Transaction Growth
-- ============================================================

SELECT
    date,
    year,
    month_name,
    ROUND(upi_volume_lakh, 2) AS upi_volume_lakh,
    ROUND(upi_value_cr, 2) AS upi_value_cr,
    ROUND(upi_growth_rate, 2) AS upi_growth_pct
FROM transactions
ORDER BY date DESC;

-- ============================================================
-- QUERY 2: Year-wise Total UPI Volume and Value
-- ============================================================

SELECT
    year,
    ROUND(SUM(upi_volume_lakh), 2) AS total_upi_volume_lakh,
    ROUND(SUM(upi_value_cr), 2) AS total_upi_value_cr,
    ROUND(AVG(upi_growth_rate), 2) AS avg_monthly_growth_pct
FROM transactions
GROUP BY year
ORDER BY year;

-- ============================================================
-- QUERY 3: Payment Method Comparison (Latest Year)
-- ============================================================

SELECT
    year,
    ROUND(SUM(upi_volume_lakh), 2) AS upi_vol,
    ROUND(SUM(neft_volume_lakh), 2) AS neft_vol,
    ROUND(SUM(imps_volume_lakh), 2) AS imps_vol,
    ROUND(SUM(rtgs_volume_lakh), 2) AS rtgs_vol,
    ROUND(SUM(credit_card_vol), 2) AS credit_card_vol,
    ROUND(SUM(debit_card_vol), 2) AS debit_card_vol,
    ROUND(SUM(wallet_vol), 2) AS wallet_vol
FROM transactions
GROUP BY year
ORDER BY year DESC;

-- ============================================================
-- QUERY 4: Total Digital Payment Value Trend
-- ============================================================

SELECT
    year,
    ROUND(SUM(total_digital_val), 2) AS total_digital_value_cr,
    ROUND(SUM(total_retail_val), 2) AS total_retail_value_cr,
    ROUND(SUM(upi_value_cr), 2) AS upi_value_cr,
    ROUND(SUM(rtgs_value_cr), 2) AS rtgs_value_cr
FROM transactions
GROUP BY year
ORDER BY year;

-- ============================================================
-- QUERY 5: Average UPI Transaction Value Trend
-- ============================================================

SELECT
    year,
    month_name,
    date,
    ROUND(avg_upi_txn_value, 2) AS avg_upi_txn_value_rs
FROM transactions
ORDER BY date;

-- ============================================================
-- QUERY 6: Seasonal Analysis - Best Months for UPI
-- ============================================================

SELECT
    month,
    month_name,
    ROUND(AVG(upi_volume_lakh), 2) AS avg_upi_vol,
    ROUND(AVG(upi_value_cr), 2) AS avg_upi_val,
    ROUND(AVG(upi_growth_rate), 2) AS avg_growth_pct
FROM transactions
GROUP BY month, month_name
ORDER BY month;

-- ============================================================
-- QUERY 7: Highest Transaction Months (Top 10)
-- ============================================================

SELECT
    date,
    year,
    month_name,
    ROUND(upi_volume_lakh, 2) AS upi_volume_lakh,
    ROUND(upi_value_cr, 2) AS upi_value_cr,
    ROUND(total_digital_vol, 2) AS total_digital_vol
FROM transactions
ORDER BY upi_volume_lakh DESC
LIMIT 10;

-- ============================================================
-- QUERY 8: UPI Dominance Over Time (UPI share of retail)
-- ============================================================

SELECT
    year,
    ROUND(SUM(upi_volume_lakh) / SUM(total_retail_vol) * 100, 2) AS upi_share_of_retail_pct
FROM transactions
WHERE total_retail_vol > 0
GROUP BY year
ORDER BY year;

-- ============================================================
-- QUERY 9: Overall Summary KPIs
-- ============================================================

SELECT
    ROUND(SUM(upi_volume_lakh), 0) AS total_upi_transactions_lakh,
    ROUND(SUM(upi_value_cr), 0) AS total_upi_value_cr,
    ROUND(AVG(upi_growth_rate), 2) AS avg_monthly_growth_pct,
    ROUND(MAX(upi_volume_lakh), 0) AS peak_upi_volume_lakh,
    ROUND(AVG(avg_upi_txn_value), 0) AS overall_avg_txn_value_rs,
    COUNT(*) AS total_months
FROM transactions;

-- ============================================================
-- QUERY 9: Festive months vs other months (average daily UPI volume)
-- ============================================================

SELECT
    CASE WHEN month IN (1, 3, 8, 9, 10, 11) THEN 'Festive month' ELSE 'Other month' END AS month_type,
    COUNT(*) AS months,
    ROUND(AVG(upi_volume_lakh / days_in_month), 2) AS avg_daily_upi_volume_lakh,
    ROUND(AVG(upi_growth_rate), 2) AS avg_monthly_growth_pct
FROM transactions
GROUP BY month_type;

-- ============================================================
-- QUERY 10: Seasonal factor of each month (from Python decomposition)
-- ============================================================

SELECT
    month_name,
    seasonal_factor,
    ROUND((seasonal_factor - 1) * 100, 2) AS pct_vs_trend
FROM seasonal_factors
ORDER BY seasonal_factor DESC;

-- ============================================================
-- QUERY 11: COVID phases
-- ============================================================

SELECT
    CASE
        WHEN date < '2020-03-01' THEN '1 Pre-COVID'
        WHEN date < '2020-06-01' THEN '2 Lockdown'
        WHEN date < '2022-01-01' THEN '3 Recovery'
        ELSE '4 Post-COVID'
    END AS phase,
    COUNT(*) AS months,
    ROUND(AVG(upi_volume_lakh / days_in_month), 1) AS avg_daily_upi_lakh,
    ROUND(AVG(upi_share_of_retail_pct), 1) AS avg_upi_share_pct,
    ROUND(AVG(debit_card_vol), 1) AS avg_debit_card_vol
FROM transactions
GROUP BY phase
ORDER BY phase;

-- ============================================================
-- QUERY 12: Lockdown drop by payment method (Apr 2020 vs Feb 2020)
-- ============================================================

SELECT
    ROUND((a.upi_volume_lakh / f.upi_volume_lakh - 1) * 100, 1) AS upi_pct,
    ROUND((a.neft_volume_lakh / f.neft_volume_lakh - 1) * 100, 1) AS neft_pct,
    ROUND((a.imps_volume_lakh / f.imps_volume_lakh - 1) * 100, 1) AS imps_pct,
    ROUND((a.credit_card_vol / f.credit_card_vol - 1) * 100, 1) AS credit_card_pct,
    ROUND((a.debit_card_vol / f.debit_card_vol - 1) * 100, 1) AS debit_card_pct,
    ROUND((a.wallet_vol / f.wallet_vol - 1) * 100, 1) AS wallet_pct
FROM transactions a
JOIN transactions f ON f.date = '2020-02-01'
WHERE a.date = '2020-04-01';

-- ============================================================
-- QUERY 13: Anomalies found by the Python model
-- ============================================================

SELECT method, date, status, gap_pct, z_score
FROM anomalies
ORDER BY ABS(z_score) DESC;

-- ============================================================
-- QUERY 14: Forecast accuracy on real months
-- ============================================================

SELECT
    COUNT(*) AS months_tested,
    ROUND(AVG(ABS(error_pct)), 2) AS mape_pct,
    SUM(inside_95) AS inside_95_band
FROM forecast_vs_actual;

-- ============================================================
-- QUERY 15: PhonePe top 10 states in the latest quarter
-- ============================================================

SELECT
    state,
    ROUND(`count` / 1e7, 2) AS transactions_crore,
    ROUND(amount / 1e7, 0) AS amount_rs_crore,
    ROUND(amount / `count`, 0) AS avg_ticket_rs
FROM phonepe_state_quarter
WHERE period = (SELECT MAX(period) FROM phonepe_state_quarter)
ORDER BY `count` DESC
LIMIT 10;

-- ============================================================
-- QUERY 16: PhonePe transaction type mix by year
-- ============================================================

SELECT
    year,
    category,
    ROUND(SUM(`count`) / 1e7, 1) AS transactions_crore,
    ROUND(SUM(`count`) * 100 / SUM(SUM(`count`)) OVER (PARTITION BY year), 1) AS share_pct
FROM phonepe_country_category
GROUP BY year, category
ORDER BY year, category;
