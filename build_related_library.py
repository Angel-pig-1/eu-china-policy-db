#!/usr/bin/env python3
import gzip
import hashlib
import json
import re
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

import taxonomy
from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent


def norm_title(value):
    value = str(value or '').casefold()
    value = re.sub(r'\b(?:19|20)\d{2}\b', '', value)
    value = re.sub(r'\b(?:final|revised|edition|annual|report|review)\b', '', value)
    return re.sub(r'[^\w]+', '', value)


def date_number(value):
    match = re.match(r'(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?', str(value or ''))
    if not match:
        return 0
    year = int(match.group(1))
    month = int(match.group(2) or 1)
    day = int(match.group(3) or 1)
    return year * 372 + (month - 1) * 31 + day


def series_for(item):
    item_id = str(item.get('id') or '')
    src = str(item.get('src') or '')
    file = str(item.get('file') or '')
    inst = str(item.get('inst') or '')
    if item_id.startswith('EP_PV_'):
        return 'ep-plenary-minutes', '欧洲议会全体会议纪要'
    if 'UNGA_' in item_id.upper() or Path(file).name.startswith('UNGA_'):
        country = Path(file).stem.split('_')[-1]
        return 'unga-' + country.lower(), '联合国大会一般性辩论 · ' + country
    if 'ETNC' in (item_id + file + str(item.get('title') or '')).upper():
        return 'etnc-annual', 'ETNC 中国欧洲研究年度报告'
    if item_id.startswith('SERIES-EUISS') or 'EUISS' in inst.upper():
        match = re.search(r'/publications/([^/]+)/', src)
        kind = match.group(1) if match else 'publications'
        return 'euiss-' + kind, 'EUISS · ' + kind.replace('-', ' ').title()
    if re.search(r'\bSR[-_](?:19|20)\d{2}[-_]\d{2}', item_id + file, re.I):
        return 'eca-special-reports', '欧洲审计院特别报告'
    if item.get('topic') == 'DiversifyEU':
        return 'diversifyeu', 'DiversifyEU 多元化一揽子计划'
    if item_id.startswith('EC_IP_'):
        return 'ec-ip-' + str(item.get('year') or ''), '欧委会官方政策文件 · ' + str(item.get('year') or '')
    if item.get('country') and item_id.startswith(('LAW-', 'LAW_')):
        country = str(item['country'])
        return 'national-law-' + re.sub(r'\W+', '', country), country + '国家法律与版本'
    return None


