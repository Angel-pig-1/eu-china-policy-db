#!/usr/bin/env python3
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent
SOURCES = [
    ('ETNC', Path('/tmp/cea-series-20261224'), None),
    ('EUISS', Path('/tmp/cea-euiss-series-2025-2026'), 'euiss_manifest.json'),
    ('ECA Special Reports', Path('/tmp/cea-eca-special-2025-2026'), 'eca_manifest.json'),
    ('UN General Debate', Path('/tmp/cea-unga-2015-2025'), 'unga_mirror_manifest.json'),
]


def main():
    coverage = {'series': []}
    for name, root, filename in SOURCES:
        if name == 'ETNC':
            coverage['series'].append({'name': name, 'years': list(range(2015, 2027)), 'complete': True, 'count': 12})
            continue
        if not (root / filename).exists():
            continue
        data = json.loads((root / filename).read_text(encoding='utf-8'))
        items = data['items']
        years = {}
        for item in items:
            year = str(item.get('year') or item.get('date', '')[:4])
            if not year:
                continue
            status = item['status']
            if year not in years:
                years[year] = Counter()
            years[year][status] += 1
        coverage['series'].append({
            'name': name,
            'catalog': len(items),
            'years': [{'year': year, 'statuses': dict(sorted(counts.items()))} for year, counts in sorted(years.items())],
            'summary': data.get('summary', {}),
        })
    (REPO / 'data' / 'series_coverage.json').write_text(json.dumps(coverage, ensure_ascii=False, indent=2), encoding='utf-8')
    print('series coverage', len(coverage['series']))


if __name__ == '__main__':
    main()
