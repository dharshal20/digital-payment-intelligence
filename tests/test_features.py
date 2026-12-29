import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import numpy as np
import pandas as pd

from features import add_features


def make_frame(months=24):
    dates = pd.date_range('2024-01-01', periods=months, freq='MS')
    base = np.arange(1, months + 1, dtype=float) * 100
    return pd.DataFrame({
        'date': dates,
        'upi_volume_lakh': base,
        'upi_value_cr': base * 10,
        'total_retail_vol': base * 2,
        'total_digital_vol': base * 3,
    })


def test_financial_year_labels():
    df = add_features(make_frame())
    labels = df.set_index('date')['financial_year']
    assert labels[pd.Timestamp('2024-03-01')] == '2023-24'
    assert labels[pd.Timestamp('2024-04-01')] == '2024-25'
    assert labels[pd.Timestamp('2025-03-01')] == '2024-25'


def test_fy_quarter_starts_in_april():
    df = add_features(make_frame()).set_index('date')
    assert df.loc['2024-04-01', 'fy_quarter'] == 1
    assert df.loc['2024-01-01', 'fy_quarter'] == 4


def test_rolling_average_leaves_leading_gaps_and_is_correct():
    df = add_features(make_frame())
    assert df['upi_vol_3m_avg'].iloc[:2].isna().all()
    assert df['upi_vol_3m_avg'].iloc[2] == (100 + 200 + 300) / 3
    assert df['upi_vol_12m_avg'].iloc[:11].isna().all()


def test_yoy_growth_uses_twelve_month_gap():
    df = add_features(make_frame())
    assert df['upi_yoy_growth'].iloc[:12].isna().all()
    assert df['upi_yoy_growth'].iloc[12] == round((1300 / 100 - 1) * 100, 2)


def test_daily_volume_uses_days_in_month():
    df = add_features(make_frame()).set_index('date')
    assert df.loc['2024-02-01', 'days_in_month'] == 29
    assert df.loc['2024-02-01', 'upi_daily_volume'] == 200 / 29


def test_ticket_size_in_rupees():
    df = add_features(make_frame())
    assert df['avg_upi_txn_value'].iloc[0] == round((1000 * 1e7) / (100 * 1e5), 2)
