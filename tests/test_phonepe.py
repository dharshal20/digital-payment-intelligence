import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import phonepe
from src.app_data import load_final
from src.charts import match_states


def test_phonepe_files_valid():
    frames = phonepe.load()
    phonepe.validate(frames)
    assert frames['state_quarter']['state'].nunique() == 36


def test_crosscheck_full_quarters_only():
    m = phonepe.rbi_crosscheck(load_final(), phonepe.load()['country_category'])
    assert '2019-Q4' not in set(m['period'])
    assert m['phonepe_share_pct'].between(0, 100).all()


def test_state_name_matching():
    m = match_states(['Andaman and Nicobar Islands', 'Delhi', 'Jammu and Kashmir'],
                     ['Andaman & Nicobar', 'NCT of Delhi', 'Jammu & Kashmir'])
    assert len(m) == 3
