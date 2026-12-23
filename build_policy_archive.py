#!/usr/bin/env python3
import json
import re
from pathlib import Path
import taxonomy

REPO = Path(__file__).resolve().parent
# Canonical genres synced into the policy index:
# 01 法律法规与条约, 02 官方政策文件, 03 会议公报与纪要, 04 领导讲话与声明
POLICY_COLLS = {'01', '02', '03', '04'}
SKIP_TYPES = {'学术论文', '工作论文', '智库报告', '智库分析', '政策研究', '民间社会政策声明', '法律研究资料', '法律教学手册', '公开数据集', '清单索引'}


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    return json.JSONDecoder().raw_decode(text[match.end():].lstrip())[0]


def main():
    base = (load_const('data.js', 'DATA') + load_const('legal_data.js', 'LEGAL') +
            load_const('leadership_data.js', 'LEAD_POLICY'))
    country_ext = load_const('country_data.js', 'COUNTRY_EXT') if (REPO / 'country_data.js').exists() else []
    library = (load_const('library_data.js', 'LIB') + load_const('era_data.js', 'ERA') +
               load_const('longterm_data.js', 'LONGTERM') + load_const('leadership_data.js', 'LEAD') +
               country_ext)
    ids = {d.get('id') for d in base}
    sources = {(d.get('url') or '').strip().lower() for d in base if d.get('url')}
    titles = {((d.get('nameZh') or d.get('name') or '').strip().casefold(), str(d.get('date') or '')) for d in base}
    archive = []
    for raw in library:
        d = taxonomy.normalize_item(raw)
        if d.get('coll') not in POLICY_COLLS:
            continue
        if raw.get('type') in SKIP_TYPES and d.get('coll') != '02':
            continue
        # Exclude think-tank/briefing documents reclassified out or mistakenly tagged
        if raw.get('type') == '研究报告' and d.get('coll') != '02':
            continue
        date = taxonomy.infer_date(raw)
        if not date:
            continue
        src = str(d.get('src') or '')
        title = str(d.get('title') or d.get('originalTitle') or '').strip()
        title_key = (title.casefold(), str(date))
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
            'date': str(date),
            'status': 'Official document; archived original available.' if d.get('file') else 'Official source indexed.',
            'statusZh': '官方文件；已收录原文。' if d.get('file') else '官方文件；已收录来源索引。',
            'background': (d.get('inst') or '') + '; ' + (d.get('cat') or d.get('type') or ''),
            'backgroundZh': (d.get('inst') or '') + '；' + (d.get('cat') or d.get('type') or ''),
            'significance': d.get('collName') or '', 'significanceZh': d.get('collName') or '',
            'affectedCount': 0, 'themes': tags, 'sectors': [],
            'url': src if src.startswith('http') else '', 'file': d.get('file') or '',
            'source': 'ext', 'archiveType': d.get('type'), 'archiveCollection': d.get('coll'),
            'region': d.get('region'), 'jurisdiction': d.get('jurisdiction'),
            'legalType': d.get('legalType'), 'chinaRelated': d.get('chinaRelated'),
        })
    payload = json.dumps(archive, ensure_ascii=False, separators=(',', ':'))
    (REPO / 'policy_data.js').write_text('const POLICY_ARCHIVE=' + payload + ';\n', encoding='utf-8')
    print('政策档案同步', len(archive), '条；政策索引合计', len(base) + len(archive), '条')


if __name__ == '__main__':
    main()
