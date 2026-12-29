import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import get_data, kpi_row, page_setup, section
from src.app_data import covid_facts, covid_summary, method_covid_table, methods_indexed
from src.charts import covid_chart, covid_zoom_chart, method_drop_bar, methods_indexed_chart
from src.reports import to_csv_bytes

page_setup('COVID Impact', '🦠', 'How every payment method behaved before, during and after the 2020 lockdown.')
full = get_data()
methods = method_covid_table(full)
facts = covid_facts(full)
phases = covid_summary(full)

hit = methods.loc[methods['Drop vs pre-COVID peak (%)'].idxmin()]
best = methods.loc[methods['Drop vs pre-COVID peak (%)'].idxmax()]
fastest = methods.dropna(subset=['Months to recover']).sort_values('Months to recover').iloc[0]
not_back = methods[methods['Back above pre-COVID peak'] == 'Not yet']['Method'].tolist()

kpi_row([
    {'label': 'Hit hardest', 'value': hit['Method'], 'unit': f"{hit['Drop vs pre-COVID peak (%)']:.1f}% in {hit['Lockdown low']}",
     'foot': 'Largest lockdown drop', 'tone': 'down'},
    {'label': 'Most resilient', 'value': best['Method'], 'unit': f"{best['Drop vs pre-COVID peak (%)']:.1f}% in {best['Lockdown low']}",
     'foot': 'Smallest lockdown drop', 'tone': 'up'},
    {'label': 'Fastest recovery', 'value': fastest['Method'], 'unit': f"{int(fastest['Months to recover'])} months from the low",
     'foot': f"Back by {fastest['Back above pre-COVID peak']}", 'tone': 'up'},
    {'label': 'Not recovered', 'value': ', '.join(not_back) if not_back else 'None',
     'unit': 'Still below its pre-COVID peak', 'foot': 'As of the latest month', 'tone': 'down' if not_back else ''},
])

section('All payment methods', 'Each method is set to 100 in February 2020, so their paths are directly comparable. The red band is the lockdown.')
left, right = st.columns([3, 2])
with left:
    st.plotly_chart(methods_indexed_chart(methods_indexed(full)), width='stretch')
with right:
    st.plotly_chart(method_drop_bar(methods), width='stretch')
st.dataframe(methods, width='stretch', hide_index=True)
st.download_button('Download method table (CSV)', to_csv_bytes(methods), 'covid_by_method.csv', 'text/csv')

st.markdown('<div style="height:24px"></div>', unsafe_allow_html=True)
section('UPI deep dive', 'UPI through the four COVID phases.')
st.plotly_chart(covid_chart(full, facts), width='stretch')

left, right = st.columns([3, 2])
with left:
    st.plotly_chart(covid_zoom_chart(full), width='stretch')
with right:
    section('What happened', '')
    st.markdown(
        f"- The national lockdown began on **25 March 2020**. Every method fell in **April 2020**.\n"
        f"- UPI fell least ({facts['drop_pct']:.1f}%) and was back above its pre-COVID peak by "
        f"**{facts['recovered_date']:%B %Y}**, {facts['months_to_recover']} months later.\n"
        f"- Card payments fell hardest. Debit card volume never returned to its pre-COVID level.\n"
        f"- UPI volume is now about **{facts['multiple_vs_feb20']:.0f}x** the February 2020 level.")

section('UPI phase comparison', 'Averages for each phase, computed from the monthly RBI data.')
st.dataframe(phases, width='stretch', hide_index=True)
st.download_button('Download phase table (CSV)', to_csv_bytes(phases), 'covid_phases.csv', 'text/csv')

with st.expander('What this does and does not show'):
    st.markdown(
        '- The RBI data starts in November 2019, so the pre-COVID baseline is only four months. Comparisons with it are indicative.\n'
        '- Phase dates are set by this project: lockdown Mar-May 2020, recovery Jun 2020-Dec 2021, post-COVID from Jan 2022.\n'
        '- The debit card decline continued long after the lockdown, which is consistent with people moving to UPI, '
        'but this data cannot show individual users switching.\n'
        '- Other drivers grew at the same time (cheaper smartphones and data, QR codes at shops, government promotion), '
        'so COVID cannot be isolated as the cause.')
