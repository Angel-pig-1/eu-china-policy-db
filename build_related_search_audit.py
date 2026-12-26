#!/usr/bin/env python3
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

import taxonomy
from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
STOP = {'report', 'special', 'europe', 'european', 'union', 'china', 'chinese', 'study', 'analysis', 'annual', 'review', 'policy', 'policies', 'commission', 'council', 'brief', 'briefs', 'paper', 'papers', 'with', 'from', 'into', 'their', 'about'}


def tokens(value):
    return {x for x in re.findall(r'[a-z0-9]{4,}', str(value or '').casefold()) if x not in STOP and not x.isdigit()}


def provider(item):
    text = ' '.join(str(item.get(k) or '') for k in ['inst', 'src', 'cat', 'topic'])
    if 'EUISS' in text or 'iss.europa.eu' in text:
        return 'EUISS'
    if 'ECA' in text or '欧洲审计院' in text or 'eca.europa.eu' in text:
        return 'ECA'
    if 'iss.europa.eu' in text:
        return 'EUISS'
    if 'eur-lex.europa.eu' in text:
        return 'EUR-Lex'
    if 'commission' in text.casefold() or '欧盟委员会' in text or '欧委会' in text:
        return 'European Commission'
    if item.get('coll') in ('05', '06'):
        return 'OpenAlex'
    return 'Official catalog'


def search_url(name, query):
    q = quote(query)
    if name == 'EUISS':
        return 'https://www.iss.europa.eu/search?searchtext=' + q
    if name == 'ECA':
        return 'https://www.eca.europa.eu/en/search-publications?search=' + q
    if name == 'EUR-Lex':
        return 'https://eur-lex.europa.eu/search.html?text=' + q
    if name == 'European Commission':
        return 'https://ec.europa.eu/commission/presscorner/api/search?language=en&global=' + q + '&pagesize=10'
    if name == 'OpenAlex':
        return 'https://api.openalex.org/works?search=' + q + '&per-page=5'
    return 'https://www.google.com/search?q=' + q


def main():
    rows = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        rows.extend(load_const(filename, name))
    candidates = []
    sources = [
        ('EUISS', Path('/tmp/cea-euiss-series-2015-2020/manifest.json')),
        ('EUISS', Path('/tmp/cea-euiss-series-2022-2024/manifest.json')),
        ('EUISS', Path('/tmp/cea-euiss-series-2021/manifest.json')),
        ('ECA', Path('/tmp/cea-eca-special-2020-2024/manifest.json')),
    ]
    for provider_name, path in sources:
        if not path.exists():
            continue
        for item in json.loads(path.read_text())['items']:
            if item.get('status') != 'valid':
                continue
            candidate = {
                'id': item.get('id') or item['src'],
                'title': item['title'],
                'date': item['date'],
                'src': item['src'],
                'provider': provider_name,
            }
            candidate['tokens'] = tokens(candidate['title'])
            candidates.append(candidate)
    inverted = defaultdict(set)
    for index, candidate in enumerate(candidates):
        for token in candidate['tokens']:
            inverted[token].add(index)
    audit = {}
    matches = 0
    for raw in rows:
        item = taxonomy.normalize_item(raw)
        query = str(item.get('originalTitle') or item.get('title') or '')[:240]
        provider_name = provider(item)
        own_tokens = tokens(query)
        possible = set()
        for token in own_tokens:
            possible.update(inverted.get(token, set()))
        ranked = []
        for index in possible:
            candidate = candidates[index]
            if candidate['src'].rstrip('/').lower() == str(item.get('src') or '').rstrip('/').lower():
                continue
            overlap = len(own_tokens & candidate['tokens'])
            if overlap < 2:
                continue
            score = overlap + (0.5 if candidate['provider'] == provider_name else 0)
            ranked.append((score, candidate))
        ranked.sort(key=lambda x: (-x[0], x[1]['date'], x[1]['title']))
        top = [{'id': c['id'], 'title': c['title'], 'src': c['src'], 'score': round(score, 2)} for score, c in ranked[:3]]
        if top:
            matches += 1
        audit[item['id']] = {
            'provider': provider_name,
            'query': query,
            'searchUrl': search_url(provider_name, query),
            'status': 'new_match' if top else 'searched_no_match',
            'matches': top,
        }
    payload = {
        'summary': {
            'recordsSearched': len(audit),
            'recordsWithNewMatches': matches,
            'newCatalogRecords': len(candidates),
            'providers': dict(Counter(v['provider'] for v in audit.values())),
        },
        'items': audit,
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    (REPO / 'data' / 'related_search_audit.json.gz').write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    print(json.dumps(payload['summary'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
