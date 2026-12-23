#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent
SOURCE = Path('/tmp/cea-unga-2015-2025')
MANIFEST = SOURCE / 'unga_mirror_manifest.json'
OUT = REPO / 'leadership_data.js'


def load_const(name):
    text = OUT.read_text(encoding='utf-8')
    marker = 'const ' + name + '='
    start = text.index(marker) + len(marker)
    remainder = text[start:]
    start += len(remainder) - len(remainder.lstrip())
    value, end = json.JSONDecoder().raw_decode(text[start:])
    return value, start, start + end


def write_const(name, value):
    text = OUT.read_text(encoding='utf-8')
    _, start, end = load_const(name)
    OUT.write_text(text[:start] + json.dumps(value, ensure_ascii=False) + text[end:], encoding='utf-8')


def verify(path, fmt):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    size = round(path.stat().st_size / 1024)
    if fmt == 'html':
        text = path.read_text(encoding='utf-8', errors='replace')
        if ('class="speech-text"' not in text and 'prose-speech' not in text) or len(re.sub(r'<[^>]+>', '', text)) < 500:
            raise ValueError('Unverifiable HTML: ' + str(path))
        return None, size, digest
    if not path.is_file() or not path.read_bytes().startswith(b'%PDF-'):
        raise ValueError('Invalid PDF: ' + str(path))
    info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(3, pages)), str(path), '-'], text=True, timeout=45)
    if pages < 1 or len(text.strip()) < 40:
        raise ValueError('Unverifiable PDF: ' + str(path))
    return pages, size, digest


def main():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    lead, _, _ = load_const('LEAD')
    ids = {str(d.get('id')) for d in lead}
    sources = {str(d.get('src') or '').rstrip('/').lower() for d in lead}
    added = []
    for item in manifest['items']:
        if item.get('status') != 'valid' or item['id'] in ids or item['src'].rstrip('/').lower() in sources:
            continue
        fmt = item.get('fmt', 'pdf')
        source_file = SOURCE / 'mirror' / item['file'] if fmt == 'html' else SOURCE / item['file']
        pages, size, digest = verify(source_file, fmt)
        target = REPO / 'originals' / item['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Conflicting target: ' + target.name)
        if not target.exists():
            shutil.copy2(source_file, target)
        session = item['year'] - 1945
        entry = {
            'id': item['id'], 'title': item['title'], 'originalTitle': item['originalTitle'],
            'date': item['date'], 'year': str(item['year']), 'side': item['side'],
            'coll': '04', 'collName': '领导讲话与声明',
            'cat': item['cat'], 'topic': item['topic'], 'type': '领导讲话',
            'inst': item['inst'], 'authors': item.get('authors', ''),
            'tags': ['联合国大会', str(session) + '届联合国大会', item['country'], '年度连续讲话'],
            'file': 'originals/' + item['file'], 'fmt': fmt, 'sizeKB': size,
            'sha256': digest, 'src': item['src'], 'officialSrc': item.get('officialSrc', ''),
            'external': False, 'hosted': False,
        }
        if pages is not None:
            entry['pages'] = pages
        lead.append(entry)
        added.append(entry)
        ids.add(entry['id'])
        sources.add(entry['src'].rstrip('/').lower())
    if added:
        lead.sort(key=lambda d: (str(d.get('date') or ''), str(d.get('country') or d.get('inst') or '')), reverse=True)
        write_const('LEAD', lead)
    print(json.dumps({'added': len(added), 'byYear': dict(sorted(Counter(x['year'] for x in added).items()))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
