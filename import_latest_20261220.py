#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent
SOURCE = Path('/tmp/cea-latest-20261220')
ORIGINALS = REPO / 'originals'


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
    if not match:
        raise ValueError(filename + ' missing ' + name)
    value, end = json.JSONDecoder().raw_decode(text[match.end():])
    return value, match.end(), match.end() + end


def write_const(filename, name, value):
    path = REPO / filename
    text = path.read_text(encoding='utf-8')
    _, start, end = load_const(filename, name)
    path.write_text(text[:start] + json.dumps(value, ensure_ascii=False, indent=2) + text[end:], encoding='utf-8')


def verify(filename):
    source = SOURCE / filename
    if not source.is_file() or not source.read_bytes().startswith(b'%PDF-'):
        raise ValueError('Invalid PDF: ' + filename)
    info = subprocess.check_output(['pdfinfo', str(source)], text=True, timeout=30)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    if pages < 1:
        raise ValueError('Zero pages: ' + filename)
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(3, pages)), str(source), '-'], text=True, timeout=30)
    if len(text.strip()) < 40:
        raise ValueError('No verifiable text: ' + filename)
    return pages, round(source.stat().st_size / 1024)


def copy_pdf(filename, target_name):
    source = SOURCE / filename
    target = ORIGINALS / target_name
    if target.exists() and hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
        raise ValueError('Conflicting target: ' + target_name)
    if not target.exists():
        shutil.copy2(source, target)
    return target


