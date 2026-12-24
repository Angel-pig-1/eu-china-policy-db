#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
SOURCES = [
    (Path('/tmp/cea-ep-minutes-2019-2026/manifest.json'), 'EP_MINUTES'),
    (Path('/tmp/cea-ec-policy-ip-2026/manifest.json'), 'EC_POLICY'),
]


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    if not match:
        raise ValueError('Missing const: ' + filename + ' / ' + name)
    return json.JSONDecoder().raw_decode(text[match.end():].lstrip())[0]


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def verify(path, expected):
    data = path.read_bytes()
    if not data.startswith(b'%PDF-') or hashlib.sha256(data).hexdigest() != expected['sha256']:
        raise ValueError('PDF hash mismatch: ' + str(path))
    info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45, stderr=subprocess.DEVNULL)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    if pages != expected['pages'] or pages < 1:
        raise ValueError('PDF page mismatch: ' + str(path))
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(2, pages)), str(path), '-'], text=True, timeout=45, stderr=subprocess.DEVNULL)
    if expected['id'].startswith('EP_PV_'):
        from datetime import datetime
        parsed = datetime.strptime(expected['date'], '%Y-%m-%d')
        marker = f'{parsed.day} {parsed.strftime("%B")} {parsed.year}'.upper()
        content_matches = marker in re.sub(r'\s+', ' ', text.upper())
    else:
        marker = expected['refCode'].upper()
        content_matches = marker in re.sub(r'\s+', '', text.upper())
    if not content_matches or len(text.strip()) < 50:
        raise ValueError('PDF content mismatch: ' + str(path))


def main():
    existing_items = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        if (REPO / filename).exists():
            existing_items.extend(load_const(filename, name))
    existing_ids = {d.get('id') for d in existing_items}
    existing_sources = {str(d.get('src') or '').rstrip('/').lower() for d in existing_items if d.get('src')}
    existing_titles = {(norm(d.get('originalTitle') or d.get('title')), str(d.get('date') or '')) for d in existing_items}
    existing_hashes = {d.get('sha256') for d in existing_items if d.get('sha256')}

    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    remainder = text[match.end():]
    start = match.end() + len(remainder) - len(remainder.lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    closing_bracket = start + end - 1
    corrected = False
    for item in library:
        if str(item.get('id') or '').startswith('EC_IP_') and item.get('coll') != '02':
            item['coll'] = '02'
            item['collName'] = taxonomy.GENRE_DEFS['02']
            corrected = True
    if corrected:
        payload = json.dumps(library, ensure_ascii=False, separators=(',', ':'))
        text = text[:start] + payload + text[start + end:]
        closing_bracket = start + len(payload) - 1
        path.write_text(text, encoding='utf-8')
    added = []
    skipped = []
    for manifest_path, provider in SOURCES:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        for item in manifest['items']:
            if item.get('status') != 'valid':
                skipped.append(item.get('identifier') or item.get('refCode'))
                continue
            source_url = item['sourceUrl'].rstrip('/').lower()
            title_key = (norm(item['originalTitle']), item['date'])
            if item['id'] in existing_ids or source_url in existing_sources or title_key in existing_titles:
                continue
            source = manifest_path.parent / 'pdfs' / item['file']
            verify(source, item)
            if item['sha256'] in existing_hashes:
                continue
            target = REPO / 'originals' / item['file']
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != item['sha256']:
                raise ValueError('Conflicting target: ' + str(target))
            if not target.exists():
                shutil.copy2(source, target)
            if provider == 'EP_MINUTES':
                entry = {
                    'cat': '欧洲议会全体会议 / ' + item['year'],
                    'topic': '欧洲议会全体会议正式纪要',
                    'type': '会议纪要',
                    'inst': '欧洲议会',
                    'tags': ['会议纪要', '全体会议', '第' + item['term'] + '届欧洲议会', item['year']],
                    'legalType': '会议公报与纪要',
                }
            else:
                entry = {
                    'cat': '欧委会官方政策文件 / ' + item['year'] + ' / IP',
                    'topic': '欧盟官方政策文件',
                    'type': '官方文件',
                    'inst': '欧盟委员会',
                    'tags': ['官方政策文件', 'IP', item['year']],
                    'legalType': '官方政策与行政文件',
                }
            entry.update({
                'id': item['id'], 'title': item['title'], 'originalTitle': item['originalTitle'],
                'date': item['date'], 'year': item['year'], 'side': 'EU', 'authors': '',
                'file': 'originals/' + item['file'], 'fmt': 'pdf', 'sizeKB': item['sizeKB'],
                'pages': item['pages'], 'sha256': item['sha256'], 'src': item['sourceUrl'],
                'external': False, 'hosted': False,
                'region': '欧盟机构', 'jurisdiction': '欧盟', 'chinaRelated': False,
            })
            entry.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(entry))))
            if provider == 'EC_POLICY':
                entry['coll'] = '02'
                entry['collName'] = taxonomy.GENRE_DEFS['02']
            library.append(entry)
            added.append(entry)
            existing_ids.add(item['id'])
            existing_sources.add(source_url)
            existing_titles.add(title_key)
            existing_hashes.add(item['sha256'])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing_bracket] + insertion + text[closing_bracket:], encoding='utf-8')
    report = {
        'added': len(added),
        'meetings': sum(d['coll'] == '03' for d in added),
        'officialPolicies': sum(d['coll'] == '02' for d in added),
        'byYear': dict(sorted(Counter(d['year'] for d in added).items())),
        'invalidSkipped': skipped,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
