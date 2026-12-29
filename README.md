# Digital Payment Intelligence Dashboard: India UPI Analysis

Analysis, forecasting and an interactive dashboard built on official Reserve Bank of India (RBI) payment data.

## Data
- Source: RBI Payment System Indicators (Table 45), monthly, national level
- Coverage: Nov 2019 to Sep 2026 (83 months), merged from two RBI releases
- Units: volume in Lakh transactions, value in Rs Crore
- The most recent months are marked provisional by RBI
- Second source: PhonePe Pulse open data (github.com/PhonePe/pulse), quarterly, 2018 Q1 to 2026 Q3, 36 states and UTs, PhonePe users only

## What the project does
1. **Cleaning** (`notebooks/01_data_cleaning.ipynb`): extracts the needed columns from RBI's multi-header Excel file, checks the column headers so a layout change fails loudly, merges the two releases and checks for gaps, duplicates and revisions.
2. **Features and seasonality** (`notebooks/02_analysis.ipynb`): rolling averages, year-over-year growth, financial-year columns, daily-average volume, and seasonal factors with the growth trend removed.
3. **Forecasting** (`notebooks/03_forecasting.ipynb`): models compared with rolling-origin validation on data through Jan 2026 only. The chosen model's forecast was frozen, then compared with the real Feb to Sep 2026 RBI figures.
4. **Interactive dashboard** (`app/`): Streamlit app with date filters, selectable rolling windows, payment-method comparison, festival and seasonality views, forecast pages and downloadable CSV, Excel and PDF reports.
5. **Festivals and COVID**: festive months (Jan, Mar, Aug, Sep, Oct, Nov) compared with the seasonal pattern; COVID phases and the lockdown drop and recovery for all six payment methods.
6. **Anomaly detection**: STL decomposition with z-scores (two passes, so one shock does not distort later months), cross-checked by an Isolation Forest model.
7. **PhonePe state view**: state map and ranking, P2P/Retail/Utility mix, and a quarterly cross-check against RBI.
8. **Automation** (`scripts/run_pipeline.py`): one command extracts, validates, rebuilds features, seasonal factors, anomalies and forecast scoring, optionally refreshes PhonePe data and loads MySQL, and writes a log.
9. **Tests** (`tests/`): automated checks for features, the extractor, data integrity and report generation.

## Key results (from the code outputs)
- Forecast trained through Jan 2026: average error on the 8 real months after it was 1.68%, with all 8 actuals inside the 95% interval. The forecast was above the actual figure in every month, consistent with slowing growth.
- After removing trend and month length, October is the strongest month (about 3% above trend) and May the weakest (about 4.5% below). This is consistent with a festive-season effect but does not prove it.
- UPI accounted for 85.2% of RBI's Total - Retail volume in 2025.
- April 2020 lockdown: UPI fell 24.6% below its pre-COVID peak and recovered in 2 months; debit card volume never returned to its pre-COVID level.
- April 2020 is flagged as an anomaly for all six payment methods.

## Run it
```
pip install -r requirements.txt
jupyter notebook            # run notebooks 01, 02, 03 in order
streamlit run app/Home.py   # open the dashboard
pytest tests                # run the tests
python scripts/run_pipeline.py                       # rebuild everything from data/raw
python scripts/run_pipeline.py --new-file new.xlsx   # add a new RBI release
python scripts/run_pipeline.py --mysql               # also load MySQL (asks for password)
```

## Folder structure
```
data/raw/        original RBI Excel files
data/cleaned/    merged and feature-engineered CSVs
notebooks/       cleaning, analysis, forecasting
src/             extraction, features, forecasting, charts, reports
app/             Streamlit app (Home.py and pages/)
tests/           pytest tests
outputs/         forecasts, validation tables, charts
sql/             MySQL queries
scripts/         pipeline and MySQL loader
data/phonepe/    PhonePe Pulse extracts
logs/            pipeline run logs
```

## Limitations
- RBI data is national and monthly. State data comes from PhonePe only and covers PhonePe users, not all of India. No spending-sector breakdown exists in either source.
- The pre-COVID baseline is only four months (data starts Nov 2019).
- Forecasts use only past UPI volume and cannot anticipate policy or economic changes.
- Seasonal estimates rest on about seven yearly cycles and are approximate.
- Eight months is a small out-of-sample test.

## Status
Done: cleaning, features, seasonality and festivals, COVID analysis, forecasting with out-of-sample test, anomaly detection, PhonePe state view, Streamlit dashboard, automation pipeline, MySQL loader (all tables) and SQL queries, Power BI update guide (`powerbi/dashboard_setup.md`).
