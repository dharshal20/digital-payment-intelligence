import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / 'data' / 'phonepe'


def _quarters(folder):
    for year_dir in sorted(Path(folder).iterdir()):
        if year_dir.is_dir() and year_dir.name.isdigit():
            for f in sorted(year_dir.glob('*.json')):
                yield int(year_dir.name), int(f.stem), json.loads(f.read_text(encoding='utf-8'))


def _categories(payload, year, quarter, state=None):
    rows = []
    for item in (payload.get('data') or {}).get('transactionData') or []:
        for inst in item.get('paymentInstruments') or []:
            rows.append({'state': state, 'year': year, 'quarter': quarter, 'category': item['name'],
                         'count': inst.get('count'), 'amount': inst.get('amount')})
    return rows


def build(pulse_dir):
    base = Path(pulse_dir) / 'data'
    agg = base / 'aggregated' / 'transaction' / 'country' / 'india'
    hover = base / 'map' / 'transaction' / 'hover' / 'country' / 'india'
    country = [r for y, q, p in _quarters(agg) for r in _categories(p, y, q)]
    state_cat = []
    for sdir in sorted((agg / 'state').iterdir()):
        state_cat += [r for y, q, p in _quarters(sdir) for r in _categories(p, y, q, sdir.name)]
    state_rows = []
    for y, q, p in _quarters(hover):
        for item in (p.get('data') or {}).get('hoverDataList') or []:
            for m in item.get('metric') or []:
                state_rows.append({'state': item['name'], 'year': y, 'quarter': q,
                                   'count': m.get('count'), 'amount': m.get('amount')})
    frames = {'country_category': pd.DataFrame(country), 'state_category': pd.DataFrame(state_cat),
              'state_quarter': pd.DataFrame(state_rows)}
    for name, df in frames.items():
        df['period'] = df['year'].astype(str) + '-Q' + df['quarter'].astype(str)
        if 'state' in df and df['state'].notna().any():
            df['state'] = df['state'].str.replace('-', ' ').str.title().str.replace('&', 'and', regex=False)
    validate(frames)
    return frames


def validate(frames):
    sq = frames['state_quarter']
    assert len(sq) and sq['count'].ge(0).all() and sq['amount'].ge(0).all(), 'state data invalid'
    assert sq.groupby('period')['state'].nunique().min() >= 30, 'a quarter is missing states'
    assert set(frames['country_category']['category']) >= {'P2P', 'Retail', 'Utility'}, 'unexpected categories'


def save(frames, out_dir=OUT_DIR):
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in frames.items():
        df.to_csv(out_dir / f'{name}.csv', index=False)


def load(out_dir=OUT_DIR):
    return {n: pd.read_csv(out_dir / f'{n}.csv') for n in ('country_category', 'state_category', 'state_quarter')}


def rbi_crosscheck(rbi, country):
    r = rbi[['date', 'upi_volume_lakh']].copy()
    r['period'] = r['date'].dt.year.astype(str) + '-Q' + ((r['date'].dt.month - 1) // 3 + 1).astype(str)
    q = r.groupby('period').agg(rbi_upi_lakh=('upi_volume_lakh', 'sum'), months=('date', 'count')).reset_index()
    q = q[q['months'] == 3].drop(columns='months')
    p = country.groupby('period')['count'].sum().div(1e5).rename('phonepe_lakh').reset_index()
    m = q.merge(p, on='period')
    m['phonepe_share_pct'] = m['phonepe_lakh'] / m['rbi_upi_lakh'] * 100
    return m


def _simplify_ring(ring, digits):
    out = []
    for x, y in ring:
        p = [round(x, digits), round(y, digits)]
        if not out or p != out[-1]:
            out.append(p)
    if len(out) >= 3 and out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 4 else None


def simplify_geojson(geo, digits=3):
    features = []
    for f in geo['features']:
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        new_polys = []
        for poly in polys:
            rings = [r for r in (_simplify_ring(ring, digits) for ring in poly) if r]
            if rings:
                new_polys.append(rings)
        if new_polys:
            features.append({'type': 'Feature', 'properties': {'ST_NM': f['properties']['ST_NM']},
                             'geometry': {'type': 'MultiPolygon', 'coordinates': new_polys}})
    return {'type': 'FeatureCollection', 'features': features}
