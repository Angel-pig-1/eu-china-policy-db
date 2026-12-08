#!/usr/bin/env python3
import csv
from pathlib import Path

ROOT = Path('/Users/angel/Desktop/中欧长程资料')
BASE = ROOT / '2026-12-08_逐国扩展'
REFERENCE = ROOT / '2026-12-04_长程补充/全欧洲逐国覆盖.csv'


def main():
    with REFERENCE.open(encoding='utf-8-sig', newline='') as f:
        reference = list(csv.DictReader(f))
    expected = [row['国家'] for row in reference]
    records = {}
    for path in sorted(BASE.glob('*/coverage.csv')):
        with path.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                country = (row.get('国家') or '').strip()
                if country:
                    records[country] = {'分组目录': path.parent.name, **row}
    missing = [country for country in expected if country not in records]
    fields = ['国家', '分组目录', '检索语种与关键词', '信源', '结果', '失败或限制']
    rows = []
    for country in expected:
        row = records.get(country, {'国家': country, '结果': '尚未交付', '失败或限制': '分组检索仍在进行'})
        rows.append({field: row.get(field, '') for field in fields})
    output = BASE / '本轮逐国覆盖汇总.csv'
    with output.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print('逐国检索记录', len(records), '/', len(expected), '；尚未交付', '、'.join(missing) or '无')


if __name__ == '__main__':
    main()
