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
ROOT = Path('/tmp/cea-wipo-europe-main-laws')
AZ_ROOT = Path('/tmp/cea-legal-azerbaijan')


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def candidates():
    if (ROOT / 'manifest.json').exists():
        for item in json.loads((ROOT / 'manifest.json').read_text())['items']:
            if item.get('status') == 'valid':
                yield item, ROOT
    if (AZ_ROOT / 'manifest.json').exists():
        for item in json.loads((AZ_ROOT / 'manifest.json').read_text())['items']:
            if item.get('status') == 'valid':
                item = dict(item)
                item.update({'iso': 'AZ', 'country': '阿塞拜疆', 'region': '非欧盟欧洲', 'profileUrl': item['src']})
                yield item, AZ_ROOT


def main():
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
    for item, root in candidates():
        src = item['src'].rstrip('/').lower()
        title_key = (norm(item.get('originalTitle') or item['title']), item.get('date') or item.get('versionYear') or '')
        if item['id'] in ids or src in sources or title_key in titles or item['sha256'] in hashes:
            continue
        source = root / item['file']
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Hash mismatch: ' + str(source))
        if item['fmt'] == 'pdf':
            if not data.startswith(b'%PDF-') or item.get('pages', 0) < 1:
                raise ValueError('Invalid PDF: ' + str(source))
            subprocess.check_output(['pdfinfo', str(source)], text=True, stderr=subprocess.DEVNULL)
        elif len(data) < 10000:
            raise ValueError('Invalid HTML: ' + str(source))
        target = REPO / 'originals' / item['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        country = item['country']
        year = item.get('versionYear') or item.get('year') or ''
        entry = {
            'id': item['id'], 'title': item['title'], 'originalTitle': item['originalTitle'],
            'date': item.get('date') or year, 'year': year, 'side': 'EU' if item['region'] == '欧盟成员国' else 'INTL',
            'cat': '国家法律 / ' + country + ' / 知识产权',
            'topic': '欧洲各国知识产权法律', 'type': '法律法规',
            'inst': 'WIPO Lex / ' + country + '官方来源', 'authors': '',
            'tags': [country, '知识产权', 'WIPO Lex', year, '法律版本'],
            'file': 'originals/' + item['file'], 'fmt': item['fmt'], 'sizeKB': item['sizeKB'],
            'sha256': item['sha256'], 'src': item['src'],
            'external': False, 'hosted': False,
            'region': item['region'], 'jurisdiction': country, 'country': country,
            'legalType': '知识产权', 'chinaRelated': False,
            'versionYear': year, 'versionNote': item.get('versionNote') or 'WIPO Lex收录版本',
            'adoptedDate': item.get('adopted') or '',
            'provenance': item['src'], 'provenanceType': 'WIPO Lex',
            'profileUrl': item.get('profileUrl') or item['src'],
            'coll': '01', 'collName': taxonomy.GENRE_DEFS['01'],
        }
        if item.get('pages'):
            entry['pages'] = item['pages']
        library.append(entry)
        added.append(entry)
        ids.add(item['id'])
        sources.add(src)
        titles.add(title_key)
        hashes.add(item['sha256'])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing] + insertion + text[closing:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'countries': len(set(d['country'] for d in added)), 'formats': dict(Counter(d['fmt'] for d in added))}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