def main():
    lead = load_const('leadership_data.js', 'LEAD')
    rows = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('country_data.js', 'COUNTRY_EXT')]:
        rows.extend(load_const(filename, name))
    rows.extend(lead)
    items = {}
    for raw in rows:
        item = taxonomy.normalize_item(raw)
        if item.get('id'):
            items[item['id']] = item
    docs = {}
    groups = {'series': defaultdict(list), 'title': defaultdict(list), 'topic': defaultdict(list), 'tag': defaultdict(list), 'cat': defaultdict(list), 'inst': defaultdict(list)}
    series_names = {}
    series_membership = {}
    for item in items.values():
        doc_id = item['id']
        date = str(item.get('date') or item.get('year') or '')
        docs[doc_id] = {
            't': item.get('title') or item.get('originalTitle') or doc_id,
            'c': item.get('coll') or '01',
            'd': date,
            'y': str(item.get('year') or date[:4]),
        }
        if item.get('summaryZh'):
            docs[doc_id]['z'] = item['summaryZh']
            docs[doc_id]['b'] = item.get('summaryBasis') or 'catalog'
        entry = (date, doc_id, doc_id)
        series = series_for(item)
        if series:
            series_id, name = series
            groups['series'][series_id].append(entry)
            series_names[series_id] = name
            series_membership[doc_id] = series_id
        title_key = norm_title(item.get('originalTitle') or item.get('title'))
        if len(title_key) >= 10:
            groups['title'][title_key].append(entry)
        topic = str(item.get('topic') or '').strip()
        if topic and len(topic) >= 3:
            groups['topic'][topic].append(entry)
        for tag in item.get('tags') or []:
            tag = str(tag).strip()
            if tag and not re.fullmatch(r'(?:19|20)\d{2}', tag):
                groups['tag'][tag].append(entry)
        cat = str(item.get('cat') or '').strip()
        if cat:
            groups['cat'][cat].append(entry)
        inst = str(item.get('inst') or '').strip()
        if inst:
            groups['inst'][inst].append(entry)
    for group_map in groups.values():
        for key in group_map:
            group_map[key].sort()

    related = {}
    for doc_id, item in items.items():
        candidates = {}
        current_entry = (str(item.get('date') or item.get('year') or ''), doc_id, doc_id)
        def nearby(group, radius=12):
            if len(group) <= 32:
                return group
            position = bisect_left(group, current_entry)
            return group[max(0, position - radius):position + radius]
        def add(group, score):
            for entry in nearby(group):
                other = entry[2]
                if other != doc_id:
                    candidates[other] = max(candidates.get(other, 0), score)
        series_id = series_membership.get(doc_id)
        if series_id and len(groups['series'][series_id]) > 1:
            current_date = date_number(item.get('date') or item.get('year'))
            related[doc_id] = sorted(
                (entry[2] for entry in nearby(groups['series'][series_id]) if entry[2] != doc_id),
                key=lambda other: (abs(date_number(docs[other]['d']) - current_date), docs[other]['t'], other)
            )[:8]
            continue
        title_key = norm_title(item.get('originalTitle') or item.get('title'))
        if len(title_key) >= 10:
            add(groups['title'].get(title_key, []), 85)
        topic = str(item.get('topic') or '').strip()
        if topic and len(topic) >= 3:
            add(groups['topic'].get(topic, []), 70)
        for tag in item.get('tags') or []:
            tag = str(tag).strip()
            if tag and not re.fullmatch(r'(?:19|20)\d{2}', tag):
                add(groups['tag'].get(tag, []), 60)
        cat = str(item.get('cat') or '').strip()
        if cat:
            add(groups['cat'].get(cat, []), 45)
        inst = str(item.get('inst') or '').strip()
        if inst:
            add(groups['inst'].get(inst, []), 35)
        current_date = date_number(item.get('date') or item.get('year'))
        ranked = sorted(candidates, key=lambda other: (-candidates[other], abs(date_number(docs[other]['d']) - current_date), docs[other]['t'], other))
        related[doc_id] = ranked[:6]
    series = {
        key: {'name': series_names[key], 'items': [entry[2] for entry in groups['series'][key]]}
        for key in groups['series'] if len(groups['series'][key]) > 1
    }
    payload = {'m': series_membership, 'r': related, 's': series, 'd': docs}
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    packed = gzip.compress(raw, compresslevel=9, mtime=0)
    (REPO / 'data' / 'relations.json.gz').write_bytes(packed)
    version = hashlib.sha256(raw).hexdigest()[:10]
    path = REPO / 'library.html'
    text = path.read_text(encoding='utf-8')
    assignment = "window.RELATIONS_URL='data/relations.json.gz?v=" + version + "';"
    if 'window.RELATIONS_URL=' in text:
        text = re.sub(r"window\.RELATIONS_URL='[^']*';", assignment, text)
    else:
        text = text.replace('window.LIBRARY_BUNDLE_VERSION=', assignment + '\nwindow.LIBRARY_BUNDLE_VERSION=', 1)
    path.write_text(text, encoding='utf-8')
    print(json.dumps({'documents': len(docs), 'relatedLinks': sum(len(v) for v in related.values()), 'series': len(series), 'gzipBytes': len(packed), 'version': version}, ensure_ascii=False))


if __name__ == '__main__':
    main()
