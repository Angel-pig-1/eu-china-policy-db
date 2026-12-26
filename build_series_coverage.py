#!/usr/bin/env python3
import json
from collections import defaultdict
from pathlib import Path

import taxonomy
from build_archive_summary import load_const
from build_related_library import series_for

REPO = Path(__file__).resolve().parent


def main():
    rows = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        rows.extend(load_const(filename, name))
    groups = defaultdict(list)
    names = {}
    for raw in rows:
        item = taxonomy.normalize_item(raw)
        series = series_for(item)
        if not series:
            continue
        series_id, name = series
        groups[series_id].append(item)
        names[series_id] = name
    coverage = []
    for series_id, items in groups.items():
        if len(items) < 2:
            continue
        years = sorted({int(str(d.get('seriesYear') or d.get('year') or d.get('date') or '')[:4]) for d in items if str(d.get('seriesYear') or d.get('year') or d.get('date') or '')[:4].isdigit()})
        expected = set(range(years[0], years[-1] + 1)) if years else set()
        coverage.append({
            'id': series_id,
            'name': names[series_id],
            'count': len(items),
            'years': years,
            'missingYears': sorted(expected - set(years)),
            'completeYearSpan': not (expected - set(years)),
        })
    coverage.sort(key=lambda d: (-d['count'], d['name']))
    (REPO / 'data' / 'series_coverage.json').write_text(json.dumps({'series': coverage}, ensure_ascii=False, indent=2))
    print(json.dumps({'series': len(coverage), 'documents': sum(d['count'] for d in coverage), 'completeYearSpans': sum(d['completeYearSpan'] for d in coverage)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
