from io import BytesIO

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

from .app_data import DATA_DICTIONARY, add_rolling


def to_csv_bytes(df):
    return df.to_csv(index=False).encode('utf-8')


def to_excel_bytes(sheets):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=False)
    return buffer.getvalue()


def build_sheets(view, kpis, factors, comparison, rolling_windows, column):
    kpi_table = pd.DataFrame({'measure': list(kpis.keys()), 'value': [str(v) for v in kpis.values()]})
    sheets = {
        'Summary': kpi_table,
        'Data': view,
        'Rolling': add_rolling(view, column, rolling_windows),
        'Seasonality': factors.reset_index().rename(columns={'index': 'month'}),
        'Data dictionary': DATA_DICTIONARY,
    }
    if comparison is not None and len(comparison):
        sheets['Forecast vs actual'] = comparison
    return sheets


def _text_page(pdf, title, lines):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, title, fontsize=20, fontweight='bold')
    y = 0.88
    for line in lines:
        fig.text(0.08, y, line, fontsize=11)
        y -= 0.035
    pdf.savefig(fig)
    plt.close(fig)


def build_pdf(view, kpis, column, label, windows, comparison=None):
    buffer = BytesIO()
    with PdfPages(buffer) as pdf:
        lines = [
            f"Period: {view['date'].min():%b %Y} to {view['date'].max():%b %Y} ({kpis['months']} months)",
            f"Latest month ({kpis['latest_month']}): {kpis['latest_volume']:,.0f} Lakh UPI transactions",
            f"Latest month value: Rs {kpis['latest_value']:,.0f} Crore",
            f"Year-over-year growth: {kpis['yoy_growth']:.1f}%" if kpis['yoy_growth'] is not None else 'Year-over-year growth: not available',
            f"UPI share of RBI retail volume: {kpis['upi_share']:.1f}%",
            f"Average ticket size: Rs {kpis['avg_ticket']:,.0f}",
            '',
            'Source: Reserve Bank of India, Payment System Indicators (Table 45).',
            'Monthly national figures. Latest releases are marked provisional by RBI.',
        ]
        _text_page(pdf, 'Digital Payment Intelligence Report', lines)
        rolled = add_rolling(view, column, windows)
        fig, ax = plt.subplots(figsize=(11.69, 6))
        ax.plot(rolled['date'], rolled[column], color='#9aa5b1', label='Monthly')
        for w in windows:
            ax.plot(rolled['date'], rolled[f'{w}-month average'], linewidth=2.5, label=f'{w}-month average')
        ax.set_title(f'{label} with rolling averages')
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        pdf.savefig(fig)
        plt.close(fig)
        if comparison is not None and len(comparison):
            fig, ax = plt.subplots(figsize=(11.69, 6))
            ax.plot(comparison['date'], comparison['actual'], marker='o', color='#264653', label='Actual (RBI)')
            ax.plot(comparison['date'], comparison['forecast'], marker='o', linestyle='--', color='#e76f51', label='Forecast (frozen)')
            ax.fill_between(comparison['date'], comparison['lower_95'], comparison['upper_95'], alpha=0.2, color='#e76f51')
            ax.set_title('Forecast made in advance vs actual RBI figures')
            ax.legend()
            ax.grid(alpha=0.3)
            fig.tight_layout()
            pdf.savefig(fig)
            plt.close(fig)
    return buffer.getvalue()
