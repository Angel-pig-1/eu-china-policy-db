#!/usr/bin/env python3
import csv
import hashlib
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path('/Users/angel/Desktop/中欧长程资料')
BATCH = ROOT / '2026-12-03_并行补充'
BATCH_ID = '20261203'
SOURCES = {
    'LAW_EU': BATCH / '01_欧盟法律政策',
    'LAW_COUNTRY': BATCH / '02_欧洲各国法律',
    'TT': BATCH / '03_国际智库与学术',
    'SPEECH': BATCH / '04_领导讲话',
    'EUUS': BATCH / '05_欧美关系',
    'CNOPEN': BATCH / '06_中文公开研究',
}
TARGETS = {
    'LAW': ROOT / '欧洲法律政策', 'TT': ROOT / '国际智库研究',
    'SPEECH': ROOT / '领导讲话与最新政策', 'EUUS': ROOT / '欧美关系',
    'CNOPEN': ROOT / '中文公开研究',
}


def norm(value):
    normalized = unicodedata.normalize('NFKC', value or '').lower()
    return ''.join(char for char in normalized if char.isalnum())


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def failed_record(row):
    status = (row.get('状态') or row.get('下载状态') or '').lower()
    return any(word in status for word in ['失败', '无法', '未下载', '不存在', '待下载', 'failed', 'error'])


def title_keys(row):
    return {norm(row.get(field)) for field in ['标题', '中文题名', '原文标题', '校验标题'] if row.get(field)}


