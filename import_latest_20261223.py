#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
SOURCE = Path('/tmp/cea-latest-20261223')
ORIGINALS = REPO / 'originals'

DOCS = [
    ('EC_2026-12-23_VISA_IP2911.pdf', '欧委会第九次签证暂停机制报告：伙伴国家免签合规情况', "Commission reports on partner countries' compliance with visa-free travel requirements", '2026-12-23', 'EU', '签证政策与人员往来', '政策文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/ip_26_2911'),
    ('EC_2026-12-23_VISA_REPORT_9.pdf', '第九次签证暂停机制正式报告', 'Ninth report under the Visa Suspension Mechanism', '2026-12-23', 'EU', '签证政策与人员往来', '政策文件', '欧盟委员会移民与内政总司', '', 'https://home-affairs.ec.europa.eu/document/9th-report-under-visa-suspension-mechanism_en'),
    ('EC_2026-12-23_VISA_SWD_9.pdf', '第九次签证暂停机制配套委员会工作文件', 'Commission Staff Working Document accompanying the Ninth Report under the Visa Suspension Mechanism', '2026-12-23', 'EU', '签证政策与人员往来', '政策文件', '欧盟委员会移民与内政总司', '', 'https://home-affairs.ec.europa.eu/document/download/4f897a8f-7986-4f37-81c3-809398404892_en?filename=SWD%20Ninth%20Report%20under%20the%20Visa%20Suspension%20Mechanism.pdf'),
    ('EC_2026-12-22_UKRAINE_IP2898.pdf', '欧委会向乌克兰拨付近100亿欧元支持贷款', 'Commission disburses nearly €10 billion to Ukraine under the €90 billion Ukraine Support Loan', '2026-12-22', 'EU', '乌克兰与对外援助', '政策文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/ip_26_2898'),
    ('EC_2026-12-22_DUKOVANY_IP2891.pdf', '欧委会批准捷克杜科瓦尼两台核电机组建设运营国家援助', 'Commission approves Czech State aid for construction and operation of two new nuclear units in Dukovany', '2026-12-22', 'EU', '能源与国家援助', '政策文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/ip_26_2891'),
    ('EC_2026-12-21_MATCH_STATEMENT2902.pdf', '欧委会关于美国国会通过MATCH法案的声明', 'Statement by the Commission on the adoption by the US Congress of the MATCH Act', '2026-12-21', 'EU', '欧美关系与半导体出口管制', '官方文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/statement_26_2902'),
    ('EC_2026-12-18_STEEL_IP2852.pdf', '欧委会更新欧盟钢铁关税配额分配', 'Commission updates EU steel tariff quota distribution', '2026-12-18', 'EU', '钢铁贸易与关税配额', '政策文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/ip_26_2852'),
    ('EC_2026-12-17_SAFE_IP2877.pdf', '欧委会公布SAFE第二轮127亿欧元初步分配方案', 'Commission announces tentative allocation of remaining €12.7 billion under SAFE', '2026-12-17', 'EU', '欧洲防务与SAFE', '政策文件', '欧盟委员会', '', 'https://ec.europa.eu/commission/presscorner/detail/en/ip_26_2877'),
    ('COUNCIL_2026-12-16_EU_PRIORITIES_2027.pdf', '欧盟机构关于2027年竞争力、韧性与可负担性的联合宣言', 'EU priorities for 2027: competitiveness, resilience and affordability', '2026-12-16', 'EU', '欧盟2027年立法优先事项', '峰会公报', '欧洲理事会／欧盟委员会／欧洲议会', '', 'https://www.consilium.europa.eu/en/press/press-releases/2026/12/16/eu-priorities-for-2027-competitiveness-resilience-and-affordability/'),
    ('CN_2026-12-19_MOFCOM_69.pdf', '商务部公告2026年第69号：对原产于美国、韩国和欧盟的进口三元乙丙橡胶反倾销措施期终复审裁定', 'MOFCOM Announcement No. 69 of 2026 on expiry review of anti-dumping measures on EPDM imports from the United States, South Korea and the European Union', '2026-12-19', 'CN', '反倾销与三元乙丙橡胶', '法律法规', '中华人民共和国商务部', '', 'https://www.mofcom.gov.cn/zwgk/zcfb/art/2026/art_b5970796634446bfae47dabca3c466dd.html'),
    ('CN_2026-12-14_MOFCOM_68.pdf', '商务部公告2026年第68号：将德国辛德豪瑟材料有限公司移出出口管制管控名单', 'MOFCOM Announcement No. 68 of 2026 on removing Sindhauser Materials GmbH of Germany from the export control list', '2026-12-14', 'CN', '出口管制与德国企业', '法律法规', '中华人民共和国商务部', '', 'https://www.mofcom.gov.cn/zwgk/zcfb/art/2026/art_1d18aa8d6445437caa4fd5dc218ab308.html'),
    ('CN_2026-12-01_MOFCOM_66.pdf', '商务部公告2026年第66号：就欧盟碳边境调节机制及扩围提案对中国贸易的影响公开征求意见', 'MOFCOM Announcement No. 66 of 2026: public consultation on the trade impact of EU CBAM and its proposed downstream extension', '2026-12-01', 'CN', 'CBAM与中欧贸易', '官方文件', '中华人民共和国商务部', '', 'https://www.mofcom.gov.cn/zwgk/zcfb/art/2026/art_e35f2f6053f043f8bdad5921d518cb3d.html'),
    ('CN_2026-12-22_WANGYI_KALLAS.pdf', '王毅同欧盟外交与安全政策高级代表卡拉斯通电话', 'Wang Yi speaks with EU High Representative for Foreign Affairs and Security Policy Kaja Kallas', '2026-12-22', 'CN', '中欧关系与乌克兰危机', '会议纪要', '中华人民共和国外交部', '王毅', 'https://www.mfa.gov.cn/wjbzhd/202612/t20261222_12084575.shtml'),
    ('BRUEGEL_WP36_2026.pdf', '中国构建替代性国际货币体系的进展评估', 'How far has China got in building an alternative monetary system?', '2026-12-15', 'INTL', '人民币国际化与货币体系', '工作论文', 'Bruegel', 'Alicia García-Herrero; Haoxin Mu', 'https://www.bruegel.org/working-paper/how-far-has-china-got-building-alternative-monetary-system'),
    ('BRUEGEL_WP37_2026.pdf', '印度卢比疲软：结构性弱点与政策改革', 'India in the eye of the storm: how to read the rupee’s weakness', '2026-12-21', 'INTL', '印度经济与国际货币', '工作论文', 'Bruegel', 'Alicia García-Herrero; Rajeswari Sengupta', 'https://www.bruegel.org/working-paper/india-eye-storm-how-read-rupees-weakness'),
    ('BRUEGEL_2026-12-03_MATCH_ACT.pdf', 'MATCH法案下欧洲是否应协同维护ASML利益', 'Matching the MATCH Act: pros and cons of Europe stepping in to defend ASML', '2026-12-03', 'INTL', '半导体出口管制与欧美协调', '智库分析', 'Bruegel', 'Jordan Becker; Matthew DiGiuseppe', 'https://www.bruegel.org/first-glance/matching-match-act-pros-and-cons-europe-stepping-defend-asml'),
    ('BRUEGEL_2026-12-11_DEFENCE_SPENDING.pdf', '欧洲2014年以来增加防务开支的成效评估', "What has Europe's post-2014 defence spending increase bought?", '2026-12-11', 'INTL', '欧洲防务开支与军事能力', '智库分析', 'Bruegel', 'Jordan Becker; Francis X. Murphy; Ryan Van Wie', 'https://www.bruegel.org/analysis/what-has-europes-post-2014-defence-spending-increase-bought'),
    ('BRUEGEL_2026-12-15_AI_SINGULARITY.pdf', '2026年人工智能能力重大转变的证据与影响', 'The singularity has started: evidence for a major AI shift in 2026', '2026-12-15', 'INTL', '人工智能与技术政策', '智库分析', 'Bruegel', 'Bertin Martens', 'https://www.bruegel.org/analysis/singularity-has-started-evidence-major-ai-shift-2026'),
    ('ARXIV_2612.37369.pdf', '欧洲关键药品供应链短缺风险研究', 'European shortage risks in critical medicine supply chains', '2026-12-22', 'INTL', '关键药品与供应链韧性', '学术论文', 'arXiv', 'Elma Dervic; Alessandro Pesce; Liubov Melnikova; Andy Haines; Peter Klimek', 'https://arxiv.org/abs/2612.37369v1'),
    ('ARXIV_2612.33848.pdf', 'CRA与NIS2合规追踪的政策代码框架：国家公共部门试点', 'A Policy-as-Code Framework for CRA and NIS2 Compliance Tracking: Design and Early Deployment in a National Public-Sector Pilot', '2026-12-21', 'INTL', '网络安全合规与数字治理', '学术论文', 'arXiv', 'Florentina-Mihaela Curcă; Alexandra Mihaela Chirlejan; Cristina Burcă; Nikolaos Kekatos; Dragos Lăcraru', 'https://arxiv.org/abs/2612.33848v1'),
]


