#!/usr/bin/env python3
"""Generate sharded columnar gzip bundles and minified combined CSS for fast cold starts."""
import gzip
import hashlib
import json
import re
import taxonomy
from pathlib import Path

REPO = Path(__file__).resolve().parent
BUNDLE_OMIT = {'sha256', 'authorships', 'locations', 'primary_location', 'best_oa_location', 'pdfSource', 'display_name', 'summaryZh', 'summaryOriginal', 'summaryBasis', 'leadText', 'downloadUrl'}


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    if not match:
        raise ValueError(f'Missing const {name} in {filename}')
    return json.JSONDecoder().raw_decode(text[match.end():])[0]


def pack_columnar(items):
    keys = []
    seen = set()
    for d in items:
        for k in d.keys():
            if k not in seen and k not in BUNDLE_OMIT:
                seen.add(k)
                keys.append(k)
    # Omit trailing nulls only when compacting? Uniform row length keeps decoder tiny & ultra-fast.
    rows = [[d.get(k) for k in keys] for d in items]
    obj = {'k': keys, 'r': rows}
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    gz = gzip.compress(raw, compresslevel=9, mtime=0)
    return raw, gz


def minify_css(css):
    # Safe, dependency-free CSS minifier preserving calc() spaces and strings/urls.
    strings = []

    def stash(m):
        strings.append(m.group(0))
        return f'__STR_{len(strings) - 1}__'

    css = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', stash, css)
    css = re.sub(r'/\*[\s\S]*?\*/', '', css)
    css = re.sub(r'\s+', ' ', css)
    css = re.sub(r'\s*([{}:;,>~])\s*', r'\1', css)
    css = re.sub(r';}', '}', css)
    for i, s in enumerate(strings):
        css = css.replace(f'__STR_{i}__', s)
    return css.strip()


