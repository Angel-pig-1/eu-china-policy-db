#!/usr/bin/env python3
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
REMOVE_LONGTERM = {
    'CNKI-911C0E4234', 'CNKI-C429A3C5BD', 'CNKI-4EF0A7258C',
    'CNKI-DFCC85CEAC', 'CNKI-18B0583071', 'CNKI-32BCC24F88',
    'CNKI-F4D0EAE480', 'CNKI-B4BE5D9072', 'CNKI-F661DE47D0',
    'CNKI-382B0AF30B', 'TT-179F55EC84', 'TT-DB9956B855',
    'LAW-EE37DB16EB', 'LAW-509F916B3D', 'LAW-733AA1C6EA', 'LAW-35CB819BAF',
}
REMOVE_DATA = {'ext-10'}


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + name + r'\s*=\s*', text)
    value, end = json.JSONDecoder().raw_decode(text[match.end():].lstrip())
    return value, match.end(), match.end() + end


def write_const(filename, name, value):
    path = REPO / filename
    text = path.read_text(encoding='utf-8')
    _, start, end = load_const(filename, name)
    path.write_text(text[:start] + json.dumps(value, ensure_ascii=False, separators=(',', ':')) + text[end:], encoding='utf-8')


def main():
    longterm, _, _ = load_const('longterm_data.js', 'LONGTERM')
    kept = [d for d in longterm if d.get('id') not in REMOVE_LONGTERM]
    assert len(longterm) - len(kept) == 16, (len(longterm), len(kept))
    write_const('longterm_data.js', 'LONGTERM', kept)

    data, _, _ = load_const('data.js', 'DATA')
    kept_data = [d for d in data if d.get('id') not in REMOVE_DATA]
    assert len(data) - len(kept_data) == 1, (len(data), len(kept_data))
    write_const('data.js', 'DATA', kept_data)
    print(json.dumps({'longterm_removed': len(longterm) - len(kept), 'policy_removed': len(data) - len(kept_data)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
