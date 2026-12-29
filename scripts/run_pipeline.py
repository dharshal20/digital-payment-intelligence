import argparse
import hashlib
import json
import logging
import shutil
import sys
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings('ignore', module='openpyxl')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import seasonal_decompose

from src.app_data import METHODS, detect_anomalies, forecast_vs_actual
from src.extract_rbi import extract_rbi, merge_releases
from src.features import add_features

RAW = ROOT / 'data' / 'raw'
CLEANED = ROOT / 'data' / 'cleaned'
OUTPUTS = ROOT / 'outputs'
LOGS = ROOT / 'logs'
SOURCES = RAW / 'sources.json'
DEFAULT_SOURCES = [
    {'file': 'rbi_table45_jan2026.xlsx', 'sheet': 'New Format'},
    {'file': 'rbi_table45_sep2026.xlsx', 'sheet': 0},
]
KEY_COLUMNS = ['upi_volume_lakh', 'upi_value_cr', 'neft_volume_lakh', 'imps_volume_lakh', 'credit_card_vol',
               'debit_card_vol', 'wallet_vol', 'total_retail_vol', 'total_digital_vol']


def setup_logging():
    LOGS.mkdir(exist_ok=True)
    log_file = LOGS / f"pipeline_{datetime.now():%Y%m%d_%H%M%S}.log"
    logging.basicConfig(level=logging.INFO, format='%(asctime)s  %(levelname)-7s %(message)s',
                        handlers=[logging.FileHandler(log_file, encoding='utf-8'), logging.StreamHandler(sys.stdout)])
    logging.getLogger('mysql').setLevel(logging.WARNING)
    return log_file


def load_sources():
    if SOURCES.exists():
        return json.loads(SOURCES.read_text())
    return DEFAULT_SOURCES


def add_source(path, sheet):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f'New RBI file not found: {path}')
    target = RAW / path.name
    if path.resolve() != target.resolve():
        shutil.copy2(path, target)
    sources = [s for s in load_sources() if s['file'] != path.name]
    sources.append({'file': path.name, 'sheet': sheet})
    SOURCES.write_text(json.dumps(sources, indent=2))
    logging.info('Added new source %s (sheet %s)', path.name, sheet)


def extract_all():
    merged = None
    for src in load_sources():
        part = extract_rbi(RAW / src['file'], src['sheet'])
        logging.info('Extracted %s: %d months (%s to %s)', src['file'], len(part),
                     part['date'].min().strftime('%b %Y'), part['date'].max().strftime('%b %Y'))
        if merged is not None:
            overlap = part.merge(merged, on='date', suffixes=('_new', '_old'))
            revised = sum(int((~np.isclose(overlap[f'{c}_new'], overlap[f'{c}_old'], equal_nan=True)).any())
                          for c in KEY_COLUMNS) if len(overlap) else 0
            logging.info('  overlap with earlier data: %d months, %d columns revised by RBI', len(overlap), revised)
        merged = part if merged is None else merge_releases(merged, part)
    return merged


def validate(df):
    problems = []
    if df[KEY_COLUMNS].isna().any().any():
        problems.append(f"missing values: {df[KEY_COLUMNS].isna().sum()[lambda s: s > 0].to_dict()}")
    if df['date'].duplicated().any():
        problems.append('duplicate months')
    gaps = (df['date'].diff().dropna().dt.days > 31).sum()
    if gaps:
        problems.append(f'{gaps} gaps in the monthly sequence')
    if (df[KEY_COLUMNS] < 0).any().any():
        problems.append('negative values')
    if problems:
        raise ValueError('Validation failed: ' + '; '.join(problems))
    jumps = df.set_index('date')['upi_volume_lakh'].pct_change().abs()
    for date, v in jumps[jumps > 0.3].items():
        logging.warning('UPI volume changed %.0f%% in %s: check this month', v * 100, date.strftime('%b %Y'))
    logging.info('Validation passed: %d months, 0 missing, 0 duplicates, 0 gaps', len(df))


