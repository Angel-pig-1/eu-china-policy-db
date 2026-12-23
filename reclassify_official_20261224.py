#!/usr/bin/env python3
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
OFFICIAL_POLICY = {
    'TT-4FA02207B2', 'TT-FCD314326B', 'TT-047F7589D3',
    'TT-91F0BF2680', 'TT-8D6D2DE54F', 'EUUS-AC69F9F3C5',
    'EUUS-A367867FA3', 'EUUS-1420B4E350',
}
MEETING_RECORDS = {
    'EUUS-56EA7671EB': '峰会公报',
    'EUUS-E929D15868': '峰会公报',
    'EUUS-38C9852141': '会议纪要',
    'EUUS-CC4968D996': '会议纪要',
}
LAW_PROPOSALS = {'TT-4F02E60A95'}


def main():
    path = REPO / 'longterm_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LONGTERM\s*=\s*', text)
    rows, end = json.JSONDecoder().raw_decode(text[match.end():].lstrip())
    changed = []
    for d in rows:
        title = str(d.get('title') or '')
        new_type = None
        if d.get('id') in OFFICIAL_POLICY or title.startswith('对外投资合作国别(地区)指南：'):
            new_type = '官方文件'
        elif d.get('id') in LAW_PROPOSALS:
            new_type = '法律法规'
        elif d.get('id') in MEETING_RECORDS:
            new_type = MEETING_RECORDS[d['id']]
        if new_type:
            d['type'] = new_type
            changed.append((d['id'], new_type))
    assert len(changed) == 36, len(changed)
    path.write_text(text[:match.end()] + json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + text[match.end() + end:], encoding='utf-8')
    print(json.dumps({'reclassified': len(changed), 'official_policy': sum(t == '官方文件' for _, t in changed), 'law': sum(t == '法律法规' for _, t in changed), 'meeting': sum(t in ('峰会公报', '会议纪要') for _, t in changed)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
