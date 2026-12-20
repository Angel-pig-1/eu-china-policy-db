#!/usr/bin/env python3
import gzip
import hashlib
import json
import re
from pathlib import Path

from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent


def main():
    leadership = (REPO / 'leadership_data.js').read_text(encoding='utf-8')
    start = leadership.index('const LEAD=') + len('const LEAD=')
    lead = json.JSONDecoder().raw_decode(leadership[start:].lstrip())[0]
    data = {
        'LIB': load_const('library_data.js', 'LIB'), 'ERA': load_const('era_data.js', 'ERA'),
        'LONGTERM': load_const('longterm_data.js', 'LONGTERM'), 'LEAD': lead,
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    packed = gzip.compress(payload, compresslevel=9, mtime=0)
    (REPO / 'library_bundle.json.gz').write_bytes(packed)
    version = hashlib.sha256(payload).hexdigest()[:10]
    html_path = REPO / 'library.html'
    html = html_path.read_text(encoding='utf-8')
    html = re.sub(r"window\.LIBRARY_BUNDLE_VERSION='[^']*'", "window.LIBRARY_BUNDLE_VERSION='" + version + "'", html)
    html = re.sub(r"library_bundle\.json\.gz\?v=[^\"']+", 'library_bundle.json.gz?v=' + version, html)
    html_path.write_text(html, encoding='utf-8')
    print('文献数据包', len(payload), '→', len(packed), '字节，压缩至', f'{len(packed)/len(payload):.1%}', '版本', version)


if __name__ == '__main__':
    main()