OFFICIAL = [
    ('52026DC1180.pdf', 'LAW_2026-12-09_COM_1180.pdf', '欧盟DiversifyEU通讯：加快欧洲供应韧性', "DiversifyEU: Accelerating Europe's Supply Resilience", '2026-12-09', '贸易与经济安全', '政策文件', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026DC1180', True),
    ('52026SC1180.pdf', 'LAW_2026-12-09_SWD_1180.pdf', 'DiversifyEU配套委员会工作文件：供应链风险与政策影响', 'Commission Staff Working Document accompanying DiversifyEU: Accelerating Europe\'s Supply Resilience', '2026-12-09', '贸易与经济安全', '政策文件', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026SC1180', False),
    ('52026PC1181_MAIN.pdf', 'LAW_2026-12-09_COM_1181.pdf', '欧盟高风险依赖防范与供应多元化框架条例提案', 'Proposal for a Regulation establishing a framework for reducing or preventing high-risk dependencies by accelerating the diversification of supplies of goods and services', '2026-12-09', '贸易与经济安全', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1181', True),
    ('52026PC1182.pdf', 'LAW_2026-12-09_COM_1182.pdf', '欧盟反倾销与反补贴贸易防御程序修订条例提案', 'Proposal for a Regulation amending Regulations (EU) 2016/1036, (EU) 2016/1037 and (EU) No 182/2011', '2026-12-09', '贸易与经济安全', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1182', True),
    ('52026PC1183.pdf', 'LAW_2026-12-09_COM_1183.pdf', '欧盟国际贸易规则执行与ReadyEU快速响应机制条例提案', 'Proposal for a Regulation amending Regulation (EU) No 654/2014 concerning the exercise of the Union\'s rights for the application and enforcement of international trade rules', '2026-12-09', '贸易与经济安全', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1183', True),
    ('52026PC1184_MAIN.pdf', 'LAW_2026-12-10_COM_1184.pdf', '欧盟产品合规、认证与市场监管综合条例提案', 'Proposal for a Regulation establishing rules for product compliance, accreditation, and market surveillance', '2026-12-10', '产品合规与市场监管', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1184', True),
    ('52026PC1185_MAIN.pdf', 'LAW_2026-12-09_COM_1185.pdf', '欧盟机动车型式批准与经济安全韧性修订条例提案', 'Proposal for a Regulation amending Regulation (EU) 2018/858 for strengthening the resilience of the internal market against economic security risks', '2026-12-09', '贸易与经济安全', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1185', True),
    ('52026PC1186.pdf', 'LAW_2026-12-09_COM_1186.pdf', '欧盟商业秘密保护指令经济安全修订提案', 'Proposal for a Directive amending Directive (EU) 2016/943 for strengthening the resilience of the Internal Market against economic security risks', '2026-12-09', '知识产权与经济安全', '法律法规', '欧盟委员会', 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1186', True),
    ('EUCO_ST20_2026.pdf', 'LAW_2026-12-16_EUCO_20.pdf', '欧洲理事会2026年12月16日结论：乌克兰、摩尔多瓦与欧盟扩大', 'European Council conclusions, 16 December 2026', '2026-12-16', '政治外交与扩大', '政策文件', '欧洲理事会', 'https://www.consilium.europa.eu/en/press/press-releases/2026/12/16/european-council-conclusions-16-december-2026/', True),
    ('COUNCIL_GLOBAL_HEALTH_2026-12-14.pdf', 'LAW_2026-12-14_ST_17159.pdf', '欧盟理事会全球卫生韧性倡议结论', 'The Global Health Resilience Initiative — Council conclusions', '2026-12-14', '公共卫生与全球治理', '政策文件', '欧盟理事会', 'https://data.consilium.europa.eu/doc/document/ST-17159-2026-INIT/en/pdf', True),
    ('COUNCIL_MARITIME_2026-12-15.pdf', 'LAW_2026-12-15_ST_17280.pdf', '欧盟理事会关于海事安全战略执行联合报告的结论', 'Council conclusions on the Joint Report on the implementation of the EU Maritime Security Strategy', '2026-12-15', '海事安全与防务', '政策文件', '欧盟理事会', 'https://data.consilium.europa.eu/doc/document/ST-17280-2026-INIT/en/pdf', True),
    ('DSA_C_2026_9129_EN.pdf', 'LAW_2026-12-16_C_9129.pdf', '欧盟《数字服务法》第22条可信举报者机制指南', 'Commission Communication — Guidelines on the trusted flagger mechanism under Article 22 of Regulation (EU) 2022/2065', '2026-12-16', '数据与数字治理', '政策文件', '欧盟委员会', 'https://digital-strategy.ec.europa.eu/en/library/guidelines-trusted-flaggers-under-digital-services-act', True),
    ('DSA_C_2026_9129_ANNEX1_EN.pdf', 'LAW_2026-12-16_C_9129_ANNEX1.pdf', '欧盟可信举报者机制指南附件一', 'Guidelines on trusted flaggers under the Digital Services Act — Annex I', '2026-12-16', '数据与数字治理', '政策文件', '欧盟委员会', 'https://digital-strategy.ec.europa.eu/en/library/guidelines-trusted-flaggers-under-digital-services-act', False),
    ('DSA_C_2026_9129_ANNEX2_EN.pdf', 'LAW_2026-12-16_C_9129_ANNEX2.pdf', '欧盟可信举报者机制指南附件二', 'Guidelines on trusted flaggers under the Digital Services Act — Annex II', '2026-12-16', '数据与数字治理', '政策文件', '欧盟委员会', 'https://digital-strategy.ec.europa.eu/en/library/guidelines-trusted-flaggers-under-digital-services-act', False),
]

SPEECHES = [
    ('SPEECH_26_2787_EN.pdf', 'LEAD_SPEECH_26_2787.pdf', '库比柳斯在2026年ASD布鲁塞尔会议上的讲话', 'Speech by Commissioner Kubilius at ASD Brussels Conference 2026', 'Andrius Kubilius', '欧盟防务与航天委员', '2026-12-09', 'ASD布鲁塞尔会议', '安全与防务', 'https://ec.europa.eu/commission/presscorner/detail/en/speech_26_2787'),
    ('SPEECH_26_2797_EN.pdf', 'LEAD_SPEECH_26_2797.pdf', '塞茹尔内关于《欧洲产品法》的讲话', 'Remarks by Executive Vice-President Séjourné on the European Product Act', 'Stéphane Séjourné', '欧盟委员会执行副主席', '2026-12-10', '欧洲产品法发布', '产业与产品政策', 'https://ec.europa.eu/commission/presscorner/detail/en/speech_26_2797'),
    ('SPEECH_26_2828_EN.pdf', 'LEAD_SPEECH_26_2828.pdf', '里贝拉、塞茹尔内与罗斯瓦尔关于《循环经济法》的联合新闻讲话', 'Joint Press remarks by Executive Vice-President Ribera, Executive Vice-President Séjourné and Commissioner Roswall on the Circular Economy Act', 'Teresa Ribera; Stéphane Séjourné; Jessika Roswall', '欧盟委员会执行副主席及委员', '2026-12-15', '《循环经济法》新闻发布', '循环经济与环境', 'https://ec.europa.eu/commission/presscorner/detail/en/speech_26_2828'),
    ('SPEECH_26_2841_EN.pdf', 'LEAD_SPEECH_26_2841.pdf', '库比柳斯在欧洲航天局中级部长级会议的开幕声明', 'Opening Statement by Commissioner Kubilius at the ESA Intermediate Ministerial Meeting', 'Andrius Kubilius', '欧盟防务与航天委员', '2026-12-15', '欧洲航天局中级部长级会议', '航天与防务', 'https://ec.europa.eu/commission/presscorner/detail/en/speech_26_2841'),
]

RESEARCH = [
    ('SWP_2026RP12.pdf', 'TT_2026-12-10_SWP_RP12.pdf', '专制化时代的侨民政策', 'Diaspora Policy in the Era of Autocratisation', '2026-12-10', '德国国际与安全事务研究所（SWP）', '移民与全球治理', '智库报告', '', 'https://www.swp-berlin.org/10.18449/2026RP12/', '01'),
    ('BRUEGEL_PB24_2026_WEB.pdf', 'TT_2026-12-08_BRUEGEL_PB24.pdf', '如何确保当前危机之后的欧洲能源安全', 'How to ensure European energy security beyond the current crisis', '2026-12-08', 'Bruegel', '能源安全', '智库报告', '', 'https://www.bruegel.org/policy-brief/how-ensure-european-energy-security-beyond-current-crisis', '01'),
    ('BRUEGEL_PB25_2026_WEB.pdf', 'TT_2026-12-16_BRUEGEL_PB25.pdf', '清除欧洲电气化道路上的障碍', "Removing the roadblocks from Europe's electric avenue", '2026-12-16', 'Bruegel', '能源与电气化', '智库报告', 'Alexander Roth; Jono Henderson; Georg Zachmann; Thomas Mramor; Simone Tagliapietra', 'https://www.bruegel.org/policy-brief/removing-roadblocks-europes-electric-avenue', '01'),
    ('BRUEGEL_PB26_2026_WEB.pdf', 'TT_2026-12-17_BRUEGEL_PB26.pdf', '预算增加仍不足：提升欧盟创新资金效能', 'A bigger budget is not enough: how to make European Union innovation funding deliver', '2026-12-17', 'Bruegel', '创新政策与欧盟预算', '智库报告', 'Zsolt Darvas; Bo Sangers; Reinhilde Veugelers', 'https://www.bruegel.org/policy-brief/bigger-budget-not-enough-how-make-european-union-innovation-funding-deliver', '01'),
    ('ECFR_JUNGLE_2026_WEB.pdf', 'TT_2026-12-08_ECFR_JUNGLE.pdf', '丛林手册：欧盟如何适应危机并推动制度改革', 'The jungle playbook: How the EU can adapt to survive', '2026-12-08', 'European Council on Foreign Relations (ECFR)', '欧盟制度与安全', '智库报告', 'Tiago Antunes; Nicu Popescu', 'https://ecfr.eu/publication/the-jungle-playbook-how-the-eu-can-adapt-to-survive/', '01'),
    ('ECFR_TUSK_CHINA_2026_WEB.pdf', 'TT_2026-12-10_ECFR_TUSK.pdf', '北京如何淹没图斯克的“欧洲之声”', 'How Beijing drowned out Tusk’s “voice of Europe”', '2026-12-10', 'European Council on Foreign Relations (ECFR)', '中欧关系与波兰', '智库分析', 'Alicja Bachulska', 'https://ecfr.eu/article/how-beijing-drowned-out-tusks-voice-of-europe/', '01'),
    ('CSEP_CRITICAL_MINERALS_2026.pdf', 'TT_2026-12-08_CSEP_MINERALS.pdf', '国际伙伴关系与印度关键矿产加工和回收生态系统的经验', "International partnerships and lessons for India's critical minerals processing and recycling ecosystem", '2026-12-08', 'Centre for Social and Economic Progress (CSEP)', '关键矿产与供应链', '智库报告', '', 'https://csep.org/wp-content/uploads/2026/12/International-partnerships-and-lessons-for-Indias-critical-minerals-processing-and-recycling-ecosystem.pdf', '01'),
]


def main():
    ORIGINALS.mkdir(exist_ok=True)
    era, _, _ = load_const('era_data.js', 'ERA')
    legal, _, _ = load_const('legal_data.js', 'LEGAL')
    lead, _, _ = load_const('leadership_data.js', 'LEAD')
    research, _, _ = load_const('longterm_data.js', 'LONGTERM')
    existing_library = {(d.get('src'), d.get('title')) for d in era + lead + research}
    existing_legal = {d.get('url') for d in legal}
    added = {'official': 0, 'policies': 0, 'speeches': 0, 'research': 0}
    for index, item in enumerate(OFFICIAL, 1):
        filename, target, zh, en, date, cat, kind, inst, src, in_policies = item
        if (src, zh) in existing_library:
            continue
        pages, size = verify(filename)
        copy_pdf(filename, target)
        doc_id = 'LATEST-LAW-' + target.removesuffix('.pdf')
        tags = [cat, '2026年12月更新']
        if 'COM_118' in target or 'SWD_1180' in target:
            tags.append('DiversifyEU')
        era.append({'id': doc_id, 'title': zh, 'originalTitle': en, 'date': date, 'year': date[:4], 'side': 'EU', 'coll': '04', 'collName': '欧洲法律', 'cat': cat, 'type': kind, 'inst': inst, 'tags': tags, 'file': 'originals/' + target, 'fmt': 'pdf', 'sizeKB': size, 'pages': pages, 'src': src, 'external': False, 'hosted': False})
        existing_library.add((src, zh))
        added['official'] += 1
        if in_policies and src not in existing_legal:
            legal.append({'id': doc_id, 'side': 'EU', 'name': en, 'cnLabel': zh, 'date': date, 'status': 'Official EU document; original PDF archived.', 'background': inst + '; ' + cat + '.', 'significance': en, 'affectedCount': 0, 'themes': [cat], 'sectors': [], 'url': src, 'file': target, 'nameZh': zh, 'backgroundZh': inst + '；' + cat + '。', 'significanceZh': zh, 'statusZh': '欧盟官方文件；已收录原文PDF。', 'source': 'official'})
            existing_legal.add(src)
            added['policies'] += 1
    for item in SPEECHES:
        filename, target, zh, en, person, role, date, event, cat, src = item
        if (src, zh) in existing_library:
            continue
        pages, size = verify(filename)
        copy_pdf(filename, target)
        doc_id = 'LATEST-' + target.removesuffix('.pdf')
        lead.append({'id': doc_id, 'title': zh, 'originalTitle': en, 'date': date, 'year': date[:4], 'side': 'EU', 'coll': '07', 'collName': '领导讲话与最新政策', 'cat': cat, 'type': '领导讲话', 'inst': '欧盟/欧盟委员会', 'authors': person, 'tags': [cat, event, person, role], 'file': 'originals/' + target, 'fmt': 'pdf', 'sizeKB': size, 'pages': pages, 'src': src, 'external': False, 'hosted': False})
        existing_library.add((src, zh))
        added['speeches'] += 1
    for item in RESEARCH:
        filename, target, zh, en, date, inst, cat, kind, authors, src, coll = item
        if any(d.get('src') == src for d in research):
            continue
        pages, size = verify(filename)
        copy_pdf(filename, target)
        tags = [cat, '2026年12月更新']
        if '_WEB.pdf' in filename:
            tags.append('官方网页全文PDF打印版')
        research.append({'id': 'LATEST-' + target.removesuffix('.pdf'), 'title': zh, 'date': date, 'year': date[:4], 'side': 'INTL', 'coll': coll, 'collName': '中欧关系' if coll == '01' else '欧美关系', 'cat': cat, 'type': kind, 'inst': inst, 'authors': authors, 'tags': tags, 'originalTitle': en, 'file': 'originals/' + target, 'fmt': 'pdf', 'sizeKB': size, 'pages': pages, 'src': src, 'external': False, 'hosted': False})
        existing_library.add((src, zh))
        added['research'] += 1
    write_const('era_data.js', 'ERA', era)
    write_const('legal_data.js', 'LEGAL', legal)
    write_const('leadership_data.js', 'LEAD', lead)
    write_const('longterm_data.js', 'LONGTERM', research)
    print(json.dumps(added, ensure_ascii=False), 'total', sum(added[k] for k in ['official', 'speeches', 'research']))


if __name__ == '__main__':
    main()
