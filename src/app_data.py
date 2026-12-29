from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.statespace.sarimax import SARIMAX

ROOT = Path(__file__).resolve().parents[1]
FINAL_CSV = ROOT / 'data' / 'cleaned' / 'final.csv'
FROZEN_CSV = ROOT / 'outputs' / 'forecast_frozen_trained_to_jan2026.csv'
VALIDATION_CSV = ROOT / 'outputs' / 'rolling_origin_validation.csv'
OOS_CSV = ROOT / 'outputs' / 'oos_all_models.csv'

METRICS = {
    'UPI volume (Lakh transactions)': 'upi_volume_lakh',
    'UPI value (Rs Crore)': 'upi_value_cr',
    'Average UPI ticket size (Rs)': 'avg_upi_txn_value',
    'Month-on-month growth (%)': 'upi_growth_rate',
}

METHODS = {
    'UPI': 'upi_volume_lakh',
    'NEFT': 'neft_volume_lakh',
    'IMPS': 'imps_volume_lakh',
    'Credit card': 'credit_card_vol',
    'Debit card': 'debit_card_vol',
    'Wallet': 'wallet_vol',
}

MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

DATA_DICTIONARY = pd.DataFrame([
    ('date', 'First day of the reporting month', 'date'),
    ('upi_volume_lakh', 'Number of UPI transactions', 'Lakh'),
    ('upi_value_cr', 'Total value of UPI transactions', 'Rs Crore'),
    ('neft_volume_lakh / imps_volume_lakh / rtgs_volume_lakh', 'Transactions by NEFT, IMPS, RTGS', 'Lakh'),
    ('credit_card_vol / debit_card_vol / wallet_vol', 'Transactions by credit card, debit card, prepaid wallet', 'Lakh'),
    ('total_retail_vol / total_digital_vol', 'RBI totals for retail and all digital payments', 'Lakh'),
    ('year, month, month_name, quarter', 'Calendar parts of the date', 'text / number'),
    ('financial_year, fy_quarter', 'Indian financial year (April to March), e.g. 2025-26', 'text / number'),
    ('days_in_month', 'Number of days in that month', 'days'),
    ('upi_daily_volume', 'UPI volume divided by days in month (fair comparison across months)', 'Lakh per day'),
    ('upi_growth_rate', 'Change in UPI volume from the previous month', 'percent'),
    ('upi_yoy_growth', 'Change in UPI volume from the same month last year', 'percent'),
    ('avg_upi_txn_value', 'UPI value divided by UPI volume', 'Rs per transaction'),
    ('upi_vol_3m_avg / upi_vol_12m_avg', 'Rolling average of UPI volume over 3 / 12 months', 'Lakh'),
    ('upi_share_of_retail_pct', 'UPI volume as a share of the RBI Total - Retail volume', 'percent'),
], columns=['column', 'meaning', 'unit'])


def load_final(path=FINAL_CSV):
    df = pd.read_csv(path, parse_dates=['date'])
    return df.sort_values('date').reset_index(drop=True)


def load_frozen(path=FROZEN_CSV):
    return pd.read_csv(path, parse_dates=['date'])


def month_labels(df):
    return df['date'].dt.strftime('%b %Y').tolist()


def filter_range(df, start, end):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    return df[(df['date'] >= start) & (df['date'] <= end)].reset_index(drop=True)


def add_rolling(df, column, windows):
    out = df[['date', column]].copy()
    for w in windows:
        out[f'{w}-month average'] = df[column].rolling(w).mean()
    return out


def compute_kpis(full, view):
    latest = view.iloc[-1]
    row = full[full['date'] == latest['date']].iloc[0]
    return {
        'latest_month': latest['date'].strftime('%b %Y'),
        'latest_volume': float(latest['upi_volume_lakh']),
        'latest_value': float(latest['upi_value_cr']),
        'mom_growth': None if pd.isna(row['upi_growth_rate']) else float(row['upi_growth_rate']),
        'yoy_growth': None if pd.isna(row['upi_yoy_growth']) else float(row['upi_yoy_growth']),
        'upi_share': float(row['upi_share_of_retail_pct']),
        'avg_ticket': float(row['avg_upi_txn_value']),
        'period_volume': float(view['upi_volume_lakh'].sum()),
        'period_value': float(view['upi_value_cr'].sum()),
        'months': int(len(view)),
    }


def seasonal_factors(df):
    daily = df.set_index('date')['upi_daily_volume'].asfreq('MS')
    parts = seasonal_decompose(daily, model='multiplicative', period=12)
    factors = parts.seasonal.groupby(parts.seasonal.index.month).mean()
    return pd.Series(factors.values, index=MONTHS, name='seasonal_factor')


