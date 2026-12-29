import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

from components import kpi_row, need_enough_months, page_setup, section, sidebar_filters
from src.app_data import METRICS, add_rolling, compute_kpis
from src.charts import trend_with_rolling
from src.reports import to_csv_bytes

page_setup('Digital Payment Intelligence', '💳', 'Monthly UPI and digital payment trends across India, built on official RBI data.')

full, view, start, end = sidebar_filters()
need_enough_months(view)
kpis = compute_kpis(full, view)

mom = kpis['mom_growth']
first, last = view.iloc[0], view.iloc[-1]
range_label = f"{first['date']:%b %Y} – {last['date']:%b %Y}"
growth = (last['upi_volume_lakh'] / first['upi_volume_lakh'] - 1) * 100
years = (len(view) - 1) / 12
cagr = ((last['upi_volume_lakh'] / first['upi_volume_lakh']) ** (1 / years) - 1) * 100 if years >= 1 else None
share_change = last['upi_share_of_retail_pct'] - first['upi_share_of_retail_pct']
kpi_row([
    {'label': 'Avg monthly UPI volume', 'value': f"{view['upi_volume_lakh'].mean():,.0f}", 'unit': f"Lakh transactions per month, {len(view)} months",
     'foot': f"Peak: {view['upi_volume_lakh'].max():,.0f} in {view.loc[view['upi_volume_lakh'].idxmax(), 'date']:%b %Y}"},
    {'label': 'Growth in range', 'value': f"{growth:+,.0f}%", 'unit': f"Monthly UPI volume, {range_label}",
     'foot': f"≈ {cagr:.1f}% per year" if cagr is not None else 'Pick 13+ months for a yearly rate',
     'tone': 'up' if growth >= 0 else 'down'},
    {'label': 'Total in range', 'value': f"{kpis['period_volume'] / 100:,.0f} Cr", 'unit': f"UPI transactions in {len(view)} months",
     'foot': f"₹{kpis['period_value'] / 1e5:,.1f} lakh crore value"},
    {'label': 'UPI share of retail', 'value': f"{last['upi_share_of_retail_pct']:.1f}%", 'unit': f"In {last['date']:%b %Y}",
     'foot': f"{'▲' if share_change >= 0 else '▼'} {share_change:+.1f} pts since {first['date']:%b %Y}",
     'tone': 'up' if share_change >= 0 else 'down'},
])

section('Trend with rolling averages', 'Pick a measure and one or more smoothing windows.')
left, right = st.columns([2, 2])
metric_label = left.selectbox('Measure', list(METRICS.keys()))
windows = right.multiselect('Rolling window (months)', [2, 3, 6, 9, 12, 18, 24], default=[3, 12])
festive = st.checkbox('Highlight festive months', value=True)

if not windows:
    st.info('Choose at least one rolling window to see the smoothed lines.')
fig = trend_with_rolling(full, METRICS[metric_label], metric_label, sorted(windows), start, end, festive)
st.plotly_chart(fig, width='stretch')

with st.expander('How to read this chart'):
    st.markdown(
        '- The thin light line is the raw monthly number, which jumps around.\n'
        '- A **3-month average** smooths short-term noise. A **12-month average** shows the long-run direction.\n'
        '- Averages use earlier months too, so the lines are complete even at the start of your selected range.\n'
        '- The shaded violet bands mark the festive months: January (Makar Sankranti, Pongal), March (Holi, Gudi Padwa), August (Raksha Bandhan), September (Janmashtami, Ganesh Chaturthi), October (Navratri, Durga Puja, Dussehra) and November (Diwali). The bands show timing only and do not prove the festivals caused any change.')

table = add_rolling(view, METRICS[metric_label], sorted(windows))
with st.expander('Show the numbers'):
    st.dataframe(table.round({c: 2 for c in table.columns if c != 'date'}), width='stretch', hide_index=True)
    st.download_button('Download these rows (CSV)', to_csv_bytes(table), 'rolling_view.csv', 'text/csv')
