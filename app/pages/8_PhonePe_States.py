import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import get_data, kpi_row, page_setup, section
from src import phonepe
from src.charts import category_area, crosscheck_chart, state_category_bar, state_map, state_rank_bar
from src.reports import to_csv_bytes

GEOJSON_URL = ('https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/'
               'e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson')
GEO_CACHE = Path(__file__).resolve().parents[2] / 'data' / 'phonepe' / 'india_states_simplified.geojson'
METRICS = {'Transactions (crore)': 'count_cr', 'Amount (Rs crore)': 'amount_cr', 'Average ticket (Rs)': 'avg_ticket'}


@st.cache_data
def get_phonepe():
    data = phonepe.load()
    sq = data['state_quarter']
    sq['count_cr'] = sq['count'] / 1e7
    sq['amount_cr'] = sq['amount'] / 1e7
    sq['avg_ticket'] = sq['amount'] / sq['count']
    return data


@st.cache_data(show_spinner='Loading India map (first time only)...')
def get_geojson():
    if GEO_CACHE.exists():
        return json.loads(GEO_CACHE.read_text(encoding='utf-8'))
    try:
        with urllib.request.urlopen(GEOJSON_URL, timeout=10) as r:
            geo = phonepe.simplify_geojson(json.loads(r.read().decode('utf-8')))
        GEO_CACHE.write_text(json.dumps(geo, separators=(',', ':')), encoding='utf-8')
        return geo
    except Exception:
        return None


@st.cache_data
def map_figure(period, metric):
    view = get_phonepe()['state_quarter'].query('period == @period')
    geo = get_geojson()
    return state_map(view, METRICS[metric], metric, geo) if geo else None


@st.cache_data
def rank_figure(period, metric):
    view = get_phonepe()['state_quarter'].query('period == @period')
    return state_rank_bar(view, METRICS[metric], metric, top=10)


@st.cache_data
def type_figures(period):
    data = get_phonepe()
    top10 = data['state_quarter'].query('period == @period').nlargest(10, 'count')['state']
    return category_area(data['country_category']), state_category_bar(data['state_category'], period, top10)


@st.cache_data
def crosscheck(_rbi_rows):
    cross = phonepe.rbi_crosscheck(get_data(), get_phonepe()['country_category'])
    return cross, crosscheck_chart(cross)


page_setup('PhonePe State View', '🗺️', 'Where and how PhonePe users pay, by state and transaction type.',
           'India Digital Payments · PhonePe Pulse Data')
data = get_phonepe()
sq, cc = data['state_quarter'], data['country_category']
periods = sorted(sq['period'].unique())

period = st.selectbox('Quarter', periods, index=len(periods) - 1, width=220)
view = sq[sq['period'] == period]
top = view.loc[view['count'].idxmax()]
mix = cc[cc['period'] == period].set_index('category')['count']
mix = mix / mix.sum() * 100

kpi_row([
    {'label': 'Transactions', 'value': f"{view['count'].sum() / 1e7:,.0f} Cr", 'unit': f'All states, {period}',
     'foot': f"Rs {view['amount'].sum() / 1e12:,.1f} lakh crore value"},
    {'label': 'Top state', 'value': top['state'], 'unit': f"{top['count'] / view['count'].sum() * 100:.1f}% of all transactions",
     'foot': 'By transaction count'},
    {'label': 'Retail share', 'value': f"{mix.get('Retail', 0):.1f}%", 'unit': 'Payments to shops and merchants',
     'foot': f"P2P {mix.get('P2P', 0):.1f}% · Utility {mix.get('Utility', 0):.1f}%"},
    {'label': 'States and UTs', 'value': f"{view['state'].nunique()}", 'unit': 'Covered this quarter', 'foot': 'PhonePe Pulse, quarterly'},
])

tab_map, tab_types, tab_check, tab_table, tab_about = st.tabs(
    ['State map', 'Transaction types', 'Cross-check with RBI', 'State table', 'About this data'])


@st.fragment
def map_tab():
    metric = st.radio('Colour states by', list(METRICS), horizontal=True)
    left, right = st.columns([3, 2])
    with left:
        fig = map_figure(period, metric)
        if fig is not None:
            st.plotly_chart(fig, width='stretch', config={'displayModeBar': False, 'scrollZoom': False})
        else:
            st.info('The India map outline could not be downloaded (no internet). The ranking on the right still works.')
    with right:
        st.plotly_chart(rank_figure(period, metric), width='stretch', config={'displayModeBar': False})


with tab_map:
    map_tab()

with tab_types:
    st.caption('P2P = sending money to people. Retail = paying shops and merchants. Utility = bills and recharges.')
    area, state_mix = type_figures(period)
    left, right = st.columns(2)
    left.plotly_chart(area, width='stretch', config={'displayModeBar': False})
    right.plotly_chart(state_mix, width='stretch', config={'displayModeBar': False})

with tab_check:
    cross, fig = crosscheck(len(get_data()))
    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False})
    corr = cross['rbi_upi_lakh'].corr(cross['phonepe_lakh'])
    c1, c2, c3 = st.columns(3)
    c1.metric('Correlation with RBI', f'{corr:.3f}')
    c2.metric(f"PhonePe vs RBI UPI, {cross['period'].iloc[0]}", f"{cross['phonepe_share_pct'].iloc[0]:.0f}%")
    c3.metric(f"PhonePe vs RBI UPI, {cross['period'].iloc[-1]}", f"{cross['phonepe_share_pct'].iloc[-1]:.0f}%")
    st.caption("PhonePe's totals may include non-UPI payments, so the % is likely above its true UPI market share. "
               'Use it to compare trends, not as an exact market share.')

with tab_table:
    table = view[['state', 'count_cr', 'amount_cr', 'avg_ticket']].sort_values('count_cr', ascending=False).rename(columns={
        'state': 'State', 'count_cr': 'Transactions (crore)', 'amount_cr': 'Amount (Rs crore)', 'avg_ticket': 'Average ticket (Rs)'}).round(2)
    st.dataframe(table, width='stretch', hide_index=True, height=460)
    st.download_button(f'Download state table {period} (CSV)', to_csv_bytes(table), f'phonepe_states_{period}.csv', 'text/csv')

with tab_about:
    st.markdown(
        '- **Source:** PhonePe Pulse, the open dataset PhonePe publishes on GitHub. It covers PhonePe users only, not all of India.\n'
        '- **Period:** quarterly, 2018 Q1 to 2026 Q3, all 36 states and union territories.\n'
        '- PhonePe only splits transactions into three types: P2P, Retail and Utility. It does not publish sector splits such as '
        'food or travel, so this project does not show any.\n'
        "- PhonePe's totals may include all its payment types, not only UPI.")
