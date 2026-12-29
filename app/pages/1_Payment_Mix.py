import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from components import need_enough_months, page_setup, sidebar_filters
from src.charts import method_lines, payment_mix_area, upi_share_line

page_setup('Payment Methods', '🧾')
full, view, start, end = sidebar_filters()
need_enough_months(view)

st.write('How UPI compares with the other payment methods in the RBI table.')
log_scale = st.toggle('Log scale (makes smaller methods visible)', value=True)

col_a, col_b = st.columns(2)
col_a.plotly_chart(method_lines(view, log_scale), width='stretch')
col_b.plotly_chart(payment_mix_area(view), width='stretch')
st.plotly_chart(upi_share_line(view), width='stretch')

first, last = view.iloc[0], view.iloc[-1]
st.info(f"In {first['date']:%b %Y}, UPI was {first['upi_share_of_retail_pct']:.1f}% of RBI's 'Total - Retail' volume. "
        f"In {last['date']:%b %Y} it was {last['upi_share_of_retail_pct']:.1f}%.")
st.caption("The mix chart compares only the six methods shown (UPI, NEFT, IMPS, credit card, debit card, wallet), not every payment type RBI reports.")
