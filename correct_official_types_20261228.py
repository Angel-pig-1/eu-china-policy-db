#!/usr/bin/env python3
import argparse
from build_archive_summary import load_const
from build_chinese_titles_local import replace_const

CORRECTIONS = {
    '88fd4e79': {'type': '官方战略文件'},
    '35fda34e': {'type': '官方战略文件'},
    '8e38b1f1': {'type': '官方战略文件'},
    '1bd8ac2e': {'type': '白皮书', 'inst': '国务院新闻办公室'},
    '899d3e81': {'type': '政策文件', 'inst': '欧盟委员会'},
    '98809ddb': {'type': '官方回应', 'inst': '中华人民共和国商务部'},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    items = load_const('library_data.js', 'LIB')
    found = set()
    changed = 0
    for item in items:
        correction = CORRECTIONS.get(str(item.get('id')))
        if not correction:
            continue
        found.add(item['id'])
        for key, value in correction.items():
            if item.get(key) != value:
                item[key] = value
                changed += 1
    if found != set(CORRECTIONS):
        raise RuntimeError('Missing official type IDs: ' + ', '.join(sorted(set(CORRECTIONS) - found)))
    print(f'OFFICIAL_TYPE_CORRECTIONS records={len(found)} fields={changed} apply={args.apply}')
    if args.apply:
        replace_const('library_data.js', 'LIB', items)


if __name__ == '__main__':
    main()
