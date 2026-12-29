import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from components import get_data, get_frozen, page_setup
from src.app_data import OOS_CSV, VALIDATION_CSV, fit_forecast, forecast_vs_actual, mape
from src.charts import forecast_chart
from src.reports import to_csv_bytes

page_setup('Forecast', '🔮')
full, frozen = get_data(), get_frozen()
comparison = forecast_vs_actual(full, frozen)

tab1, tab2, tab3 = st.tabs(['Tested forecast', 'Model comparison', 'New forecast'])

with tab1:
    st.write('This forecast was made using data only up to **January 2026** and saved before the newer RBI months were loaded. '
             'The months after January are real RBI figures, so this is a genuine out-of-sample test.')
    a, b, c = st.columns(3)
    a.metric('Average error (MAPE)', f"{mape(comparison['actual'], comparison['forecast']):.2f}%")
    b.metric('Actuals inside the 95% range', f"{int(comparison['inside_95'].sum())} of {len(comparison)}")
    c.metric('Months over-forecast', f"{int((comparison['error_pct'] > 0).sum())} of {len(comparison)}")
    st.plotly_chart(forecast_chart(full, frozen, 'Forecast made in advance vs actual RBI data', '2026-01-01'), width='stretch')
    shown = comparison.assign(date=comparison['date'].dt.strftime('%b %Y')).round(1)
    st.dataframe(shown, width='stretch', hide_index=True)
    st.caption('Positive error means the forecast was higher than the actual figure. Eight months is a small test, so treat the result as encouraging rather than conclusive.')

with tab2:
    st.write('The model was chosen by repeatedly testing each candidate on the training period only (rolling-origin validation).')
    if VALIDATION_CSV.exists():
        validation = pd.read_csv(VALIDATION_CSV)
        st.subheader('Validation on the training period (lower is better)')
        st.dataframe(validation.rename(columns={'mean': 'mean MAPE %', 'median': 'median MAPE %', 'max': 'worst MAPE %'}),
                     width='stretch', hide_index=True)
    if OOS_CSV.exists():
        st.subheader('Same models on the real Feb-Sep 2026 months')
        st.dataframe(pd.read_csv(OOS_CSV), width='stretch', hide_index=True)
        st.caption('Shown for transparency. The model was selected before these months were seen, so the best model here is not substituted afterwards.')

with tab3:
    st.write('Refit the same model on **all** available months and forecast further ahead.')
    horizon = st.slider('Months to forecast', 1, 12, 6)
    series = full.set_index('date')['upi_volume_lakh'].asfreq('MS')
    with st.spinner('Fitting model...'):
        future = fit_forecast(series, horizon)
    st.plotly_chart(forecast_chart(full, future, f'{horizon}-month forecast from {series.index[-1]:%b %Y}'), width='stretch')
    st.dataframe(future.assign(date=future['date'].dt.strftime('%b %Y')).round(0), width='stretch', hide_index=True)
    st.download_button('Download forecast (CSV)', to_csv_bytes(future), 'upi_forecast.csv', 'text/csv')
    st.warning('The forecast uses only past UPI volume. It ignores policy changes, festival timing and other outside factors, '
               'and the earlier test over-forecast every month, so treat the upper half of the range with care.')