def main():
    out_lib = REPO / 'data' / 'lib'
    out_lib.mkdir(parents=True, exist_ok=True)

    leadership_text = (REPO / 'leadership_data.js').read_text(encoding='utf-8')
    lead = json.JSONDecoder().raw_decode(
        leadership_text[leadership_text.index('const LEAD=') + len('const LEAD='):].lstrip()
    )[0]
    lead_pol = json.JSONDecoder().raw_decode(
        leadership_text[leadership_text.index('const LEAD_POLICY=') + len('const LEAD_POLICY='):].lstrip()
    )[0]

    # 1. Library shards (columnar gzip-9), split large collections into parallel chunks.
    country_ext = load_const('country_data.js', 'COUNTRY_EXT') if (REPO / 'country_data.js').exists() else []
    lib_sources = [
        ('LIB', load_const('library_data.js', 'LIB')),
        ('ERA', load_const('era_data.js', 'ERA')),
        ('LONGTERM', load_const('longterm_data.js', 'LONGTERM')),
        ('LEAD', lead),
        ('COUNTRY_EXT', country_ext),
    ]
    all_lib = []
    for _, arr in lib_sources:
        all_lib.extend(taxonomy.normalize_item(d) for d in arr)
    all_lib.sort(key=taxonomy.sort_key)

    groups = {}
    for item in all_lib:
        groups.setdefault(str(item.get('coll', '')), []).append(item)

    shard_meta = {}
    for coll in sorted(groups):
        items = groups[coll]
        chunks = [items[i:i + 1000] for i in range(0, len(items), 1000)]
        files = []
        expected_names = []
        total_gz = 0
        versions = []
        for index, chunk in enumerate(chunks):
            raw, gz = pack_columnar(chunk)
            digest = hashlib.sha256(raw).hexdigest()[:10]
            filename = f'{coll}.json.gz' if len(chunks) == 1 else f'{coll}-{index + 1}.json.gz'
            (out_lib / filename).write_bytes(gz)
            expected_names.append(filename)
            files.append(f'data/lib/{filename}?v={digest}')
            total_gz += len(gz)
            versions.append(digest)
        for old_file in out_lib.glob(f'{coll}*.json.gz'):
            if old_file.name not in expected_names:
                old_file.unlink()
        version = hashlib.sha256(''.join(versions).encode()).hexdigest()[:10]
        shard_meta[coll] = {
            'file': files[0] if len(files) == 1 else files,
            'count': len(items),
            'name': items[0].get('collName', coll),
            'bytes': total_gz,
            'v': version,
        }
        print(f'  lib shard {coll}: {len(items):4d} items, {len(chunks)} chunk(s), {total_gz/1024:6.1f}KB gz (v={version})')

    # 2. Source and policy-genre packs plus a combined compatibility bundle.
    pol_data = {
        'DATA': load_const('data.js', 'DATA'),
        'LEGAL': load_const('legal_data.js', 'LEGAL'),
        'LEAD_POLICY': lead_pol,
        'POLICY_ARCHIVE': load_const('policy_data.js', 'POLICY_ARCHIVE'),
    }
    out_policy = REPO / 'data' / 'policies'
    out_policy.mkdir(parents=True, exist_ok=True)
    pol_packed_obj = {}
    policy_shard_meta = {}

    def write_policy_pack(name, packed, count):
        raw = json.dumps(packed, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        gz = gzip.compress(raw, compresslevel=9, mtime=0)
        digest = hashlib.sha256(raw).hexdigest()[:10]
        filename = f'{name}.json.gz'
        (out_policy / filename).write_bytes(gz)
        policy_shard_meta[name] = {
            'file': f'data/policies/{filename}?v={digest}',
            'count': count,
            'bytes': len(gz),
            'v': digest,
        }

    for key, arr in pol_data.items():
        arr = [dict(d, **taxonomy.classify_scope(d)) for d in arr]
        keys = []
        seen = set()
        for d in arr:
            for k in d.keys():
                if k not in seen:
                    seen.add(k)
                    keys.append(k)
        packed = {'k': keys, 'r': [[d.get(k) for k in keys] for d in arr]}
        pol_packed_obj[key] = packed
        if key != 'POLICY_ARCHIVE':
            write_policy_pack(key, packed, len(arr))
            continue
        genre_groups = {}
        for index, item in enumerate(arr):
            genre = str(item.get('archiveCollection') or '02')
            genre_groups.setdefault(genre, []).append(packed['r'][index])
        for genre in sorted(genre_groups):
            write_policy_pack(f'{key}_{genre}', {'k': keys, 'r': genre_groups[genre]}, len(genre_groups[genre]))
    expected_policy_files = {Path(meta['file'].split('?')[0]).name for meta in policy_shard_meta.values()}
    for old_file in out_policy.glob('*.json.gz'):
        if old_file.name not in expected_policy_files:
            old_file.unlink()
    pol_raw = json.dumps(pol_packed_obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    pol_gz = gzip.compress(pol_raw, compresslevel=9, mtime=0)
    pol_v = hashlib.sha256(pol_raw).hexdigest()[:10]
    (REPO / 'data' / 'policies.json.gz').write_bytes(pol_gz)
    print(f'  policies: {sum(len(v) for v in pol_data.values())} items, {len(policy_shard_meta)} parallel packs + {len(pol_gz)/1024:.1f}KB fallback (v={pol_v})')

    # 3. Also refresh compact columnar full library_bundle.json.gz as fallback/prefetch
    lib_all_raw, lib_all_gz = pack_columnar(all_lib)
    lib_all_v = hashlib.sha256(lib_all_raw).hexdigest()[:10]
    manifest = {
        'libTotal': len(all_lib),
        'libVersion': lib_all_v,
        'shards': shard_meta,
        'policiesFile': f'data/policies.json.gz?v={pol_v}',
        'policyShards': policy_shard_meta,
        'policiesVersion': pol_v,
        'policiesTotal': sum(len(v) for v in pol_data.values()),
    }
    (REPO / 'data' / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'
    )

    # 4. Inline minified CSS so a slow or failed stylesheet request can never expose bare HTML.
    site_css = (REPO / 'assets' / 'site.css').read_text(encoding='utf-8')
    ed_css = (REPO / 'assets' / 'editorial.css').read_text(encoding='utf-8')
    combined = site_css + '\n' + ed_css
    minified = minify_css(combined)
    css_v = hashlib.sha256(minified.encode('utf-8')).hexdigest()[:10]
    (REPO / 'assets' / 'app.min.css').write_text(minified, encoding='utf-8')
    print(f'  app.min.css: {len(combined)//1024}KB -> {len(minified)//1024}KB (v={css_v})')

    inline_css = '<style id="app-styles" data-version="' + css_v + '">' + minified + '</style>'
    for html_path in REPO.glob('*.html'):
        html = html_path.read_text(encoding='utf-8')
        html = re.sub(r"assets/site\.js\?v=[^\"']+", 'assets/site.js?v=20261227-shards1', html)
        html = re.sub(r"assets/library\.js\?v=[^\"']+", 'assets/library.js?v=20261228-summary1', html)
        html = re.sub(r"assets/search\.js\?v=[^\"']+", 'assets/search.js?v=20261228-or1', html)
        html = re.sub(r"assets/home\.js\?v=[^\"']+", 'assets/home.js?v=20261227-rel2', html)
        if 'id="app-styles"' in html:
            html = re.sub(r'<style id="app-styles"[^>]*>[\s\S]*?</style>', inline_css, html, count=1)
        else:
            html = re.sub(r'<link rel="stylesheet" href="assets/app\.min\.css\?v=[^"]+">', inline_css, html, count=1)
        html_path.write_text(html, encoding='utf-8')

    policies_path = REPO / 'policies.html'
    html = policies_path.read_text(encoding='utf-8')
    shard_declaration = 'window.POLICY_BUNDLE_SHARDS=' + json.dumps(policy_shard_meta, separators=(',', ':')) + ';'
    if 'window.POLICY_BUNDLE_SHARDS=' in html:
        html = re.sub(r'window\.POLICY_BUNDLE_SHARDS=\{[^;]+;', shard_declaration, html)
    else:
        html = html.replace("window.POLICY_BUNDLE_URL=", shard_declaration + "\nwindow.POLICY_BUNDLE_URL=", 1)
    html = re.sub(r"window\.POLICY_BUNDLE_URL='[^']*'", "window.POLICY_BUNDLE_URL='data/policies.json.gz?v=" + pol_v + "'", html)
    html = re.sub(r'data/policies\.json\.gz\?v=[^"\']+', 'data/policies.json.gz?v=' + pol_v, html)
    html = re.sub(r'assets/policy_loader\.js\?v=[^"\']+', 'assets/policy_loader.js?v=20261227-shards1', html)
    preloads = ''.join('<link rel="preload" href="' + meta['file'] + '" as="fetch" crossorigin>' for meta in policy_shard_meta.values())
    html = re.sub(r'(?:<link rel="preload" href="data/policies(?:\.json\.gz|/)[^"]*" as="fetch" crossorigin>)+', preloads, html)
    fallback = json.dumps([name + '.js?v=' + pol_v for name in ['data', 'legal_data', 'leadership_data', 'policy_data']], separators=(',', ':'))
    html = re.sub(r'window\.POLICY_FALLBACK=\[[^;]+;', 'window.POLICY_FALLBACK=' + fallback + ';', html)
    policies_path.write_text(html, encoding='utf-8')

    library_path = REPO / 'library.html'
    html = library_path.read_text(encoding='utf-8')
    shard_urls = {coll: meta['file'] for coll, meta in shard_meta.items()}
    html = re.sub(r'window\.LIBRARY_SHARDS=\{[^;]+;', 'window.LIBRARY_SHARDS=' + json.dumps(shard_urls, separators=(',', ':')) + ';', html)
    html = re.sub(r'assets/library_loader\.js\?v=[^"\']+', 'assets/library_loader.js?v=20261227-chunks1', html)
    dynamic_preload = '''<script>(function(){var c=new URLSearchParams(location.search).get('coll')||'01';var u=window.LIBRARY_SHARDS[c]||window.LIBRARY_SHARDS['01'];if(!u)return;(Array.isArray(u)?u:[u]).forEach(function(h){var l=document.createElement('link');l.rel='preload';l.as='fetch';l.href=h;l.crossOrigin='anonymous';document.head.appendChild(l);});})();</script>'''
    html = re.sub(r'<link rel="preload" href="data/lib/01\.json\.gz\?v=[^"]+" as="fetch" crossorigin>', dynamic_preload, html)
    old_preload = "if(u){var l=document.createElement('link');l.rel='preload';l.as='fetch';l.href=u;l.crossOrigin='anonymous';document.head.appendChild(l);}"
    new_preload = "if(u){(Array.isArray(u)?u:[u]).forEach(function(h){var l=document.createElement('link');l.rel='preload';l.as='fetch';l.href=h;l.crossOrigin='anonymous';document.head.appendChild(l);});}"
    html = html.replace(old_preload, new_preload)
    library_path.write_text(html, encoding='utf-8')
    print(f'SUMMARY: CSS_V={css_v} POL_V={pol_v} LIB_V={lib_all_v}')


if __name__ == '__main__':
    main()
