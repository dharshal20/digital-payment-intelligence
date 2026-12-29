import numpy as np
import pandas as pd


def add_features(df):
    df = df.sort_values('date').reset_index(drop=True).copy()
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    df['month_name'] = df['date'].dt.strftime('%b')
    df['days_in_month'] = df['date'].dt.days_in_month
    df['quarter'] = df['date'].dt.quarter
    df['fy_start'] = np.where(df['month'] >= 4, df['year'], df['year'] - 1)
    df['financial_year'] = df['fy_start'].astype(str) + '-' + ((df['fy_start'] + 1) % 100).astype(str).str.zfill(2)
    df['fy_quarter'] = ((df['month'] - 4) % 12) // 3 + 1
    df['upi_daily_volume'] = df['upi_volume_lakh'] / df['days_in_month']
    df['upi_growth_rate'] = (df['upi_volume_lakh'].pct_change() * 100).round(2)
    df['total_digital_growth_rate'] = (df['total_digital_vol'].pct_change() * 100).round(2)
    df['avg_upi_txn_value'] = ((df['upi_value_cr'] * 1e7) / (df['upi_volume_lakh'] * 1e5)).round(2)
    df['upi_vol_3m_avg'] = df['upi_volume_lakh'].rolling(3).mean().round(2)
    df['upi_vol_12m_avg'] = df['upi_volume_lakh'].rolling(12).mean().round(2)
    df['growth_3m_avg'] = df['upi_growth_rate'].rolling(3).mean().round(2)
    df['upi_yoy_growth'] = (df['upi_volume_lakh'].pct_change(12) * 100).round(2)
    df['upi_share_of_retail_pct'] = (df['upi_volume_lakh'] / df['total_retail_vol'] * 100).round(2)
    return df
