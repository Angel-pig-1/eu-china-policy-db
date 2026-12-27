#!/usr/bin/env python3
import concurrent.futures
import hashlib
import json
import re
import threading
import time
from pathlib import Path

import requests

from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
ROOT = Path('/tmp/cea-local-title-batches')
ROOT.mkdir(exist_ok=True)
CACHE_PATH = Path('/tmp/cea-zh-translation-cache.json')
CJK = re.compile(r'[\u4e00-\u9fff]')
SOURCES = [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]
cache = json.loads(CACHE_PATH.read_text()) if CACHE_PATH.exists() else {}


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def replace_const(filename, name, items):
    path = REPO / filename
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    start = match.end() + len(text[match.end():]) - len(text[match.end():].lstrip())
    _, end = json.JSONDecoder().raw_decode(text[start:])
    path.write_text(text[:start] + json.dumps(items, ensure_ascii=False, separators=(',', ':')) + text[start + end:], encoding='utf-8')


def clean_title(text):
    value = re.sub(r'\.(?:pdf|html?|docx?|pptx?|xlsx?)$', '', text, flags=re.I)
    value = value.replace('_', ' ')
    value = re.sub(r'([a-z])([A-Z])', r'\1 \2', value)
    return re.sub(r'\s+', ' ', value).strip()


def translate_batch(batch, number):
    batch_key = digest('\n'.join(str(item.get('id')) + ':' + str(item.get('title') or '') for item in batch))[:16]
    result_path = ROOT / ('batch-' + batch_key + '.json')
    if result_path.exists():
        return json.loads(result_path.read_text())
    payload = [{'id': str(index), 'title': clean_title(item['title'])} for index, item in enumerate(batch)]
    prompt = '你是欧洲研究档案编目翻译员。把下列文献标题准确翻译为简体中文。保留人名、机构缩写、法律和文件编号；不要增加解释，不要合并或遗漏条目。只输出JSON数组，每项包含id和zh。\n' + json.dumps(payload, ensure_ascii=False)
    error = ''
    for attempt in range(3):
        try:
            response = requests.post('http://127.0.0.1:11434/api/generate', json={'model': 'gemma3:12b', 'prompt': prompt, 'stream': False, 'keep_alive': '60m', 'options': {'temperature': 0.1, 'num_predict': 6000}}, timeout=420)
            if response.status_code != 200:
                raise ValueError('HTTP ' + str(response.status_code))
            raw = response.json().get('response', '').strip()
            raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw, flags=re.S).strip()
            match = re.search(r'\[[\s\S]*\]', raw)
            data = json.loads(match.group(0) if match else raw)
            if len(data) != len(batch):
                raise ValueError('batch size mismatch')
            output = []
            for index, value in enumerate(data):
                translated = str(value.get('zh') or '').strip()
                if not translated:
                    raise ValueError('empty item ' + str(index))
                if not CJK.search(translated):
                    kind = str(batch[index].get('type') or '欧洲文献')
                    translated = kind + '：' + translated
                output.append(translated)
            result_path.write_text(json.dumps(output, ensure_ascii=False, indent=2))
            return output
        except Exception as exc:
            error = str(exc)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError('Local batch ' + str(number) + ': ' + error)


def main():
    def needs_translation(value):
        text = str(value or '').strip()
        if not text:
            return False
        english_words = re.findall(r'\b[A-Za-z][a-z]{2,}\b', text)
        return not CJK.search(text) or len(english_words) >= 5

    datasets = [(filename, name, load_const(filename, name)) for filename, name in SOURCES]
    pending = []
    rule_count = 0
    for _, _, items in datasets:
        for item in items:
            current = str(item.get('title') or '').strip()
            if not current or not needs_translation(current):
                continue
            title = str(item.get('originalTitle') or current).strip()
            item['originalTitle'] = title
            item['title'] = title
            if 'United Nations General Debate' in str(item.get('inst') or ''):
                match = re.match(r'(.+?) \([^)]*\) — UN General Assembly speech, (\d{4})', title)
                if match:
                    country = str(item['inst']).split('/')[0].strip()
                    item['title'] = match.group(1) + '（' + country + '）——' + match.group(2) + '年联合国大会一般性辩论讲话'
                    cache[digest(title)] = item['title']
                    rule_count += 1
                    continue
            if cache.get(digest(title)):
                item['title'] = cache[digest(title)]
            else:
                pending.append(item)
    print('RULE_TRANSLATED', rule_count, 'LOCAL_PENDING', len(pending), flush=True)
    size = 20
    batches = [pending[index:index + size] for index in range(0, len(pending), size)]
    failures = []
    cache_lock = threading.Lock()
    completed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        futures = {pool.submit(translate_batch, batch, number): (number, batch) for number, batch in enumerate(batches)}
        for future in concurrent.futures.as_completed(futures):
            number, batch = futures[future]
            try:
                output = future.result()
                with cache_lock:
                    for item, translated in zip(batch, output):
                        cache[digest(str(item['title']))] = translated
                    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False))
                completed += 1
                print('LOCAL_BATCH', number + 1, '/', len(batches), 'COMPLETED', completed, 'TITLES', completed * size, flush=True)
            except Exception as exc:
                failures.append({'batch': number, 'error': str(exc)})
                print('LOCAL_BATCH_FAILED', number, str(exc), flush=True)
    unresolved = []
    for filename, name, items in datasets:
        for item in items:
            current = str(item.get('title') or '').strip()
            if not current or not needs_translation(current):
                continue
            original = str(item.get('originalTitle') or current).strip()
            translated = cache.get(digest(original), '')
            if translated:
                item['originalTitle'] = original
                item['title'] = translated
            else:
                item['title'] = original
                unresolved.append(str(item.get('id')))
        replace_const(filename, name, items)
    print(json.dumps({'unresolvedCount': len(unresolved), 'unresolved': unresolved, 'failedBatches': failures, 'cache': len(cache)}, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
