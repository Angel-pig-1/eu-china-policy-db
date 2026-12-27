#!/usr/bin/env python3
import json
import re
from collections import Counter
from pathlib import Path

import taxonomy
from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
COUNTRIES = ['奥地利', '比利时', '保加利亚', '克罗地亚', '塞浦路斯', '捷克', '丹麦', '爱沙尼亚', '芬兰', '法国', '德国', '希腊', '匈牙利', '爱尔兰', '意大利', '拉脱维亚', '立陶宛', '卢森堡', '马耳他', '荷兰', '波兰', '葡萄牙', '罗马尼亚', '斯洛伐克', '斯洛文尼亚', '西班牙', '瑞典', '阿尔巴尼亚', '安道尔', '亚美尼亚', '阿塞拜疆', '白俄罗斯', '波斯尼亚和黑塞哥维那', '格鲁吉亚', '冰岛', '哈萨克斯坦', '科索沃', '列支敦士登', '摩尔多瓦', '摩纳哥', '黑山', '北马其顿', '挪威', '俄罗斯', '圣马力诺', '塞尔维亚', '瑞士', '土耳其', '乌克兰', '英国', '梵蒂冈']
EU27 = set(COUNTRIES[:27])


def country_for(item):
    if item.get('country') in COUNTRIES:
        return item['country']
    title = str(item.get('title') or '')
    if not str(item.get('id') or '').startswith(('LAW-', 'LAW_')):
        return ''
    for country in COUNTRIES:
        if not title.startswith(country):
            continue
        if any(marker in title for marker in ['欧委会', '欧盟委员会', 'SWD', '批准决定', '联系协定', 'SAA']):
            continue
        return country
    return ''


def provenance_type(src):
    value = str(src or '').casefold()
    if 'wipo.int' in value:
        return 'WIPO Lex'
    if 'eur-lex.europa.eu' in value:
        return 'EUR-Lex'
    if 'consilium.europa.eu' in value:
        return '欧盟理事会官方来源'
    if value.startswith('http'):
        return '官方发布来源'
    return '本地归档来源'


def is_policy_not_law(title):
    if re.search(r'法令|法案|法典|条例|基本法|宪法|Program Law|Decree-Law', title, re.I):
        return False
    return bool(re.search(r'报告|计划|规划|纲要|蓝皮书|国家议程|人工智能议程|行动计划|进展|年报|简报|影响评估|审议意见|政府纲领|国家纲领|主席国计划|数字化.*概念|人工智能发展概念|Strategic Plan|Intellectual Property and Innovation Strategy|Strategy for Intellectual Property', title, re.I))


def repair_future_year(item):
    values = [str(item.get('versionYear') or ''), str(item.get('year') or ''), str(item.get('date') or '')[:4]]
    if all(not value.isdigit() or int(value) <= 2026 for value in values):
        return
    text = str(item.get('title') or '') + ' ' + str(item.get('originalTitle') or '')
    years = [int(value) for value in re.findall(r'\b(?:18|19|20)\d{2}\b', text) if int(value) <= 2026]
    if not years:
        return
    year = str(max(years))
    item['year'] = year
    item['versionYear'] = year
    if not str(item.get('date') or '') or str(item.get('date'))[:4].isdigit() and int(str(item.get('date'))[:4]) > 2026:
        item['date'] = year


LEGAL_TYPE_RULES = [
    ('知识产权', r'知识产权|专利|商标|版权|著作权|工业产权|外观设计|工业设计|商业秘密|技术转让|发明|知识与艺术作品|数据汇编'),
    ('数据与个人信息保护', r'数据保护|个人数据|数据\(使用与访问\)|信息自由|信息保护|信息、文件与自由'),
    ('网络与信息安全', r'网络安全|信息安全|在线安全'),
    ('数字与人工智能', r'人工智能|数字转型|数字社会|数字十年|数字市场|数字服务|电子商务|数字创新|数字白俄罗斯|信息社会服务'),
    ('劳动、平等与社会', r'劳动|工作时间|最低工资|就业|平等|非歧视|工作环境|工作安全|工作与生活平衡|透明度法'),
    ('卫生与健康', r'卫生服务|感染保护|传染病'),
    ('民商事与消费者', r'民法典|消费者|商法典'),
    ('资源、工业与农业', r'矿业|矿物|矿产|地质|农业|食品|饲料|兽医|植物健康|工业状况'),
    ('教育与文化', r'教育|文化机构'),
    ('气候、环境与能源', r'气候|环境|能源|循环经济|废物|污染土壤|二氧化碳|可再生能源'),
    ('移民、边境与融入', r'移民|居留|外国人|边境|庇护'),
    ('国防与国家安全', r'国防|国家安全法|情报服务|关键组织韧性|国家经济供给'),
    ('投资、竞争与贸易', r'投资|收购|竞争|对外经济|采购|经济区|出口管制|公共部门合同|第三国交易'),
    ('财税与金融', r'税|财政|预算|金融服务与市场'),
    ('宪法、选举与治理', r'基本法|选举|大选|解散议会|总统.*指令|政府纲领|加入.*联盟|公共行政|意识形态'),
    ('外交与欧洲一体化', r'外交|外贸|主席国|欧盟.*纲领|自由贸易区'),
]


