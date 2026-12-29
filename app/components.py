import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from src.app_data import filter_range, load_final, load_frozen, month_labels

SOURCE_NOTE = ('Source: Reserve Bank of India, Payment System Indicators (Table 45). '
               'Monthly national figures; the most recent months are provisional.')

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
:root { --bg:#090909; --panel:#151515; --line:#292929; --text:#F2F0F5; --muted:#A09CA8;
        --up:#00C781; --down:#D7193F; --accent:#7138C8; }
html, body, .stApp, [data-testid="stSidebar"], button, input, textarea, select,
.stMarkdown, [data-testid="stMetric"] { font-family:'Montserrat', sans-serif !important; }
.stApp, [data-testid="stHeader"] { background:var(--bg); color:var(--text); }
[data-testid="stSidebar"] { background:var(--panel); border-right:1px solid var(--line); }
.block-container { padding-top:4rem; max-width:1280px; }
h1, h2, h3 { font-family:'Montserrat', sans-serif !important; color:var(--text); letter-spacing:-0.015em; }

.page-head { border-bottom:1px solid var(--line); padding-bottom:18px; margin-bottom:26px; }
.page-head .eyebrow { font-size:0.72rem; font-weight:600; letter-spacing:0.14em; text-transform:uppercase; color:var(--muted); }
.page-head .title { font-size:2.1rem; font-weight:800; line-height:1.15; margin:6px 0 6px; color:var(--text); }
.page-head .sub { font-size:0.95rem; color:var(--muted); }

.kpi-grid { display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:16px; margin-bottom:34px; }
.kpi { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:18px 20px;
       display:flex; flex-direction:column; justify-content:space-between; min-height:150px; }
.kpi .label { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:0.78rem; font-weight:600; letter-spacing:0.06em; text-transform:uppercase; color:var(--muted); }
.kpi .value { font-size:2rem; font-weight:700; color:var(--text); margin-top:10px; line-height:1.1; white-space:nowrap; }
.kpi .value.long { font-size:1.45rem; }
.kpi .unit { font-size:0.8rem; color:var(--muted); margin-top:4px; }
.kpi .foot { font-size:0.8rem; font-weight:600; margin-top:12px; padding-top:10px; border-top:1px solid var(--line); color:var(--muted); }
.kpi .foot.up { color:var(--up); } .kpi .foot.down { color:var(--down); }
@media (max-width: 900px) { .kpi-grid { grid-template-columns:repeat(2, minmax(0, 1fr)); } }

.section { margin:8px 0 14px; }
.section .title { font-size:1.15rem; font-weight:700; color:var(--text); }
.section .note { font-size:0.85rem; color:var(--muted); margin-top:2px; }

[data-testid="stMetric"] { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:16px 18px; height:100%; }
[data-testid="stColumn"] > div, [data-testid="stHorizontalBlock"] { align-items:stretch; }
[data-testid="stMetricLabel"] p { font-size:0.78rem; font-weight:600; letter-spacing:0.06em; text-transform:uppercase; color:var(--muted); }
[data-testid="stMetricValue"] { font-weight:700; }
[data-testid="stPlotlyChart"] { background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:6px; }
[data-testid="stExpander"] details { background:var(--panel); border:1px solid var(--line); border-radius:10px; }
</style>
"""


def apply_theme():
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def page_header(title, subtitle='', eyebrow='India Digital Payments · RBI Data'):
    st.markdown(f'<div class="page-head"><div class="eyebrow">{eyebrow}</div>'
                f'<div class="title">{title}</div><div class="sub">{subtitle}</div></div>', unsafe_allow_html=True)


def section(title, note=''):
    st.markdown(f'<div class="section"><div class="title">{title}</div>'
                f'<div class="note">{note}</div></div>', unsafe_allow_html=True)


def kpi_row(cards):
    html = ''
    for c in cards:
        tone = c.get('tone', '')
        html += (f'<div class="kpi"><div><div class="label">{c["label"]}</div>'
                 f'<div class="value{" long" if len(str(c["value"])) > 9 else ""}">{c["value"]}</div><div class="unit">{c.get("unit", "")}</div></div>'
                 f'<div class="foot {tone}">{c.get("foot", "&nbsp;")}</div></div>')
    st.markdown(f'<div class="kpi-grid">{html}</div>', unsafe_allow_html=True)


@st.cache_data
def get_data():
    return load_final()


@st.cache_data
def get_frozen():
    return load_frozen()


def page_setup(title, icon, subtitle='', eyebrow='India Digital Payments · RBI Data'):
    st.set_page_config(page_title=f'{title} | UPI Intelligence', page_icon=icon, layout='wide')
    apply_theme()
    page_header(title, subtitle, eyebrow)


def sidebar_filters():
    full = get_data()
    labels = month_labels(full)
    st.sidebar.header('Filters')
    start_label, end_label = st.sidebar.select_slider(
        'Date range', options=labels, value=(labels[0], labels[-1]), key='date_range')
    start = pd.to_datetime(start_label, format='%b %Y')
    end = pd.to_datetime(end_label, format='%b %Y')
    view = filter_range(full, start, end)
    st.sidebar.caption(f'{len(view)} months selected')
    st.sidebar.caption(SOURCE_NOTE)
    return full, view, start, end


def need_enough_months(view, minimum=2):
    if len(view) < minimum:
        st.warning(f'Please select at least {minimum} months in the date range.')
        st.stop()