FESTIVALS = {
    'Jan': ['Makar Sankranti', 'Pongal'],
    'Mar': ['Holi', 'Gudi Padwa'],
    'Aug': ['Raksha Bandhan'],
    'Sep': ['Krishna Janmashtami', 'Ganesh Chaturthi'],
    'Oct': ['Navratri', 'Durga Puja', 'Dussehra'],
    'Nov': ['Diwali'],
}
FESTIVE_MONTHS = tuple(FESTIVALS)

COVID_PHASES = [
    ('Pre-COVID', '2019-11-01', '2020-02-01'),
    ('Lockdown', '2020-03-01', '2020-05-01'),
    ('Recovery', '2020-06-01', '2021-12-01'),
    ('Post-COVID', '2022-01-01', '2100-01-01'),
]


def festival_table(factors):
    rows = []
    for m in MONTHS:
        rows.append({'Month': m, 'Festivals': ', '.join(FESTIVALS.get(m, [])) or '-',
                     'Festive month': m in FESTIVALS, 'Effect vs trend (%)': round((factors[m] - 1) * 100, 2)})
    return pd.DataFrame(rows)


def covid_phase(date):
    for name, a, b in COVID_PHASES:
        if pd.Timestamp(a) <= date <= pd.Timestamp(b):
            return name
    return None


def covid_summary(df):
    d = df.copy()
    d['phase'] = d['date'].apply(covid_phase)
    rows = []
    for name, a, b in COVID_PHASES:
        g = d[d['phase'] == name]
        if g.empty:
            continue
        rows.append({'Phase': name, 'From': g['date'].min().strftime('%b %Y'), 'To': g['date'].max().strftime('%b %Y'),
                     'Months': len(g), 'Avg daily volume (Lakh)': round(g['upi_daily_volume'].mean(), 1),
                     'Avg monthly growth (%)': round(g['upi_growth_rate'].mean(), 2),
                     'Avg UPI share of retail (%)': round(g['upi_share_of_retail_pct'].mean(), 1),
                     'Avg ticket size (Rs)': round(g['avg_upi_txn_value'].mean(), 0)})
    return pd.DataFrame(rows)


def covid_facts(df):
    s = df.set_index('date')['upi_volume_lakh']
    pre_peak = s.loc[:'2020-02-01'].max()
    trough_date = s.loc['2020-03-01':'2020-06-01'].idxmin()
    recovered = s.loc[trough_date:][s.loc[trough_date:] >= pre_peak].index[0]
    feb20 = s.loc['2020-02-01']
    return {'pre_peak': float(pre_peak), 'trough_date': trough_date, 'trough': float(s[trough_date]),
            'drop_pct': float((s[trough_date] / pre_peak - 1) * 100), 'recovered_date': recovered,
            'months_to_recover': int((recovered.year - trough_date.year) * 12 + recovered.month - trough_date.month),
            'latest_date': s.index[-1], 'multiple_vs_feb20': float(s.iloc[-1] / feb20)}


def method_covid_table(df):
    d = df.set_index('date')
    rows = []
    for name, col in METHODS.items():
        s = d[col]
        pre = s.loc[:'2020-02-01'].max()
        low = s.loc['2020-03-01':'2020-08-01'].idxmin()
        after = s.loc[low:]
        rec = after[after >= pre]
        rec_date = rec.index[0] if len(rec) else None
        rows.append({'Method': name, 'Lockdown low': low.strftime('%b %Y'),
                     'Drop vs pre-COVID peak (%)': round((s[low] / pre - 1) * 100, 1),
                     'Back above pre-COVID peak': rec_date.strftime('%b %Y') if rec_date is not None else 'Not yet',
                     'Months to recover': (rec_date.year - low.year) * 12 + rec_date.month - low.month if rec_date is not None else None,
                     f"{s.index[-1]:%b %Y} vs Feb 2020 (x)": round(s.iloc[-1] / s.loc['2020-02-01'], 2)})
    return pd.DataFrame(rows)


def methods_indexed(df, end='2021-12-01'):
    d = df[df['date'] <= end].set_index('date')
    base = d.loc['2020-02-01']
    return {name: d[col] / base[col] * 100 for name, col in METHODS.items()}


def festive_summary(factors, festive=FESTIVE_MONTHS):
    festive_mean = factors[list(festive)].mean()
    other_mean = factors.drop(list(festive)).mean()
    return {'festive': float(festive_mean), 'other': float(other_mean), 'gap_pct_points': float((festive_mean - other_mean) * 100)}


