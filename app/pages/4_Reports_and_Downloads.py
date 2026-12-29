import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import get_frozen, need_enough_months, page_setup, sidebar_filters
from src.app_data import METRICS, compute_kpis, forecast_vs_actual, seasonal_factors
from src.reports import build_pdf, build_sheets, to_csv_bytes, to_excel_bytes

page_setup('Reports and Downloads', '📥')
full, view, start, end = sidebar_filters()
need_enough_months(view)

st.write('Download what you are currently looking at. Everything follows the date range chosen in the sidebar.')
metric_label = st.selectbox('Measure for the rolling-average sheet and chart', list(METRICS.keys()))
windows = sorted(st.multiselect('Rolling windows (months)', [2, 3, 6, 9, 12, 18, 24], default=[3, 12]))
include_forecast = st.checkbox('Include the tested forecast comparison', value=True)

kpis = compute_kpis(full, view)
factors = seasonal_factors(full)
comparison = forecast_vs_actual(full, get_frozen()) if include_forecast else None
column = METRICS[metric_label]

st.subheader('Preview of the summary')
st.json({k: (round(v, 2) if isinstance(v, float) else v) for k, v in kpis.items()})

c1, c2, c3 = st.columns(3)
c1.download_button('Data (CSV)', to_csv_bytes(view), 'upi_data_selected_range.csv', 'text/csv', width='stretch')
c2.download_button('Workbook (Excel)', to_excel_bytes(build_sheets(view, kpis, factors, comparison, windows, column)),
                   'upi_report.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', width='stretch')
c3.download_button('Report (PDF)', build_pdf(view, kpis, column, metric_label, windows, comparison),
                   'upi_report.pdf', 'application/pdf', width='stretch')

st.caption('The Excel workbook has sheets for the summary, the selected data, rolling averages, seasonality, the data dictionary and (optionally) the forecast comparison.')
