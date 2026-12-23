#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
SOURCES = [
    (Path('/tmp/cea-euiss-series-2025-2026/euiss_manifest.json'), 'EUISS'),
    (Path('/tmp/cea-eca-special-2025-2026/eca_manifest.json'), 'ECA'),
]


def verify(path):
    if not path.is_file() or not path.read_bytes().startswith(b'%PDF-'):
        raise ValueError('Invalid PDF: ' + str(path))
    info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(3, pages)), str(path), '-'], text=True, timeout=45)
    if pages < 1 or len(text.strip()) < 40:
        raise ValueError('Unverifiable PDF: ' + str(path))
    return pages, round(path.stat().st_size / 1024), hashlib.sha256(path.read_bytes()).hexdigest()


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def main():
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    remainder = text[match.end():]
    start = match.end() + len(remainder) - len(remainder.lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    closing_bracket = start + end - 1
    titles = {norm(d.get('originalTitle') or d.get('title')) for d in library}
    sources = {str(d.get('src') or '').rstrip('/').lower() for d in library}
    existing_ids = {str(d.get('id') or '').upper() for d in library}
    added = []
    for manifest_path, provider in SOURCES:
        if not manifest_path.exists():
            continue
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        for item in manifest['items']:
            if item.get('status') != 'valid':
                continue
            title = item['title'].strip()
            src = item['src']
            if norm(title) in titles or src.rstrip('/').lower() in sources:
                continue
            if provider == 'ECA' and any(item['id'].replace('-', '_') in old_id for old_id in existing_ids):
                continue
            source_file = manifest_path.parent / item['file']
            pages, size, digest = verify(source_file)
            target = REPO / 'originals' / item['file']
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError('Conflicting target: ' + target.name)
            if not target.exists():
                shutil.copy2(source_file, target)
            year = item['date'][:4]
            if provider == 'EUISS':
                doc_id = 'SERIES-EUISS-' + item['file'].removesuffix('.pdf')
                series_kind = item['src'].split('/publications/')[-1].split('/')[0]
                kind_name = {'chaillot-papers': 'Chaillot Papers', 'briefs': 'Briefs', 'commentary': 'Commentary', 'analysis': 'Analysis', 'books': 'Books'}.get(series_kind, series_kind)
                entry = {
                    'id': doc_id, 'title': title, 'originalTitle': title,
                    'date': item['date'], 'year': year, 'side': 'INTL',
                    'cat': 'EUISS连续出版物 / ' + kind_name,
                    'topic': 'EUISS 2025—2026连续出版物',
                    'type': '智库报告' if series_kind in ('chaillot-papers', 'books') else '智库分析',
                    'inst': 'European Union Institute for Security Studies (EUISS)', 'authors': '',
                    'tags': ['连续出版物', 'EUISS', year, kind_name],
                }
            else:
                doc_id = 'SERIES-' + item['id']
                entry = {
                    'id': doc_id, 'title': title, 'originalTitle': title,
                    'date': item['date'], 'year': year, 'side': 'EU',
                    'cat': '欧洲审计院特别报告 / ' + year,
                    'topic': '欧洲审计院2025—2026特别报告',
                    'type': '官方文件', 'inst': '欧洲审计院（ECA）', 'authors': '',
                    'tags': ['连续出版物', '特别报告', '欧洲审计院', year],
                }
            entry.update({
                'file': 'originals/' + item['file'], 'fmt': 'pdf', 'sizeKB': size,
                'pages': pages, 'sha256': digest, 'src': src,
                'external': False, 'hosted': False,
            })
            entry.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(entry))))
            library.append(entry)
            added.append(entry)
            titles.add(norm(title))
            sources.add(src.rstrip('/').lower())
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing_bracket] + insertion + text[closing_bracket:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'EUISS': sum(x['inst'].startswith('European Union Institute') for x in added), 'ECA': sum(x['inst'].startswith('欧洲审计院') for x in added)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