def year_overlay(df, years, indexed):
    d = df[df['year'].isin(years)].copy()
    col = 'upi_daily_volume'
    if indexed:
        base = d[d['month'] == 1].set_index('year')[col]
        d['value'] = d.apply(lambda r: r[col] / base[r['year']] * 100 if r['year'] in base.index else np.nan, axis=1)
    else:
        d['value'] = d[col]
    return d[['year', 'month', 'month_name', 'value']]


def yoy_pivot(df):
    d = df.dropna(subset=['upi_yoy_growth'])
    pivot = d.pivot_table(index='year', columns='month', values='upi_yoy_growth')
    return pivot.reindex(columns=range(1, 13))


def fit_forecast(series, horizon, alpha=0.05):
    fit = SARIMAX(series, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
    fc = fit.get_forecast(horizon)
    ci = fc.conf_int(alpha=alpha)
    return pd.DataFrame({
        'date': fc.predicted_mean.index,
        'forecast': fc.predicted_mean.values,
        'lower_95': ci.iloc[:, 0].values,
        'upper_95': ci.iloc[:, 1].values,
    })


def forecast_vs_actual(full, frozen):
    actual = full[['date', 'upi_volume_lakh']].rename(columns={'upi_volume_lakh': 'actual'})
    m = frozen.merge(actual, on='date', how='inner')
    m['error_pct'] = (m['forecast'] - m['actual']) / m['actual'] * 100
    m['inside_95'] = (m['actual'] >= m['lower_95']) & (m['actual'] <= m['upper_95'])
    return m


def mape(actual, pred):
    actual, pred = np.asarray(actual, dtype=float), np.asarray(pred, dtype=float)
    return float(np.mean(np.abs((actual - pred) / actual)) * 100)


def detect_anomalies(df, column, z_threshold=3.0, watch_threshold=2.5, contamination=0.05):
    from sklearn.ensemble import IsolationForest
    from statsmodels.tsa.seasonal import STL
    d = df[['date', column]].dropna().reset_index(drop=True)
    days = d['date'].dt.days_in_month
    y = np.log(d[column] / days).set_axis(d['date']).asfreq('MS')
    fit = STL(y, period=12, seasonal=13).fit()
    z0 = (fit.resid - fit.resid.mean()) / fit.resid.std()
    clean = y.where(z0.abs() <= z_threshold, fit.trend + fit.seasonal)
    fit = STL(clean, period=12, seasonal=13).fit()
    resid = (y - fit.trend - fit.seasonal).values
    base = (clean - fit.trend - fit.seasonal).values
    d['z_score_raw'] = resid
    d['expected'] = np.exp(fit.trend.values + fit.seasonal.values) * days.values
    d['gap_pct'] = (d[column] / d['expected'] - 1) * 100
    d['z_score'] = (resid - base.mean()) / base.std()
    d = d.drop(columns='z_score_raw')
    d['mom_pct'] = d[column].pct_change() * 100
    X = np.column_stack([d['z_score'], d['mom_pct'].fillna(0)])
    d['ml_flag'] = IsolationForest(contamination=contamination, random_state=42).fit_predict(X) == -1
    d['status'] = np.select([d['z_score'].abs() > z_threshold, d['z_score'].abs() > watch_threshold],
                            ['Anomaly', 'Watch'], 'Normal')
    d['direction'] = np.where(d['gap_pct'] >= 0, 'Above expected', 'Below expected')
    return d


def anomaly_table(d, column):
    out = d[(d['status'] != 'Normal') | d['ml_flag']].copy()
    out['Month'] = out['date'].dt.strftime('%b %Y')
    out['Known context'] = out['date'].dt.strftime('%Y-%m').map(ANOMALY_NOTES).fillna('No known event, worth reviewing')
    out = out.rename(columns={column: 'Actual', 'expected': 'Expected', 'gap_pct': 'Gap (%)', 'z_score': 'Z-score',
                              'status': 'Statistical test', 'ml_flag': 'Isolation Forest flag', 'direction': 'Direction'})
    cols = ['Month', 'Actual', 'Expected', 'Gap (%)', 'Z-score', 'Direction', 'Statistical test', 'Isolation Forest flag', 'Known context']
    return out[cols].round({'Actual': 1, 'Expected': 1, 'Gap (%)': 1, 'Z-score': 2}).reset_index(drop=True)


ANOMALY_NOTES = {
    '2020-03': 'National lockdown announced 24 Mar 2020',
    '2020-04': 'First full month of national lockdown',
    '2020-05': 'Lockdown extended through May 2020',
    '2021-04': 'Second COVID wave',
    '2021-05': 'Second COVID wave peak and state lockdowns',
    '2022-01': 'Third (Omicron) COVID wave',
    '2022-04': 'Consistent with rebound after the Jan-Feb 2022 Omicron wave',
    '2022-05': 'Consistent with rebound after the Jan-Feb 2022 Omicron wave',
}
