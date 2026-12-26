#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import taxonomy
from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
ROOT = Path('/tmp/cea-eca-special-2020-2024')


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def main():
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    existing = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        existing.extend(load_const(filename, name))
    ids = {d.get('id') for d in existing}
    sources = {str(d.get('src') or '').rstrip('/').lower() for d in existing if d.get('src')}
    titles = {(norm(d.get('originalTitle') or d.get('title')), str(d.get('date') or '')) for d in existing}
    hashes = {d.get('sha256') for d in existing if d.get('sha256')}
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    remainder = text[match.end():]
    start = match.end() + len(remainder) - len(remainder.lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    closing = start + end - 1
    added = []
    for item in manifest['items']:
        if item.get('status') != 'valid':
            continue
        src = item['src'].rstrip('/').lower()
        title_key = (norm(item['title']), item['date'])
        if item['id'] in ids or src in sources or title_key in titles or item['sha256'] in hashes:
            continue
        source = ROOT / item['file']
        data = source.read_bytes()
        if not data.startswith(b'%PDF-') or hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Invalid source: ' + str(source))
        info = subprocess.check_output(['pdfinfo', str(source)], text=True, stderr=subprocess.DEVNULL)
        pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
        if pages != item['pages']:
            raise ValueError('Page mismatch: ' + str(source))
        target = REPO / 'originals' / item['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        year = str(item['year'])
        entry = {
            'id': item['id'], 'title': '欧洲审计院' + item['title'], 'originalTitle': item['title'],
            'date': item['date'], 'year': year, 'side': 'EU',
            'cat': '欧洲审计院特别报告 / ' + year,
            'topic': '欧洲审计院特别报告', 'type': '官方文件',
            'inst': '欧洲审计院（ECA）', 'authors': '',
            'tags': ['连续出版物', '特别报告', '欧洲审计院', year],
            'file': 'originals/' + item['file'], 'fmt': 'pdf', 'sizeKB': item['sizeKB'],
            'pages': item['pages'], 'sha256': item['sha256'], 'src': item['src'],
            'external': False, 'hosted': False,
            'region': '欧盟机构', 'jurisdiction': '欧盟',
            'legalType': '官方政策与行政文件', 'chinaRelated': False,
            'coll': '02', 'collName': taxonomy.GENRE_DEFS['02'],
        }
        library.append(entry)
        added.append(entry)
        ids.add(item['id'])
        sources.add(src)
        titles.add(title_key)
        hashes.add(item['sha256'])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing] + insertion + text[closing:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'byYear': dict(sorted(Counter(d['year'] for d in added).items()))}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
