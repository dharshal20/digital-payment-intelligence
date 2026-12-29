import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import get_data, kpi_row, page_setup, section
from src.app_data import METHODS, anomaly_table, detect_anomalies
from src.charts import anomaly_chart, anomaly_z_chart
from src.reports import to_csv_bytes

page_setup('Anomaly Detection', '🚨', 'Months where a payment method behaved very differently from its usual trend and season.')
full = get_data()

c1, c2 = st.columns([2, 3])
method = c1.selectbox('Payment method', list(METHODS), index=0)
threshold = c2.slider('Anomaly threshold (z-score)', 2.0, 4.0, 3.0, 0.25,
                      help='Higher means stricter: only very unusual months get flagged.')
column = METHODS[method]
d = detect_anomalies(full, column, z_threshold=threshold, watch_threshold=threshold - 0.5)
table = anomaly_table(d, column)
anom = d[d['status'] == 'Anomaly']
both = d[(d['status'] == 'Anomaly') & d['ml_flag']]
worst = d.loc[d['z_score'].abs().idxmax()]

kpi_row([
    {'label': 'Months checked', 'value': f'{len(d)}', 'unit': f"{d['date'].min():%b %Y} to {d['date'].max():%b %Y}", 'foot': method},
    {'label': 'Anomalies', 'value': f'{len(anom)}', 'unit': f'|z| above {threshold:g}',
     'foot': f"{len(d[d['status'] == 'Watch'])} more on watch", 'tone': 'down' if len(anom) else ''},
    {'label': 'Both methods agree', 'value': f'{len(both)}', 'unit': 'Statistical test and Isolation Forest',
     'foot': 'Strongest evidence', 'tone': 'up' if len(both) else ''},
    {'label': 'Most unusual month', 'value': f"{worst['date']:%b %Y}", 'unit': f"{worst['gap_pct']:+.1f}% vs expected",
     'foot': f"z = {worst['z_score']:.2f}", 'tone': 'down' if worst['gap_pct'] < 0 else 'up'},
])

section('Actual vs expected', 'Red = anomaly, magenta = on watch, green ring = flagged only by the Isolation Forest model. Log scale.')
st.plotly_chart(anomaly_chart(d, column, f'{method} volume (Lakh)'), width='stretch')
st.plotly_chart(anomaly_z_chart(d), width='stretch')

section('Flagged months', 'Every month flagged by either method, with known context where there is one.')
st.dataframe(table, width='stretch', hide_index=True)
st.download_button('Download flagged months (CSV)', to_csv_bytes(table), f'anomalies_{method.lower().replace(" ", "_")}.csv', 'text/csv')

with st.expander('How this works'):
    st.markdown(
        '1. **Expected value.** Each month is split into trend, seasonal pattern and leftover (STL decomposition, on daily-average '
        'volume so 28- and 31-day months are comparable).\n'
        '2. **Z-score.** The leftover is measured in standard deviations. Beyond the threshold is an anomaly; '
        'within 0.5 of it is on watch.\n'
        '3. **Two passes.** Big shocks such as April 2020 are removed and the model is refitted, so one crash does not make '
        'every later April look unusually high.\n'
        '4. **Second opinion (ML).** An Isolation Forest looks at the z-score and the month-on-month change together and flags '
        'the 5% most isolated months. Months flagged by both are the strongest evidence.\n\n'
        '**Limits:** an anomaly means *unusual*, not *wrong*. The context column links flags to known events where one exists; '
        'this data alone cannot prove the cause.')