def legal_type_for(title):
    for legal_type, pattern in LEGAL_TYPE_RULES:
        if re.search(pattern, title, re.I):
            return legal_type
    return '其他专门法律'


def main():
    changed_files = []
    all_items = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM')]:
        path = REPO / filename
        text = path.read_text(encoding='utf-8')
        match = re.search(r'const\s+' + name + r'\s*=\s*', text)
        remainder = text[match.end():]
        start = match.end() + len(remainder) - len(remainder.lstrip())
        records, end = json.JSONDecoder().raw_decode(text[start:])
        changed = False
        for item in records:
            normalized = taxonomy.normalize_item(item)
            if normalized.get('coll') != '01':
                continue
            country = country_for(item)
            if not country:
                continue
            item['country'] = country
            item['jurisdiction'] = country
            item['region'] = '中国' if country == '中国' else ('欧盟成员国' if country in EU27 else '非欧盟欧洲')
            repair_future_year(item)
            item['versionYear'] = item.get('versionYear') or item.get('year') or str(item.get('date') or '')[:4]
            title = str(item.get('title') or '')
            if is_policy_not_law(title):
                item['type'] = '官方文件'
                item['coll'] = '02'
                item['collName'] = taxonomy.GENRE_DEFS['02']
                adopted_year = str(item.get('adoptedDate') or item.get('adopted') or '')[:4]
                if adopted_year.isdigit() and int(adopted_year) <= 2026:
                    item['year'] = adopted_year
                    item['versionYear'] = adopted_year
                item.pop('legalType', None)
                changed = True
                continue
            legal_type = item.get('legalType') if item.get('legalType') not in (None, '', '未分类', '其他专门法律') else legal_type_for(title)
            item['legalType'] = legal_type
            item['cat'] = '国家法律 / ' + country + ' / ' + legal_type
            item['topic'] = '欧洲各国' + legal_type + '法律'
            tags = item.get('tags') if isinstance(item.get('tags'), list) else []
            item['tags'] = list(dict.fromkeys(tags + [country, legal_type, '法律版本']))
            revised = bool(re.search(r'合并|修订|截至|amend|consolidat|as of', title, re.I))
            item['versionNote'] = item.get('versionNote') or ('修订或合并文本；详见标题与官方来源' if revised else '版本信息见官方来源')
            item['versionStatus'] = item.get('versionStatus') or ('修订或合并文本' if revised else '官方列示文本')
            item['historyAvailable'] = bool(item.get('historyAvailable')) or revised or 'WIPO' in str(item.get('inst') or '')
            item['provenance'] = item.get('provenance') or item.get('src') or item.get('file') or ''
            item['provenanceType'] = item.get('provenanceType') or provenance_type(item.get('src'))
            changed = True
            all_items.append(item)
        if changed:
            payload = json.dumps(records, ensure_ascii=False, separators=(',', ':'))
            path.write_text(text[:start] + payload + text[start + end:], encoding='utf-8')
            changed_files.append(filename)
    coverage = []
    for country in COUNTRIES:
        items = [d for d in all_items if d.get('country') == country]
        years = sorted({str(d.get('versionYear') or '')[:4] for d in items if str(d.get('versionYear') or '')[:4]})
        coverage.append({
            'country': country,
            'lawCount': len(items),
            'legalTypes': dict(Counter(str(d.get('legalType') or '未分类') for d in items)),
            'versionYears': years,
            'withProvenance': sum(bool(d.get('provenance')) for d in items),
            'withVersionNote': sum(bool(d.get('versionNote')) for d in items),
            'withHistoricalIndicators': sum(bool(d.get('historyAvailable')) for d in items),
        })
    summary = {
        'countries': len(COUNTRIES),
        'countriesWithLaws': sum(d['lawCount'] > 0 for d in coverage),
        'missingCountries': [d['country'] for d in coverage if not d['lawCount']],
        'thinCountries': [d['country'] for d in coverage if 0 < d['lawCount'] < 3],
        'documents': len(all_items),
        'withProvenance': sum(bool(d.get('provenance')) for d in all_items),
        'withHistoricalIndicators': sum(bool(d.get('historyAvailable')) for d in all_items),
    }
    (REPO / 'data' / 'legal_coverage.json').write_text(json.dumps({'summary': summary, 'countries': coverage}, ensure_ascii=False, indent=2))
    print(json.dumps({'summary': summary, 'updatedFiles': changed_files}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
