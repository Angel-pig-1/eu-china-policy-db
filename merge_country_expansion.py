#!/usr/bin/env python3
import merge_parallel_batch as merge

merge.BATCH = merge.ROOT / '2026-12-08_逐国扩展'
merge.BATCH_ID = '20261208COUNTRY'
merge.SOURCES = {}
for path in sorted(merge.BATCH.glob('*/*/manifest.csv')):
    kind = path.parent.name
    if not (path.parent.parent / 'coverage.csv').exists():
        continue
    if kind in {'LAW', 'TT', 'SPEECH', 'EUUS', 'CNOPEN'}:
        merge.SOURCES[kind + '_' + path.parent.parent.name] = path.parent
merge.main()
