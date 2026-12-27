#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
REMOVE = {
    'OA-W2199263576', 'OA-W2268116862', 'OA-W2330499218', 'OA-W2770956725',
    'OA-W2949646464', 'OA-W4236590702', 'OA-W4238439436', 'OA-W4239434544',
    'OA-W4239654749', 'OA-W4240320599', 'OA-W4244786375', 'OA-W4251801488',
    'OA-W4254074367', 'OA-W4384521476', 'OA-W4404417037', 'OA-W4412686869',
    'OA-W4412760119', 'OA-W4413025960', 'OA-W4414259218', 'OA-W4415384712',
    'OA-W4416984839', 'OA-W7133850572', 'OA-W7204245197', 'OA-W7207690296',
    'OA-W7215369904', 'OA-W7222469066', 'OA-W7244630252', 'OA-W7244660354',
    'OA-W7244900227', 'OA-W7247573751', 'OA-W7248013723', 'OA-W7248016504',
    'OA-W7248069210', 'OA-W7248414738', 'OA-W7248621219', 'OA-W7251003427',
    'OA-W7251072449', 'OA-W7251533776', 'OA-W7252775254', 'OA-W7252878802',
    'OA-W7252982915', 'OA-W7252989954', 'OA-W7253050184', 'OA-W7253659860',
    'OA-W7253791672', 'OA-W621583755',
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    items, end = json.JSONDecoder().raw_decode(text[match.end():])
    found = {item['id'] for item in items if item.get('id') in REMOVE}
    missing = REMOVE - found
    if missing:
        raise RuntimeError('Missing audit IDs: ' + ', '.join(sorted(missing)))
    kept = [item for item in items if item.get('id') not in REMOVE]
    print(f'OPENALEX_CURATION remove={len(found)} keep={len(kept)} total_before={len(items)}')
    if not args.apply:
        return
    updated = text[:match.end()] + json.dumps(kept, ensure_ascii=False, separators=(',', ':')) + text[end:]
    path.write_text(updated, encoding='utf-8')


if __name__ == '__main__':
    main()