def load_library():
    text = (REPO / 'library_data.js').read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    value, end = json.JSONDecoder().raw_decode(text[match.end():].lstrip())
    return text, match, value


def verify(path):
    if not path.is_file() or not path.read_bytes().startswith(b'%PDF-'):
        raise ValueError('PDF文件头无效：' + path.name)
    info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    if pages < 1:
        raise ValueError('PDF页数为零：' + path.name)
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(3, pages)), str(path), '-'], text=True, timeout=45)
    if len(text.strip()) < 40:
        raise ValueError('PDF正文无法验证：' + path.name)
    return pages, round(path.stat().st_size / 1024), hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ORIGINALS.mkdir(exist_ok=True)
    text, match, library = load_library()
    existing_sources = {str(d.get('src') or '').lower() for d in library}
    existing_titles = {str(d.get('originalTitle') or d.get('title') or '').casefold() for d in library}
    added = []
    for filename, zh, en, date, side, cat, kind, inst, authors, src in DOCS:
        if src.lower() in existing_sources or en.casefold() in existing_titles:
            print('SKIP', filename)
            continue
        source = SOURCE / filename
        pages, size, digest = verify(source)
        target = ORIGINALS / filename
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('同名文件内容冲突：' + filename)
        if not target.exists():
            shutil.copy2(source, target)
        item = {
            'id': 'LATEST-20261223-' + filename.removesuffix('.pdf'),
            'title': zh, 'originalTitle': en, 'date': date, 'year': '2026', 'side': side,
            'cat': cat, 'topic': cat, 'type': kind, 'inst': inst, 'authors': authors,
            'tags': [cat, '2026年12月更新'], 'file': 'originals/' + filename,
            'fmt': 'pdf', 'sizeKB': size, 'pages': pages, 'sha256': digest,
            'src': src, 'external': False, 'hosted': False,
        }
        item.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(item))))
        library.append(item)
        added.append(item)
        existing_sources.add(src.lower())
        existing_titles.add(en.casefold())
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n]'
        end = text.rfind('];')
        if end < 0:
            raise ValueError('library_data.js数组结尾未找到')
        text = text[:end] + insertion + text[end + 2:]
        (REPO / 'library_data.js').write_text(text, encoding='utf-8')
    print(json.dumps({'added': len(added), 'official': sum(d['type'] not in ('工作论文', '学术论文', '智库分析') for d in added), 'research': sum(d['type'] in ('工作论文', '学术论文', '智库分析') for d in added)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
