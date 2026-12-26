#!/usr/bin/env python3
import hashlib
import html
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
OLD_ROOT = Path('/tmp/cea-euiss-series-2025-2026')
NEW_ROOT = Path('/tmp/cea-euiss-series-2022-2024')


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    return json.JSONDecoder().raw_decode(text[match.end():].lstrip())[0]


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def verify(path, item):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        raise ValueError('Hash mismatch: ' + str(path))
    if item['fmt'] == 'pdf':
        if not data.startswith(b'%PDF-') or item.get('pages', 0) < 1:
            raise ValueError('Invalid PDF: ' + str(path))
        subprocess.check_output(['pdfinfo', str(path)], text=True, stderr=subprocess.DEVNULL)
    else:
        text = html.unescape(data.decode('utf-8'))
        if len(data) < 20000 or item['title'].casefold() not in text.casefold() or 'content-main' not in text:
            raise ValueError('Invalid HTML original: ' + str(path))


def prepare(item, root, target_name):
    result = dict(item)
    result['file'] = target_name
    result['sourceFile'] = str(root / item['file'])
    return result


def candidates():
    manifest = json.loads((NEW_ROOT / 'manifest.json').read_text())
    for item in manifest['items']:
        if item.get('status') == 'valid':
            yield prepare(item, NEW_ROOT, item['file'])
    extra_root = Path('/tmp/cea-euiss-series-2021')
    extra_manifest = extra_root / 'manifest.json'
    if extra_manifest.exists():
        manifest = json.loads(extra_manifest.read_text())
        for item in manifest['items']:
            if item.get('status') == 'valid':
                yield prepare(item, extra_root, item['file'])
    manifest = json.loads((OLD_ROOT / 'euiss_manifest.json').read_text())
    for item in manifest['items']:
        if item.get('status') not in ('no_pdf', 'failed'):
            continue
        digest = hashlib.sha1(item['src'].encode()).hexdigest()
        detail = OLD_ROOT / ('detail-' + digest[:12] + '.html')
        if not detail.is_file():
            continue
        data = detail.read_bytes()
        raw = data.decode('utf-8')
        unescaped = html.unescape(raw)
        if len(data) < 20000 or item['title'].casefold() not in unescaped.casefold() or 'content-main' not in unescaped:
            continue
        stem = 'EUISS_' + item['date'] + '_' + digest[:10].upper()
        result = dict(item)
        result.update({
            'id': 'SERIES-EUISS-' + stem,
            'file': stem + '.html',
            'sourceFile': str(detail),
            'fmt': 'html',
            'sizeKB': round(len(data) / 1024),
            'sha256': hashlib.sha256(data).hexdigest(),
        })
        yield result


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
    for item in candidates():
        src = item['src'].rstrip('/').lower()
        title_key = (norm(item['title']), item['date'])
        if item['id'] in ids or src in sources or title_key in titles or item['sha256'] in hashes:
            continue
        source = Path(item['sourceFile'])
        if item['fmt'] == 'html':
            raw_html = source.read_text(encoding='utf-8')
            clean_html = re.sub(r'pk\.eyJ[A-Za-z0-9._-]+', 'REDACTED_MAPBOX_TOKEN', raw_html)
            if clean_html != raw_html:
                source.write_text(clean_html, encoding='utf-8')
                data = source.read_bytes()
                item['sha256'] = hashlib.sha256(data).hexdigest()
                item['sizeKB'] = round(len(data) / 1024)
        verify(source, item)
        target = REPO / 'originals' / item['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        kind = item['src'].split('/publications/')[-1].split('/')[0]
        kind_name = {'chaillot-papers': 'Chaillot Papers', 'briefs': 'Briefs', 'commentary': 'Commentary', 'analysis': 'Analysis', 'books': 'Books'}.get(kind, kind)
        year = item['date'][:4]
        entry = {
            'id': item['id'], 'title': item['title'], 'originalTitle': item['title'],
            'date': item['date'], 'year': year, 'side': 'INTL',
            'cat': 'EUISS连续出版物 / ' + kind_name,
            'topic': 'EUISS连续出版物',
            'type': '智库报告' if kind in ('chaillot-papers', 'books') else '智库分析',
            'inst': 'European Union Institute for Security Studies (EUISS)', 'authors': '',
            'tags': ['连续出版物', 'EUISS', year, kind_name],
            'file': 'originals/' + item['file'], 'fmt': item['fmt'], 'sizeKB': item['sizeKB'],
            'sha256': item['sha256'], 'src': item['src'],
            'external': False, 'hosted': False,
            'region': '国际与多边机制', 'jurisdiction': '国际与多边机制',
            'legalType': '其他文件', 'chinaRelated': False,
        }
        if item.get('pages'):
            entry['pages'] = item['pages']
        entry.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(entry))))
        library.append(entry)
        added.append(entry)
        ids.add(item['id'])
        sources.add(src)
        titles.add(title_key)
        hashes.add(item['sha256'])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing] + insertion + text[closing:], encoding='utf-8')
    for filename, name in [('library_data.js', 'LIB'), ('longterm_data.js', 'LONGTERM')]:
        data_path = REPO / filename
        data_text = data_path.read_text(encoding='utf-8')
        records = load_const(filename, name)
        changed = False
        for record in records:
            if record.get('id') in ('77492064', 'TT-4CD3F441BD'):
                record['seriesYear'] = '2019'
                tags = list(record.get('tags') or [])
                if 'ETNC 2019' not in tags:
                    tags.append('ETNC 2019')
                record['tags'] = tags
                changed = True
        if changed:
            payload = 'const ' + name + '=' + json.dumps(records, ensure_ascii=False, separators=(',', ':')) + ';'
            data_path.write_text(re.sub(r'const\s+' + name + r'\s*=\s*\[.*?\];', lambda _: payload, data_text, count=1, flags=re.S))
    print(json.dumps({
        'added': len(added),
        'byYear': dict(sorted(Counter(d['year'] for d in added).items())),
        'formats': dict(Counter(d['fmt'] for d in added)),
        'collections': dict(Counter(d['coll'] for d in added)),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
