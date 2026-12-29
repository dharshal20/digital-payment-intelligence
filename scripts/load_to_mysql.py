import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import mysql.connector

CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'localhost'),
    'port': int(os.environ.get('MYSQL_PORT', 3306)),
    'user': os.environ.get('MYSQL_USER', 'root'),
    'database': os.environ.get('MYSQL_DATABASE', 'digital_payments'),
}

TEXT_COLUMNS = {'month_name': 'VARCHAR(10)', 'financial_year': 'VARCHAR(10)', 'state': 'VARCHAR(60)',
                'period': 'VARCHAR(10)', 'category': 'VARCHAR(20)', 'method': 'VARCHAR(20)', 'status': 'VARCHAR(10)'}
INT_COLUMNS = {'year', 'month', 'quarter', 'fy_start', 'fy_quarter', 'days_in_month', 'months'}


def sql_type(col, series):
    if col == 'date':
        return 'DATE'
    if col in TEXT_COLUMNS:
        return TEXT_COLUMNS[col]
    if col in INT_COLUMNS:
        return 'INT'
    if series.dtype == bool:
        return 'TINYINT(1)'
    if col in ('count', 'amount'):
        return 'DOUBLE'
    return 'DOUBLE'


def clean_value(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NaT:
        return None
    if isinstance(v, pd.Timestamp):
        return v.date()
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return int(v)
    return v


def load_table(cursor, name, df):
    df = df.copy()
    if 'date' in df:
        df['date'] = pd.to_datetime(df['date'])
    cols = ', '.join(f'`{c}` {sql_type(c, df[c])}' for c in df.columns)
    cursor.execute(f'DROP TABLE IF EXISTS `{name}`')
    cursor.execute(f'CREATE TABLE `{name}` (id INT AUTO_INCREMENT PRIMARY KEY, {cols})')
    placeholders = ', '.join(['%s'] * len(df.columns))
    names = ', '.join(f'`{c}`' for c in df.columns)
    rows = [tuple(clean_value(v) for v in row) for row in df.itertuples(index=False, name=None)]
    cursor.executemany(f'INSERT INTO `{name}` ({names}) VALUES ({placeholders})', rows)
    print(f'  {name}: {len(rows)} rows')


def tables():
    out = {'transactions': pd.read_csv(ROOT / 'data' / 'cleaned' / 'final.csv', parse_dates=['date'])}
    seasonal = pd.read_csv(ROOT / 'outputs' / 'seasonal_factors.csv', index_col=0)
    out['seasonal_factors'] = seasonal.rename_axis('month_name').reset_index()
    out['forecast_vs_actual'] = pd.read_csv(ROOT / 'outputs' / 'forecast_vs_actual.csv', parse_dates=['date'])
    anomalies = ROOT / 'outputs' / 'anomalies_all_methods.csv'
    if anomalies.exists():
        out['anomalies'] = pd.read_csv(anomalies, parse_dates=['date'])
    phonepe_dir = ROOT / 'data' / 'phonepe'
    for name in ('state_quarter', 'state_category', 'country_category'):
        path = phonepe_dir / f'{name}.csv'
        if path.exists():
            out[f'phonepe_{name}'] = pd.read_csv(path)
    return out


def load_all(password=None):
    password = password if password is not None else os.environ.get('MYSQL_PASSWORD') or getpass.getpass('MySQL password: ')
    server = {k: v for k, v in CONFIG.items() if k != 'database'}
    conn = mysql.connector.connect(password=password, **server)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{CONFIG['database']}`")
    cursor.execute(f"USE `{CONFIG['database']}`")
    print(f"Loading into database {CONFIG['database']}:")
    for name, df in tables().items():
        load_table(cursor, name, df)
    conn.commit()
    cursor.close()
    conn.close()
    print('Done.')


if __name__ == '__main__':
    load_all()
