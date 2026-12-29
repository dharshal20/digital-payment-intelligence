import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import pandas as pd
import pytest

from extract_rbi import EXPECTED_LABELS, merge_releases, validate_layout


def blank_sheet():
    raw = pd.DataFrame(index=range(8), columns=range(90), dtype=object)
    for col, label in EXPECTED_LABELS.items():
        raw.iloc[4, col] = label
    return raw


def test_validate_layout_accepts_expected_headers():
    validate_layout(blank_sheet())


def test_validate_layout_rejects_shifted_columns():
    raw = blank_sheet()
    raw.iloc[4, 36] = 'Something else'
    with pytest.raises(ValueError):
        validate_layout(raw)


def test_merge_releases_keeps_older_values_and_drops_duplicates():
    older = pd.DataFrame({'date': pd.to_datetime(['2025-01-01', '2025-02-01']), 'upi_volume_lakh': [1.0, 2.0]})
    newer = pd.DataFrame({'date': pd.to_datetime(['2025-02-01', '2025-03-01']), 'upi_volume_lakh': [99.0, 3.0]})
    merged = merge_releases(older, newer)
    assert list(merged['upi_volume_lakh']) == [1.0, 2.0, 3.0]
    assert merged['date'].is_monotonic_increasing