def build_outputs(raw):
    CLEANED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(exist_ok=True)
    raw.to_csv(CLEANED / 'rbi_merged_raw.csv', index=False)
    raw.to_csv(CLEANED / 'cleaned.csv', index=False)
    final = add_features(pd.read_csv(CLEANED / 'rbi_merged_raw.csv', parse_dates=['date']))
    final.loc[final.index[0], 'upi_growth_rate'] = np.nan
    final.to_csv(CLEANED / 'final.csv', index=False)
    final.to_csv(OUTPUTS / 'final_dataset.csv', index=False)
    logging.info('Wrote final.csv: %d rows x %d columns', *final.shape)

    daily = final.set_index('date')['upi_daily_volume'].asfreq('MS')
    seasonal = seasonal_decompose(daily, model='multiplicative', period=12).seasonal
    factors = seasonal.groupby(seasonal.index.month).mean().round(3)
    factors.index = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    factors.to_csv(OUTPUTS / 'seasonal_factors.csv', header=['seasonal_factor'])
    logging.info('Seasonal factors: strongest %s, weakest %s', factors.idxmax(), factors.idxmin())

    flagged = []
    for name, col in METHODS.items():
        d = detect_anomalies(final, col)
        d = d[d['status'] != 'Normal']
        flagged.append(pd.DataFrame({'method': name, 'date': d['date'], 'status': d['status'],
                                     'gap_pct': d['gap_pct'].round(2), 'z_score': d['z_score'].round(2)}))
    flagged = pd.concat(flagged, ignore_index=True)
    flagged.to_csv(OUTPUTS / 'anomalies_all_methods.csv', index=False)
    logging.info('Anomalies: %d flagged months across %d methods', len(flagged), len(METHODS))
    latest = final['date'].max()
    for r in flagged[flagged['date'] == latest].itertuples():
        logging.warning('Latest month %s is %s for %s (%+.1f%% vs expected)', latest.strftime('%b %Y'), r.status, r.method, r.gap_pct)
    return final


def check_forecast(final):
    frozen_path = OUTPUTS / 'forecast_frozen_trained_to_jan2026.csv'
    expected = (OUTPUTS / 'forecast_frozen.sha256').read_text().strip()
    actual_hash = hashlib.sha256(frozen_path.read_bytes()).hexdigest()
    if not actual_hash.startswith(expected):
        raise ValueError('Frozen forecast file has changed since it was saved; refusing to score it')
    frozen = pd.read_csv(frozen_path, parse_dates=['date'])
    cmp = forecast_vs_actual(final, frozen)
    cols = ['date', 'actual', 'forecast', 'lower_95', 'upper_95', 'error_pct', 'inside_95']
    cmp[cols].round({'actual': 2, 'forecast': 2, 'lower_95': 2, 'upper_95': 2, 'error_pct': 2}).to_csv(
        OUTPUTS / 'forecast_vs_actual.csv', index=False)
    mape = cmp['error_pct'].abs().mean()
    logging.info('Frozen forecast checksum OK. Scored on %d real months: MAPE %.2f%%, %d/%d inside 95%% band',
                 len(cmp), mape, int(cmp['inside_95'].sum()), len(cmp))


def refresh_phonepe(pulse_dir):
    from src import phonepe
    frames = phonepe.build(pulse_dir)
    phonepe.save(frames)
    logging.info('PhonePe data refreshed: %s to %s', frames['state_quarter']['period'].min(), frames['state_quarter']['period'].max())


def main():
    parser = argparse.ArgumentParser(description='Monthly update: RBI Excel -> clean -> features -> analysis -> MySQL')
    parser.add_argument('--new-file', help='Path to a newly downloaded RBI Table 45 Excel file')
    parser.add_argument('--sheet', default='0', help='Sheet of the new file (index or name), default 0')
    parser.add_argument('--phonepe-dir', help='Path to a local clone of github.com/PhonePe/pulse to refresh PhonePe data')
    parser.add_argument('--mysql', action='store_true', help='Also load everything into MySQL')
    args = parser.parse_args()

    log_file = setup_logging()
    logging.info('Pipeline started')
    try:
        if args.new_file:
            add_source(args.new_file, int(args.sheet) if args.sheet.isdigit() else args.sheet)
        raw = extract_all()
        validate(raw)
        final = build_outputs(raw)
        check_forecast(final)
        if args.phonepe_dir:
            refresh_phonepe(args.phonepe_dir)
        if args.mysql:
            from scripts.load_to_mysql import load_all
            load_all()
        logging.info('Pipeline finished OK. Latest month: %s. Log: %s', final['date'].max().strftime('%b %Y'), log_file.name)
    except Exception as exc:
        logging.error('Pipeline FAILED: %s', exc)
        sys.exit(1)


if __name__ == '__main__':
    main()
