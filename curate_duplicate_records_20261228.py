#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
REMOVE = {'EC-TRADE-2026-IMPL-DIV', 'TT-22EC208998', 'EUUS-DD1E4A7DF1', 'TT-8D6D2DE54F', 'EUUS-5BBB228B80'}
LIB_REMOVE = {'050fbb86'}


def update(path, name, remove, apply):
    text = path.read_text()
    match = re.search(r'const\s+' + name + r'\s*=\s*', text)
    items, end = json.JSONDecoder().raw_decode(text[match.end():])
    found = {item['id'] for item in items if item.get('id') in remove}
    if found != remove:
        raise RuntimeError('Duplicate record missing: ' + ', '.join(sorted(remove - found)))
    kept = [item for item in items if item.get('id') not in remove]
    for item in kept:
        if item.get('id') == 'TT-C4ABA08054':
            item['date'] = '2026-09-22'
            item['year'] = '2026'
    if apply:
        path.write_text(text[:match.end()] + json.dumps(kept, ensure_ascii=False, separators=(',', ':')) + text[end:])
    return len(found), len(kept)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    removed_longterm, kept_longterm = update(REPO / 'longterm_data.js', 'LONGTERM', REMOVE, args.apply)
    removed_lib, kept_lib = update(REPO / 'library_data.js', 'LIB', LIB_REMOVE, args.apply)
    print(f'DUPLICATE_CURATION remove={removed_longterm + removed_lib} longterm_keep={kept_longterm} library_keep={kept_lib} apply={args.apply}')


if __name__ == '__main__':
    main()
