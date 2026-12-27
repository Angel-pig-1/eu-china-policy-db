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
SOURCES = [
    ('openalex', Path('/tmp/cea-openalex-broad'), ''),
    ('presscorner', Path('/tmp/cea-presscorner-broad'), 'pdfs'),
    ('swp', Path('/tmp/cea-swp-broad'), ''),
    ('eurostat', Path('/tmp/cea-eurostat-broad'), ''),
    ('hudoc', Path('/tmp/cea-hudoc-broad'), ''),
]


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def enrich(item, provider):
    d = dict(item)
    year = str(d.get('year') or str(d.get('date') or '')[:4])
    d['year'] = year
    d['authors'] = d.get('authors') or ''
    d['external'] = False
    d['hosted'] = False
    d['chinaRelated'] = bool(re.search(r'中国|中欧|China|Chinese|Sino', str(d.get('title') or '') + ' ' + str(d.get('cat') or ''), re.I))
    if provider == 'openalex':
        chinese = d.get('language') == 'zh'
        d.update({'coll': '05' if chinese else '06', 'type': '学术论文', 'side': 'CN' if chinese else 'INTL',
                  'cat': d.get('cat') or '欧洲研究', 'topic': d.get('topic') or d.get('cat') or '欧洲研究',
                  'inst': d.get('inst') or 'OpenAlex开放学术', 'lang': d.get('language') or ''})
        d['tags'] = [d['cat'], year, '开放全文', 'OpenAlex']
        if str(d.get('src') or '').startswith('https://doi.org/'):
            d['doi'] = d['src']
    elif provider == 'presscorner':
        coll = d.get('coll') or '02'
        d.update({'coll': coll, 'type': '领导讲话' if d.get('docType') == 'SPEECH' else '主席声明' if coll == '04' else '峰会公报' if coll == '03' else '官方文件',
                  'side': 'EU', 'inst': 'European Commission', 'cat': '欧委会' + ' / '.join(d.get('_topics') or ['政策文件']),
                  'topic': (d.get('_topics') or ['欧洲政策'])[0]})
        d['tags'] = list(dict.fromkeys((d.get('_topics') or []) + [year, d.get('docType') or '官方文件', 'Press Corner']))
    elif provider == 'swp':
        d.update({'coll': '07', 'type': '智库报告' if d.get('fmt') == 'pdf' else '智库分析', 'side': 'INTL',
                  'inst': 'Stiftung Wissenschaft und Politik (SWP)', 'cat': 'SWP连续出版物', 'topic': '德国国际与安全事务研究'})
        d['tags'] = ['SWP', '连续出版物', year]
    elif provider == 'eurostat':
        d.update({'coll': '09', 'type': '公开数据集', 'side': 'INTL', 'inst': 'Eurostat',
                  'cat': 'Eurostat / 官方统计', 'topic': '欧洲官方统计数据'})
        d['tags'] = ['Eurostat', '官方统计', '开放数据', year]
    elif provider == 'hudoc':
        d.update({'coll': '08', 'type': '法律案例', 'side': 'INTL', 'inst': 'European Court of Human Rights',
                  'cat': '欧洲人权法院 / 判决', 'topic': '欧洲人权司法案例', 'legalType': '司法案例'})
        d['tags'] = ['HUDOC', '欧洲人权法院', '判决全文', d.get('appno') or '', year]
    d['collName'] = taxonomy.GENRE_DEFS[d['coll']]
    d['tags'] = [x for x in d.get('tags') or [] if x]
    return d


def main():
    existing = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        existing.extend(load_const(filename, name))
    ids = {d.get('id') for d in existing}
    sources = {str(d.get('src') or '').rstrip('/').lower() for d in existing if d.get('src')}
    titles = {(norm(d.get('originalTitle') or d.get('title')), str(d.get('date') or '')) for d in existing}
    hashes = {d.get('sha256') for d in existing if d.get('sha256')}
    added = []
    for provider, root, subdir in SOURCES:
        manifest = root / 'manifest.json'
        if not manifest.exists():
            continue
        for item in json.loads(manifest.read_text())['items']:
            if item.get('status') != 'valid':
                continue
            title_key = (norm(item.get('originalTitle') or item.get('title')), str(item.get('date') or ''))
            if item['id'] in ids or str(item.get('src') or '').rstrip('/').lower() in sources or title_key in titles or item.get('sha256') in hashes:
                continue
            source = root / subdir / item['file'] if subdir else root / item['file']
            data = source.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != item.get('sha256') or digest in hashes:
                continue
            if item['fmt'] == 'pdf':
                if not data.startswith(b'%PDF-'):
                    raise ValueError('Invalid PDF: ' + str(source))
                subprocess.check_output(['pdfinfo', str(source)], text=True, stderr=subprocess.DEVNULL)
            elif item['fmt'] == 'json':
                json.loads(data)
            elif len(data) < 5000:
                raise ValueError('Incomplete HTML: ' + str(source))
            target = REPO / 'originals' / item['file']
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError('Conflicting target: ' + str(target))
            if not target.exists():
                shutil.copy2(source, target)
            entry = enrich(item, provider)
            entry['file'] = 'originals/' + item['file']
            added.append(entry)
            ids.add(entry['id']); sources.add(str(entry.get('src') or '').rstrip('/').lower()); titles.add(title_key); hashes.add(digest)
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    start = match.end() + len(text[match.end():]) - len(text[match.end():].lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:start + end - 1] + insertion + text[start + end - 1:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'collections': dict(Counter(d['coll'] for d in added)), 'providers': dict(Counter(d['id'].split('-')[0] for d in added)), 'formats': dict(Counter(d['fmt'] for d in added))}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
