import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import get_data, page_setup
from src.app_data import DATA_DICTIONARY

page_setup('About the Data', 'ℹ️')
full = get_data()

st.markdown(f"""
**Source:** Reserve Bank of India, Payment System Indicators (Table 45).
**Coverage:** {full['date'].min():%b %Y} to {full['date'].max():%b %Y} ({len(full)} months), national level, monthly.
**Units:** volumes in Lakh transactions (1 Lakh = 100,000), values in Rs Crore (1 Crore = 10,000,000).
""")

st.subheader('Data dictionary')
st.dataframe(DATA_DICTIONARY, width='stretch', hide_index=True)

st.subheader('Limitations')
st.markdown(
    '- The data is national and monthly. There is no breakdown by state, bank, app or what the money was spent on.\n'
    '- Only a few dozen yearly seasonal observations exist, so seasonal percentages are approximate.\n'
    '- The most recent RBI months are provisional and may be revised.\n'
    '- Forecasts use only past UPI volume and cannot anticipate policy or economic changes.\n'
    '- Festival effects are inferred from timing and are not proven causes.')

st.subheader('Method summary')
st.markdown(
    '1. Two RBI releases were merged after checking that overlapping months matched.\n'
    '2. Rolling averages, year-over-year growth and daily volume were added.\n'
    '3. A forecasting model was chosen using only data up to January 2026, then tested on later real months.')
