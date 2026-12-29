import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.app_data import (compute_kpis, festive_summary, filter_range, forecast_vs_actual, load_final,
                          load_frozen, mape, seasonal_factors)
from src.reports import build_pdf, build_sheets, to_excel_bytes


def test_mape_matches_hand_calculation():
    assert round(mape([100, 200], [110, 180]), 6) == 10.0


def test_filter_range_is_inclusive():
    df = load_final()
    out = filter_range(df, '2022-01-01', '2022-12-01')
    assert len(out) == 12
    assert out['date'].min() == pd.Timestamp('2022-01-01')


def test_dataset_is_complete_and_ordered():
    df = load_final()
    assert df['date'].is_monotonic_increasing
    assert not df['date'].duplicated().any()
    assert (df['date'].diff().dropna().dt.days <= 31).all()
    assert df['upi_volume_lakh'].notna().all()


def test_seasonal_factors_cover_all_months_and_average_near_one():
    factors = seasonal_factors(load_final())
    assert len(factors) == 12
    assert abs(factors.mean() - 1) < 0.02
    assert festive_summary(factors)['festive'] > 0


def test_covid():
    from src.app_data import covid_facts, covid_summary
    df = load_final()
    f = covid_facts(df)
    assert f['drop_pct'] < 0 and f['months_to_recover'] >= 1
    assert list(covid_summary(df)['Phase']) == ['Pre-COVID', 'Lockdown', 'Recovery', 'Post-COVID']


def test_frozen_forecast_compared_on_real_months_only():
    df, frozen = load_final(), load_frozen()
    comparison = forecast_vs_actual(df, frozen)
    assert len(comparison) > 0
    assert comparison['date'].min() > pd.Timestamp('2026-01-01')
    assert (comparison['lower_95'] <= comparison['upper_95']).all()


def test_reports_generate_valid_files():
    df, frozen = load_final(), load_frozen()
    view = filter_range(df, '2024-01-01', '2026-09-01')
    kpis = compute_kpis(df, view)
    comparison = forecast_vs_actual(df, frozen)
    sheets = build_sheets(view, kpis, seasonal_factors(df), comparison, [3, 12], 'upi_volume_lakh')
    assert to_excel_bytes(sheets)[:2] == b'PK'
    assert build_pdf(view, kpis, 'upi_volume_lakh', 'UPI volume', [3, 12], comparison)[:5] == b'%PDF-'


def test_anomaly_detection_finds_lockdown():
    from src.app_data import METHODS, detect_anomalies
    df = load_final()
    for col in METHODS.values():
        d = detect_anomalies(df, col)
        apr20 = d[d['date'] == '2020-04-01'].iloc[0]
        assert apr20['status'] == 'Anomaly' and apr20['gap_pct'] < 0
