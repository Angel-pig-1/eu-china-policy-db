#!/usr/bin/env python3
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
ALLOWED = {
    '01': {'官方文件'},
    '02': {'协定文本', '官方文件', '立场文件'},
    '04': {'法律法规', '政策文件'},
    '07': {'部长声明', '政策文件', '主席声明', '领导人宣言', '政策原则'},
}


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    return json.JSONDecoder().raw_decode(text[match.end():].lstrip())[0]


def main():
    base = (load_const('data.js', 'DATA') + load_const('legal_data.js', 'LEGAL') +
            load_const('leadership_data.js', 'LEAD_POLICY'))
    library = (load_const('library_data.js', 'LIB') + load_const('era_data.js', 'ERA') +
               load_const('longterm_data.js', 'LONGTERM') + load_const('leadership_data.js', 'LEAD'))
    ids = {d.get('id') for d in base}
    sources = {(d.get('url') or '').strip().lower() for d in base if d.get('url')}
    titles = {((d.get('nameZh') or d.get('name') or '').strip().casefold(), str(d.get('date') or '')) for d in base}
    archive = []
    for d in library:
        if d.get('type') not in ALLOWED.get(d.get('coll'), set()) or not d.get('date'):
            continue
        src = str(d.get('src') or '')
        title = str(d.get('title') or d.get('originalTitle') or '').strip()
        title_key = (title.casefold(), str(d['date']))
        if d.get('id') in ids or (src.startswith('http') and src.lower() in sources) or title_key in titles:
            continue
        ids.add(d.get('id'))
        if src.startswith('http'):
            sources.add(src.lower())
        titles.add(title_key)
        tags = list(d.get('tags') or [])
        if not tags and d.get('cat'):
            tags = [d['cat']]
        archive.append({
            'id': d['id'], 'side': d.get('side') or 'INTL',
            'name': d.get('originalTitle') or title, 'nameZh': title, 'cnLabel': title,
            'date': str(d['date']),
            'status': 'Official document; archived original available.' if d.get('file') else 'Official source indexed.',
            'statusZh': '官方文件；已收录原文。' if d.get('file') else '官方文件；已收录来源索引。',
            'background': (d.get('inst') or '') + '; ' + (d.get('cat') or d.get('type') or ''),
            'backgroundZh': (d.get('inst') or '') + '；' + (d.get('cat') or d.get('type') or ''),
            'implication': d.get('collName') or '', 'implicationZh': d.get('collName') or '',
            'impacted': 0, 'framings': tags, 'industries': [],
            'url': src if src.startswith('http') else '', 'file': d.get('file') or '',
            'source': 'ext', 'archiveType': d.get('type'), 'archiveCollection': d.get('coll'),
        })
    payload = json.dumps(archive, ensure_ascii=False, separators=(',', ':'))
    (REPO / 'policy_data.js').write_text('const POLICY_ARCHIVE=' + payload + ';\n', encoding='utf-8')
    print('政策档案同步', len(archive), '条；政策索引合计', len(base) + len(archive), '条')


if __name__ == '__main__':
    main()
