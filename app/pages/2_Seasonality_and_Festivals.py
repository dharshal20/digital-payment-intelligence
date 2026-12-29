import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import page_setup, sidebar_filters
from src.app_data import festival_table, festive_summary, seasonal_factors, year_overlay, yoy_pivot
from src.charts import seasonal_bar, year_overlay_chart, yoy_heatmap

page_setup('Seasonality and Festivals', '🪔')
full, view, start, end = sidebar_filters()

MIN_MONTHS = 36
basis = view if len(view) >= MIN_MONTHS else full
factors = seasonal_factors(basis)
summary = festive_summary(factors)

st.write('Which months are busier or quieter than the normal growth trend? Volumes are divided by the number of days in the month, '
         'and the long-run growth is removed, so what remains is the seasonal pattern.')

m1, m2, m3 = st.columns(3)
m1.metric('Strongest month', factors.idxmax(), f'{(factors.max() - 1) * 100:+.1f}% vs trend')
m2.metric('Weakest month', factors.idxmin(), f'{(factors.min() - 1) * 100:+.1f}% vs trend')
m3.metric('Festive vs other months', f"{summary['gap_pct_points']:+.1f} points")
if basis is view:
    st.caption(f"Based on your selected range: {view['date'].min():%b %Y} – {view['date'].max():%b %Y} ({len(view)} months).")
else:
    st.warning(f'Seasonality needs at least {MIN_MONTHS} months to be reliable. You selected {len(view)}, '
               f'so this section uses all {len(full)} months. The charts below still follow your range.')

st.plotly_chart(seasonal_bar(factors), width='stretch')
st.caption('Bars with a magenta outline are festive months. Hover a bar to see its festivals.')

st.subheader('Festival calendar')
st.dataframe(festival_table(factors), width='stretch', hide_index=True)

st.subheader('Compare the same months across years')
years = sorted(view['year'].unique())
chosen = st.multiselect('Years', years, default=years[-3:])
indexed = st.radio('Show', ['Daily volume', 'Indexed (January = 100)'], horizontal=True) == 'Indexed (January = 100)'
if chosen:
    st.plotly_chart(year_overlay_chart(year_overlay(view, chosen, indexed), indexed), width='stretch')
else:
    st.info('Select at least one year.')

st.subheader('Year-over-year growth by month')
st.plotly_chart(yoy_heatmap(yoy_pivot(view)), width='stretch')

with st.expander('What this does and does not show'):
    st.markdown(
        '- The seasonal effect is real but modest, a few percent either side of trend.\n'
        '- February looks low in raw numbers mostly because it is a shorter month; the daily view corrects for that.\n'
        '- Festivals follow the lunar calendar, so some move between months by year (Diwali: Oct or Nov; Janmashtami: Aug or Sep; Navratri: Sep or Oct). The calendar above uses each festival\'s usual month.\n'
        '- Not every festive month is above trend: January and August sit slightly below it, while October, March and November are the strongest.\n'
        '- The pattern is **consistent with** festive-season spending, but this dataset cannot prove the cause.\n'
        '- 2019 has only two months and 2026 is a partial year, so those lines are shorter.\n'
        '- The estimate rests on about seven yearly cycles, so treat the exact percentages as approximate.')
