#!/usr/bin/env python3
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    if not match:
        raise ValueError('未找到数据常量：' + filename + ' / ' + name)
    return json.JSONDecoder().raw_decode(text[match.end():])[0]


def main():
    import subprocess
    subprocess.run(['python3', str(REPO / 'build_policy_archive.py')], check=True)
    policies = load_const('data.js', 'DATA') + load_const('legal_data.js', 'LEGAL')
    policies += load_const('policy_data.js', 'POLICY_ARCHIVE')
    speeches_text = (REPO / 'leadership_data.js').read_text(encoding='utf-8')
    lead_start = speeches_text.index('const LEAD=') + len('const LEAD=')
    lead = json.JSONDecoder().raw_decode(speeches_text[lead_start:].lstrip())[0]
    policy_start = speeches_text.index('const LEAD_POLICY=') + len('const LEAD_POLICY=')
    lead_policy = json.JSONDecoder().raw_decode(speeches_text[policy_start:].lstrip())[0]
    policies += lead_policy
    country_ext = load_const('country_data.js', 'COUNTRY_EXT') if (REPO / 'country_data.js').exists() else []
    country_ids = {str(d.get('id')) for d in country_ext}
    library = (load_const('library_data.js', 'LIB') + load_const('era_data.js', 'ERA') +
               load_const('longterm_data.js', 'LONGTERM') + lead + country_ext)
    import taxonomy
    library = [taxonomy.normalize_item(d) for d in library]
    library.sort(key=taxonomy.sort_key)

    years = sorted({str(d.get('date', ''))[:4] for d in policies if d.get('date')})
    yearly = [{
        'year': year,
        'EU': sum(str(d.get('date', '')).startswith(year) and d.get('side') == 'EU' for d in policies),
        'CN': sum(str(d.get('date', '')).startswith(year) and d.get('side') == 'CN' for d in policies),
    } for year in years]
    coll_order = taxonomy.GENRE_ORDER
    collections = []
    for coll in coll_order:
        entries = [d for d in library if d.get('coll') == coll]
        if entries:
            collections.append({'no': coll, 'name': taxonomy.GENRE_DEFS[coll], 'count': len(entries)})

    # Prioritize core curated policies/documents/speeches/reports for homepage latest feed
    # (bulk OpenAlex COUNTRY_EXT papers remain fully searchable in library.html).
    recent = []
    for is_library, entries in [(False, policies), (True, library)]:
        for d in entries:
            if not d.get('date'):
                continue
            if is_library and str(d.get('id')) in country_ids:
                continue
            title = d.get('title') if is_library else (d.get('nameZh') or d.get('name'))
            if '会议议程草案' in str(title or ''):
                continue
            recent.append({
                'id': d['id'], 'date': str(d['date']), 'side': d.get('side') or 'INTL',
                'title': title,
                'subtitle': (d.get('inst') or d.get('originalTitle') or d.get('collName')) if is_library else d.get('name'),
                'page': 'library' if is_library else 'policies',
                '_prio': 1 if not is_library else 0,
            })
    recent.sort(key=lambda d: (d['date'], d['_prio']), reverse=True)
    seen_recent = set()
    unique_recent = []
    for item in recent:
        key = (item['date'], str(item.get('title') or '').strip())
        if not key[1] or key in seen_recent:
            continue
        seen_recent.add(key)
        clean = {k: v for k, v in item.items() if k != '_prio'}
        unique_recent.append(clean)
    latest_date = max(d['date'] for d in recent)

    def top_values(field, limit):
        counts = {}
        for d in policies:
            for raw in d.get(field, []):
                value = str(raw).strip()
                if value:
                    counts[value] = counts.get(value, 0) + 1
        return [{'name': name, 'count': count} for name, count in
                sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]

    summary = {
        'policies': {
            'total': len(policies),
            'EU': sum(d.get('side') == 'EU' for d in policies),
            'CN': sum(d.get('side') == 'CN' for d in policies),
            'INTL': sum(d.get('side') not in ('EU', 'CN') for d in policies),
            'years': yearly,
        },
        'library': {'total': len(library), 'collections': collections},
        'latestDate': latest_date, 'latest': unique_recent[:10], 'latest6': unique_recent[:6],
        'themes': top_values('themes', 8), 'sectors': top_values('sectors', 12),
    }
    payload = json.dumps(summary, ensure_ascii=False, separators=(',', ':'))
    (REPO / 'archive_summary.js').write_text('const ARCHIVE_SUMMARY=' + payload + ';\n', encoding='utf-8')
    version = hashlib.sha256(payload.encode()).hexdigest()[:10]
    for filename in ['index.html', 'stats.html']:
        html_path = REPO / filename
        html = html_path.read_text(encoding='utf-8')
        html = re.sub(r'archive_summary\.js\?v=[^"\']+', 'archive_summary.js?v=' + version, html)
        html = re.sub(r'const ARCHIVE_SUMMARY=\{.*?\};', 'const ARCHIVE_SUMMARY=' + payload + ';', html)
        html = re.sub(r'汇聚 [\d,]+ 条政策索引与 [\d,]+ 条文献档案', f'汇聚 {len(policies):,} 条政策索引与 {len(library):,} 条文献档案', html)
        html = re.sub(r'（INTL）[\d,]+ 条政策文件', f'（INTL）{len(policies):,} 条政策文件', html)
        html_path.write_text(html, encoding='utf-8')
    policies_path = REPO / 'policies.html'
    policies_html = policies_path.read_text(encoding='utf-8')
    policies_html = re.sub(r'（INTL）[\d,]+ 条政策文件', f'（INTL）{len(policies):,} 条政策文件', policies_html)
    policies_path.write_text(policies_html, encoding='utf-8')
    print('首页摘要', len(payload), '字符；政策', len(policies), '文献', len(library), '最新', latest_date)
    import subprocess
    subprocess.run(['python3', str(REPO / 'build_library_bundle.py')], check=True)


if __name__ == '__main__':
    main()
