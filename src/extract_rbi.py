import pandas as pd

COLUMNS = {
    'upi_volume_lakh': 36, 'upi_value_cr': 37,
    'neft_volume_lakh': 34, 'neft_value_cr': 35,
    'imps_volume_lakh': 30, 'imps_value_cr': 31,
    'rtgs_volume_lakh': 16, 'rtgs_value_cr': 17,
    'credit_card_vol': 52, 'credit_card_val': 53,
    'debit_card_vol': 58, 'debit_card_val': 59,
    'wallet_vol': 66, 'wallet_val': 67,
    'total_retail_vol': 80, 'total_retail_val': 81,
    'total_digital_vol': 84, 'total_digital_val': 85,
}

EXPECTED_LABELS = {
    16: 'RTGS', 30: 'IMPS', 34: 'NEFT', 36: 'UPI',
    52: 'Credit Cards', 58: 'Debit Cards', 66: 'Wallets',
    80: 'Total - Retail', 84: 'Total Digital',
}


def validate_layout(raw):
    for col, label in EXPECTED_LABELS.items():
        header = ' '.join(str(raw.iloc[r, col]) for r in (4, 5) if pd.notna(raw.iloc[r, col]))
        if label.lower() not in header.lower():
            raise ValueError(f'Column {col} should contain "{label}" but has "{header}"')


def extract_rbi(path, sheet=0):
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    validate_layout(raw)
    rows = []
    for i in range(7, len(raw)):
        date = pd.to_datetime(str(raw.iloc[i, 1]).strip(), format='%b-%Y', errors='coerce')
        if pd.isna(date):
            continue
        row = {'date': date}
        for name, col in COLUMNS.items():
            row[name] = pd.to_numeric(raw.iloc[i, col], errors='coerce')
        rows.append(row)
    return pd.DataFrame(rows).sort_values('date').reset_index(drop=True)


def merge_releases(older, newer):
    combined = pd.concat([older, newer[~newer['date'].isin(older['date'])]])
    return combined.sort_values('date').drop_duplicates('date').reset_index(drop=True)
