#!/usr/bin/env python3
import gzip
import hashlib
import json
import re
from pathlib import Path

from build_archive_summary import load_const
import taxonomy

REPO = Path(__file__).resolve().parent


def main():
    leadership = (REPO / 'leadership_data.js').read_text(encoding='utf-8')
    start = leadership.index('const LEAD=') + len('const LEAD=')
    lead = json.JSONDecoder().raw_decode(leadership[start:].lstrip())[0]
    country_ext = load_const('country_data.js', 'COUNTRY_EXT') if (REPO / 'country_data.js').exists() else []
    data = {
        'LIB': load_const('library_data.js', 'LIB'), 'ERA': load_const('era_data.js', 'ERA'),
        'LONGTERM': load_const('longterm_data.js', 'LONGTERM'), 'LEAD': lead,
        'COUNTRY_EXT': country_ext,
    }
    data = {name: [taxonomy.normalize_item(d) for d in values] for name, values in data.items()}
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    packed = gzip.compress(payload, compresslevel=9, mtime=0)
    (REPO / 'library_bundle.json.gz').write_bytes(packed)
    version = hashlib.sha256(payload).hexdigest()[:10]
    all_items = data['LIB'] + data['ERA'] + data['LONGTERM'] + data['LEAD'] + data['COUNTRY_EXT']
    all_items.sort(key=taxonomy.sort_key)
    groups = {}
    for item in all_items:
        groups.setdefault(item.get('coll', ''), []).append(item)
    preview_collections = {}
    fields = ['id', 'title', 'date', 'side', 'coll', 'collName', 'cat', 'type', 'inst', 'fmt', 'topic']
    for coll in taxonomy.GENRE_ORDER:
        items = groups.get(coll, [])
        if not items:
            continue
        items.sort(key=taxonomy.sort_key)
        preview_collections[coll] = {
            'name': taxonomy.GENRE_DEFS[coll], 'count': len(items),
            'rows': [{key: d.get(key, '') for key in fields} for d in items[:24]],
        }
    preview = {'total': len(all_items), 'collections': preview_collections}
    preview_payload = json.dumps(preview, ensure_ascii=False, separators=(',', ':'))
    (REPO / 'assets' / 'library_preview.js').write_text('window.LIBRARY_PREVIEW=' + preview_payload + ';\n', encoding='utf-8')
    html_path = REPO / 'library.html'
    html = html_path.read_text(encoding='utf-8')
    count_label = f'{len(all_items):,}'
    html = re.sub(r'浏览 [\d,]+ 条欧洲与中欧关系原始文献档案', '浏览 ' + count_label + ' 条欧洲与中欧关系原始文献档案', html)
    html = re.sub(r"window\.LIBRARY_BUNDLE_VERSION='[^']*'", "window.LIBRARY_BUNDLE_VERSION='" + version + "'", html)
    html = re.sub(r"library_bundle\.json\.gz\?v=[^\"']+", 'library_bundle.json.gz?v=' + version, html)
    preview_version = hashlib.sha256(preview_payload.encode()).hexdigest()[:10]
    html = re.sub(r"assets/library_preview\.js\?v=[^\"']+", 'assets/library_preview.js?v=' + preview_version, html)
    fallback = '[' + ','.join(repr(name + '.js?v=' + version) for name in ['library_data', 'era_data', 'longterm_data', 'leadership_data', 'country_data']) + ']'
    html = re.sub(r"window\.LIBRARY_FALLBACK=\[[^;]+;", 'window.LIBRARY_FALLBACK=' + fallback + ';', html)
    html_path.write_text(html, encoding='utf-8')
    print('轻量首屏', len(preview_payload), '字符；完整数据包', len(payload), '→', len(packed), '字节，版本', version)


if __name__ == '__main__':
    main()