def write_rows(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def link(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.stat().st_size != source.stat().st_size:
            raise ValueError('目标同名文件大小不同：' + str(target))
        return
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def safe_folder(value):
    value = re.sub(r'[\\/:*?"<>|；;，,]+', '_', value or '综合')
    return value.strip(' ._')[:70] or '综合'


def law_folder(row):
    text = row['主题'] + ' ' + row['标题'] + ' ' + row['中文题名']
    if re.search(r'关键矿产|关键原材料|mineral|raw material', text, re.I):
        folder = '02_关键矿产与矿业'
    elif re.search(r'人口贩运|人权|劳动|供应链尽责|LkSG|trafficking|human rights', text, re.I):
        folder = '02_人权劳动与供应链'
    elif re.search(r'人工智能|AI|数字|网络安全|cyber', text, re.I):
        folder = '01_AI数字数据'
    elif re.search(r'知识产权|商标|专利|trade mark', text, re.I):
        folder = '03_知识产权'
    elif re.search(r'能源|绿色|climate|energy|fusion', text, re.I):
        folder = '05_环境气候与能源'
    elif re.search(r'药品|药用|medicinal|pharmaceutical', text, re.I):
        folder = '10_公共卫生与消费者'
    elif re.search(r'科研|创新|research|innovation', text, re.I):
        folder = '08_教育科研'
    elif re.search(r'移民|庇护|边境|外交|安全|防务|immigration|asylum|China-Strategie', text, re.I):
        folder = '09_移民安全与国防'
    else:
        folder = '04_贸易投资与竞争'
    return row['国家/地区'] + '/' + folder + '/' + Path(row['本地文件']).name


def chinese_category(topic):
    if re.search(r'移民|教育|社会文化|舆论', topic):
        return '社会文化'
    if re.search(r'AI|人工智能|数字|矿产|能源|绿色|网络安全|ESG', topic, re.I):
        return '科技能源'
    if re.search(r'安全|人权|法律|供应链尽责', topic):
        return '安全法律'
    if re.search(r'经济|贸易|投资|供应链', topic):
        return '经济贸易'
    return '政治外交'


def speech_topic(topic):
    if re.search(r'人工智能|数字|量子|技术', topic):
        return '经贸科技'
    if re.search(r'防务|军事|和平|乌克兰|国际秩序', topic):
        return '安全防务'
    if re.search(r'气候|能源', topic):
        return '能源气候'
    if re.search(r'犹太|反犹|新闻自由|民主|历史记忆', topic):
        return '社会文化'
    return '领导讲话'


def language(country):
    languages = {
        '德国': '德语', '法国': '法语', '西班牙': '西班牙语', '意大利': '意大利语', '荷兰': '荷兰语',
        '瑞典': '瑞典语', '英国': '英语', '爱尔兰': '英语', '葡萄牙': '葡萄牙语', '丹麦': '丹麦语',
        '芬兰': '芬兰语', '波兰': '波兰语', '捷克': '捷克语', '斯洛伐克': '斯洛伐克语',
        '斯洛文尼亚': '斯洛文尼亚语', '匈牙利': '匈牙利语', '罗马尼亚': '罗马尼亚语',
        '保加利亚': '保加利亚语', '希腊': '希腊语', '爱沙尼亚': '爱沙尼亚语', '拉脱维亚': '拉脱维亚语',
        '立陶宛': '立陶宛语', '克罗地亚': '克罗地亚语', '奥地利': '德语', '比利时': '法语/荷兰语',
        '卢森堡': '法语/德语', '马耳他': '马耳他语', '塞浦路斯': '希腊语', '冰岛': '冰岛语',
        '挪威': '挪威语', '瑞士': '德语/法语/意大利语', '安道尔': '加泰罗尼亚语', '列支敦士登': '德语',
        '摩纳哥': '法语', '圣马力诺': '意大利语', '梵蒂冈': '意大利语', '阿尔巴尼亚': '阿尔巴尼亚语',
        '科索沃': '阿尔巴尼亚语', '白俄罗斯': '白俄罗斯语/俄语', '摩尔多瓦': '罗马尼亚语',
        '黑山': '黑山语', '北马其顿': '马其顿语', '塞尔维亚': '塞尔维亚语', '乌克兰': '乌克兰语',
        '俄罗斯': '俄语', '亚美尼亚': '亚美尼亚语', '阿塞拜疆': '阿塞拜疆语', '格鲁吉亚': '格鲁吉亚语',
        '哈萨克斯坦': '哈萨克语', '土耳其': '土耳其语',
    }
    return languages.get(country, '英语')


def main():
    staged = []
    for kind, folder in SOURCES.items():
        for row in read_rows(folder / 'manifest.csv'):
            if '国家/地区' not in row:
                row['国家/地区'] = row.get('国家', '')
            if '主题' not in row:
                row['主题'] = row.get('领域', '')
            if '落地页' not in row:
                row['落地页'] = row.get('官方落地页', '')
            if '核验说明' not in row:
                row['核验说明'] = row.get('验证说明', '')
            if not row.get('SHA256'):
                match = re.search(r'SHA256[=：\s]+([0-9a-fA-F]{64})', row.get('核验说明', ''))
                row['SHA256'] = match.group(1).lower() if match else ''
            row.setdefault('作者', '')
            status = row.get('状态', '')
            if not (status == '成功' or (('已下载' in status or '已恢复' in status) and '失败' not in status)):
                print('跳过未下载记录', kind, row.get('中文题名', row.get('标题', '')))
                continue
            relative = row['本地文件']
            source = folder / relative
            if not source.is_file():
                alternatives = [folder.parent / relative, BATCH / relative]
                source = next((candidate for candidate in alternatives if candidate.is_file()), source)
            if not source.is_file():
                raise ValueError('PDF缺失：' + str(source))
            with source.open('rb') as source_file:
                header = source_file.read(1024)
            if b'%PDF-' not in header:
                raise ValueError('PDF文件头无效：' + str(source))
            if source.stat().st_size != int(row['文件大小（字节）']) or sha256(source) != row['SHA256']:
                raise ValueError('文件大小或SHA256不一致：' + str(source))
            result = subprocess.run(['pdfinfo', str(source)], check=True, capture_output=True, text=True, timeout=20)
            pages = int(re.search(r'^Pages:\s+(\d+)', result.stdout, re.M).group(1))
            if pages != int(row['页数']) or pages < 1:
                raise ValueError('页数不一致：' + str(source))
            staged.append((kind, row, source))

    hashes = {}
    for kind, row, source in staged:
        if row['SHA256'] in hashes:
            raise ValueError('本批内容重复：' + row['中文题名'] + ' / ' + hashes[row['SHA256']])
        hashes[row['SHA256']] = row['中文题名']

    duplicate_hashes = set()
    size_map = {}
    for kind, row, source in staged:
        size_map.setdefault(source.stat().st_size, set()).add(row['SHA256'])
    for folder in [ROOT / '知网文献'] + list(TARGETS.values()):
        manifest = folder / 'manifest.csv'
        if not manifest.exists():
            continue
        for row in read_rows(manifest):
            if row.get('SHA256') in hashes:
                duplicate_hashes.add(row['SHA256'])
                print('跳过既有同内容', hashes[row['SHA256']])
            relative = row.get('本地文件') or row.get('本地文件名')
            if not relative:
                continue
            path = folder / relative
            if path.is_file() and path.stat().st_size in size_map:
                actual = sha256(path)
                if actual in hashes:
                    duplicate_hashes.add(actual)
                    print('跳过既有同内容', hashes[actual], path)
    staged = [item for item in staged if item[1]['SHA256'] not in duplicate_hashes]
    print('跨库去重', len(duplicate_hashes), '份，待合并', len(staged), '份')

    target_rows = {key: read_rows(folder / 'manifest.csv') for key, folder in TARGETS.items()}
    for key, rows in list(target_rows.items()):
        successful_titles = set()
        for row in rows:
            if not failed_record(row):
                successful_titles.update(title_keys(row))
        retained = [row for row in rows if not (failed_record(row) and title_keys(row) & successful_titles)]
        if len(retained) != len(rows):
            print('清理已恢复的旧失败题录', key, len(rows) - len(retained), '条')
        target_rows[key] = retained
    titles = {}
    for key, rows in target_rows.items():
        successful_rows = []
        for row in rows:
            status = (row.get('状态') or row.get('下载状态') or '').lower()
            failed = any(word in status for word in ['失败', '无法', '未下载', '不存在', '待下载', 'failed', 'error'])
            succeeded = any(word in status for word in ['成功', '已下载', 'downloaded', 'verified', 'success', 'ok'])
            if succeeded and not failed:
                successful_rows.append(row)
        titles[key] = {norm(row.get('标题') or row.get('中文题名')) for row in successful_rows}
    added = {key: 0 for key in TARGETS}
    used_speech_ids = {row.get('编号', '') for row in target_rows['SPEECH']}

    def next_speech_id():
        sequence = 1
        while True:
            candidate = 'BATCH-' + BATCH_ID + '-' + str(sequence).zfill(3)
            if candidate not in used_speech_ids:
                used_speech_ids.add(candidate)
                return candidate
            sequence += 1

    for kind, row, source in staged:
        target_key = ('LAW' if kind.startswith('LAW_') else 'TT' if kind.startswith('TT_')
                      else 'SPEECH' if kind.startswith('SPEECH') else 'EUUS' if kind.startswith('EUUS')
                      else 'CNOPEN' if kind.startswith('CNOPEN') else kind)
        if norm(row['标题']) in titles[target_key] or norm(row['中文题名']) in titles[target_key]:
            print('跳过同题', target_key, row['中文题名'])
            continue
        folder = TARGETS[target_key]
        if target_key == 'LAW':
            relative = law_folder(row)
            link(source, folder / relative)
            record = {
                '标题': row['标题'], '中文题名': row['中文题名'], '机构': row['机构'], '国家': row['国家/地区'],
                '日期': row['日期'], '领域': row['主题'], '官方落地页': row['落地页'], 'PDF URL': row['PDF URL'],
                '本地文件': relative, '状态': '已下载并验证', '页数': row['页数'], '文件大小（字节）': row['文件大小（字节）'],
                '语言': language(row['国家/地区']), '关联文本': '2026-12-03六类并行补充',
                '验证说明': row['核验说明'] + '；总库复核SHA256=' + row['SHA256'],
            }
        elif target_key == 'TT':
            relative = '09_2026年12月并行补充/' + safe_folder(row['主题']) + '/' + source.name
            link(source, folder / relative)
            record = {
                '标题': row['标题'], '中文题名': row['中文题名'], '机构': row['机构'], '国家/地区': row['国家/地区'],
                '日期': row['日期'], '主题': row['主题'], '作者': row['作者'], '落地页': row['落地页'],
                'PDF URL': row['PDF URL'], '本地文件': relative, '状态': '已下载并验证', '页数': row['页数'],
                '文件大小（字节）': row['文件大小（字节）'],
                '核验说明': row['核验说明'] + '；总库复核SHA256=' + row['SHA256'],
            }
        elif target_key == 'EUUS':
            relative = '2026年12月并行补充/' + safe_folder(row['主题']) + '/' + source.name
            link(source, folder / relative)
            record = {
                '标题': row['标题'], '中文题名': row['中文题名'], '机构/作者': row['机构'] + ' / ' + row['作者'],
                '日期': row['日期'], '主题': row['主题'], '落地页': row['落地页'], 'PDF URL': row['PDF URL'],
                '本地文件': relative, '状态': '已下载并核验PDF/页数/标题', '页数': row['页数'],
                '校验标题': row['标题'], '文件大小字节': row['文件大小（字节）'],
            }
        elif target_key == 'CNOPEN':
            category = chinese_category(row['主题'])
            relative = '2026年12月并行补充/' + category + '/' + source.name
            link(source, folder / relative)
            record = {
                '分类': category, '标题': row['中文题名'], '作者': row['作者'], '机构': row['机构'],
                '年份': row['日期'][:4], '来源': row['机构'], '关键词': row['主题'],
                '检索词': '2026-12-03六类并行补充', '知网详情URL': row['落地页'], '本地文件名': relative,
                '文件类型': 'PDF', '页数': row['页数'], '文件大小字节': row['文件大小（字节）'],
                '下载状态': '已下载', '校验与备注': row['核验说明'] + '；SHA256=' + row['SHA256'],
            }
        else:
            person, _, role = row['作者'].partition('，')
            relative = row['国家/地区'] + '/' + row['机构'] + '/领导讲话/' + source.name
            link(source, folder / relative)
            record = {
                '编号': next_speech_id(), '中文题名': row['中文题名'],
                '原文标题': row['标题'], '人物': person, '职务': role or row['机构'],
                '国家/机构': row['国家/地区'] + '/' + row['机构'], '主题': speech_topic(row['主题']),
                '场合': row['主题'].split('；')[0], '日期': row['日期'], '官方落地页': row['落地页'],
                '实际原文地址': row['PDF URL'], '本地文件': relative, '格式': 'pdf', '状态': '成功',
                '校验说明': row['核验说明'], '文件字节数': row['文件大小（字节）'], 'SHA256': row['SHA256'],
                '下载时间': '2026-12-03',
            }
        target_rows[target_key].append(record)
        titles[target_key].add(norm(row['标题']))
        titles[target_key].add(norm(row['中文题名']))
        added[target_key] += 1

    successful_titles = set()
    for rows in target_rows.values():
        for row in rows:
            if not failed_record(row):
                successful_titles.update(title_keys(row))
    for key, rows in list(target_rows.items()):
        target_rows[key] = [row for row in rows if not (failed_record(row) and title_keys(row) & successful_titles)]

    for key, rows in target_rows.items():
        write_rows(TARGETS[key] / 'manifest.csv', rows)
    print('总库实际新增', added, '合计', sum(added.values()))


if __name__ == '__main__':
    main()
