# Power BI Dashboard Setup Guide
# Digital Payment Intelligence Dashboard – India

## Data Connection
1. Open Power BI Desktop
2. Home → Get Data → MySQL Database
3. Server: localhost | Database: digital_payments
4. Table: transactions → Load
5. Also load: outputs/final_dataset.csv as a second source

---

## Page 1: Overview (KPI Cards)

**Visuals:**
- Card: SUM of upi_volume_lakh → Title: "Total UPI Transactions (Lakh)"
- Card: SUM of upi_value_cr → Title: "Total UPI Value (₹ Cr)"
- Card: AVG of upi_growth_rate → Title: "Avg Monthly Growth %"
- Card: AVG of avg_upi_txn_value → Title: "Avg Txn Value (₹)"
- Line Chart: date (X) vs upi_volume_lakh (Y) → Title: "UPI Volume Trend"
- Slicer: year (dropdown)

---

## Page 2: Trends

**Visuals:**
- Line Chart: date vs upi_volume_lakh + upi_value_cr (dual axis)
- Bar Chart: year vs SUM(upi_volume_lakh) → YoY bar chart
- Line Chart: date vs upi_growth_rate → Growth rate over time
- Slicer: year

---

## Page 3: Payment Method Analysis

**Visuals:**
- Clustered Bar Chart: year (X)
  Values: upi_volume_lakh, neft_volume_lakh, imps_volume_lakh, credit_card_vol, debit_card_vol
  → Title: "Payment Methods by Volume per Year"
- Donut Chart (latest year only):
  Use measure for each method's sum, build a summary table
  → Title: "Payment Mix Share"
- Table: year | upi | neft | imps | credit card | debit card | wallet
- Slicer: year

---

## Page 4: UPI Deep Dive

**Visuals:**
- Area Chart: date vs upi_value_cr → Value growth
- Bar Chart: month_name vs AVG(upi_volume_lakh) → Seasonal pattern
- Scatter: upi_volume_lakh (X) vs avg_upi_txn_value (Y) → Txn size vs volume
- Card: MAX(upi_volume_lakh) → Peak month
- Slicer: year

---

## Slicers to Add on Every Page
- Year slicer (dropdown or list)
- Month slicer (optional)

---

## DAX Measures to Create

```
Total UPI Volume = SUM(transactions[upi_volume_lakh])
Total UPI Value = SUM(transactions[upi_value_cr])
Avg Growth Rate = AVERAGE(transactions[upi_growth_rate])
Avg Txn Value = AVERAGE(transactions[avg_upi_txn_value])
UPI Share % = DIVIDE(SUM(transactions[upi_volume_lakh]), SUM(transactions[total_retail_vol])) * 100
```

---

## Cluster Labels for Payment Methods
- UPI = Retail Digital (P2P + P2M)
- NEFT = Retail Credit Transfer (bulk)
- IMPS = Instant Interbank
- RTGS = High Value Settlement
- Credit/Debit Card = Card-based
- Wallet = Prepaid

---

## Color Theme Suggestion
- UPI: #2196F3 (Blue)
- NEFT: #FF9800 (Orange)
- IMPS: #4CAF50 (Green)
- RTGS: #9C27B0 (Purple)
- Credit Card: #E91E63 (Pink)
- Debit Card: #00BCD4 (Cyan)

---

# UPDATE (Dec 2026): 83 months + new tables

## 1. Refresh the data (2 minutes)
1. Run the pipeline with MySQL loading: `python scripts/run_pipeline.py --mysql` (it asks for your MySQL password).
2. Open your existing .pbix file → **Home → Refresh**.
3. Check: a card with `COUNT of date` should now show **83** (it showed 75 before). The date range is Nov 2019 – Sep 2026.
4. The first month's `upi_growth_rate` is now blank instead of 0. This is correct: there is no previous month to compare with. Averages of growth become slightly more accurate.

## 2. Load the new tables
Home → Get Data → MySQL Database → localhost / digital_payments → tick:
- `seasonal_factors`, `forecast_vs_actual`, `anomalies`
- `phonepe_state_quarter`, `phonepe_state_category`, `phonepe_country_category`

Then in **Model view**, make sure there are **no automatic relationships** between these new tables and `transactions` (delete any Power BI created). Each new page uses one table on its own, so no relationships are needed.

## 3. Useful DAX measures (Modeling → New measure, on `transactions`)
```
Latest Month = MAX(transactions[date])
Latest UPI Volume = CALCULATE(SUM(transactions[upi_volume_lakh]), transactions[date] = [Latest Month])
UPI YoY % = CALCULATE(MAX(transactions[upi_yoy_growth]), transactions[date] = [Latest Month])
Festive Month = IF(MAX(transactions[month]) IN {1, 3, 8, 9, 10, 11}, "Festive", "Other")
```
On `forecast_vs_actual`:
```
Forecast MAPE % = AVERAGEX(forecast_vs_actual, ABS(forecast_vs_actual[error_pct]))
Inside 95% Band = SUM(forecast_vs_actual[inside_95]) & " of " & COUNTROWS(forecast_vs_actual)
```

## 4. Page 5 (new): Festivals & Forecast
- Clustered column: `seasonal_factors[month_name]` (X) vs `seasonal_factors[seasonal_factor]` (Y). Sort by month order (add a column `month_no` or sort manually). Conditional formatting: green if > 1, red if < 1.
- Line chart: `forecast_vs_actual[date]` (X), `actual` and `forecast` (Y).
- Cards: `Forecast MAPE %`, `Inside 95% Band`.

## 5. Page 6 (new): PhonePe States
- **Filled map**: Location = `phonepe_state_quarter[state]`, Color saturation = Sum of `count`. Set the field's Data category to **State or Province** (Column tools). Add ", India" if Bing places a state wrongly (add a column `state_full = [state] & ", India"`).
- Slicer: `phonepe_state_quarter[period]` set to **single select**, choose the latest quarter.
- Bar chart: `state` vs Sum of `count`, Top N = 10.
- 100% stacked bar: `phonepe_state_category[state]` vs `count`, Legend = `category`, with the same period slicer (sync slicers if the tables differ, or add a separate slicer on `phonepe_state_category[period]`).
- Text box: "PhonePe users only. Source: PhonePe Pulse open data."

## 6. Page 7 (new): Anomalies
- Table: `anomalies[method]`, `date`, `status`, `gap_pct`, `z_score`, sorted by z_score.
- Slicer: `anomalies[method]`.
