#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent
SOURCE = Path('/tmp/cea-g20-20261221')
ORIGINALS = REPO / 'originals'

DOCS = [
    dict(filename='G20_2026_DORAL_DECLARATION.pdf', zh='G20迈阿密峰会《多拉尔宣言》', en='Doral Declaration', date='2026-12-15', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='领导人宣言', topic='全球经济增长与治理', src='https://www.whitehouse.gov/presidential-actions/2026/12/doral-declaration/', research=False),
    dict(filename='G20_2026_INNOVATION_STATEMENT.pdf', zh='G20创新部长声明', en='G20 Innovation Ministerial Statement', date='2026-09-02', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='部长声明', topic='创新与新兴技术', src='https://www.g20.utoronto.ca/2026/g20-innovation-ministerial-statement.pdf', research=False),
    dict(filename='G20_2026_CAROLINA_PRINCIPLES.pdf', zh='G20《卡罗来纳新兴技术原则》', en='The Carolina Principles for Emerging Technologies', date='2026-09-02', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='政策原则', topic='新兴技术治理', src='https://www.g20.utoronto.ca/2026/THE-CAROLINA-PRINCIPLES-FOR-EMERGING-TECHNOLOGIES.pdf', research=False),
    dict(filename='G20_2026_AI_OBJECTIVES.pdf', zh='G20人工智能繁荣目标', en='The G20 AI Prosperity Objectives', date='2026-09-02', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='政策文件', topic='人工智能与就业', src='https://www.g20.utoronto.ca/2026/THE-G20-AI-PROSPERITY-OBJECTIVES.pdf', research=False),
    dict(filename='G20_2026_AI_COMPACT.pdf', zh='G20人工智能繁荣契约', en='The AI Prosperity Compact', date='2026-09-02', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='政策文件', topic='人工智能与技能培训', src='https://www.g20.utoronto.ca/2026/THE-AI-PROSPERITY-COMPACT.pdf', research=False),
    dict(filename='G20_2026_CLEAN_COOKING.pdf', zh='G20能源部长关于扩大清洁烹饪能源可及性的声明', en="G20 Energy Ministers' Statement on Advancing Clean Cooking Access", date='2026-09-16', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='部长声明', topic='能源可及与清洁烹饪', src='https://www.whitehouse.gov/wp-content/uploads/2026/09/1-G20-Energy-Ministers-Statement-on-Advancing-Clean-Cooking-Access.pdf', research=False),
    dict(filename='G20_2026_PERMITTING.pdf', zh='G20能源许可与监管效率部长声明', en='G20 Energy Abundance Ministerial Statement: Permitting and Regulatory Efficiency', date='2026-09-16', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='部长声明', topic='能源许可与监管效率', src='https://www.g20.utoronto.ca/2026/2-G20-EAWG-Permitting-and-Regulatory-Efficiency.pdf', research=False),
    dict(filename='G20_2026_WATER_REUSE.pdf', zh='G20水资源再利用倡议', en='G20 Water Reuse Initiative', date='2026-09-16', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='部长声明', topic='水资源韧性与再利用', src='https://www.whitehouse.gov/wp-content/uploads/2026/09/3-G20-EAWG-Water-Reuse-Initiative.pdf', research=False),
    dict(filename='G20_2026_CRITICAL_MINERALS.pdf', zh='G20关键矿产部长声明', en='G20 Energy Abundance Ministerial Statement: Critical Minerals', date='2026-09-16', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='部长声明', topic='关键矿产与供应链', src='https://www.whitehouse.gov/wp-content/uploads/2026/09/4-G20-EAWG-Critical-Minerals-Statement.pdf', research=False),
    dict(filename='G20_2026_TRADE_STATEMENT.pdf', zh='G20贸易部长会议主席声明', en='G20 Chair’s Statement: G20 Trade Ministerial', date='2026-10-02', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='主席声明', topic='贸易秩序与供应链', src='https://www.g20.utoronto.ca/2026/261002-G20-Chairs-Statement.pdf', research=False),
    dict(filename='G20_2026_FINANCE_STATEMENT.pdf', zh='G20财长和央行行长第二次会议主席声明', en='G20 Chair’s Statement: Second Meeting of G20 Finance Ministers and Central Bank Governors', date='2026-09-01', side='INTL', inst='G20／美国主席国', cat='G20与全球治理', kind='主席声明', topic='宏观经济与金融治理', src='https://g7g20-documents.org/fileadmin/G7G20_documents/2026/G20/USA/Finance%20Track/1%20Ministers%27%20Language/G20%20Chair%E2%80%99s%20Statement_20260901.pdf', research=False),
    dict(filename='CHINA_G20_XI_GROWTH.pdf', zh='习近平：构建合作伙伴关系，促进全球增长——在G20迈阿密峰会第一阶段会议上的讲话', en='Building a Cooperative Partnership to Promote Global Growth', date='2026-12-14', side='CN', inst='中国／国家主席习近平', authors='习近平', cat='G20与全球治理', kind='领导讲话', topic='全球增长与产业链供应链', src='https://www.fmprc.gov.cn/mfa_eng/xw/zyxw/202612/t20261215_12079917.html', research=False),
    dict(filename='CHINA_G20_XI_INNOVATION.pdf', zh='习近平：让创新造福全人类——在G20迈阿密峰会第三阶段会议上的讲话', en='Making Innovation Benefit All Humanity', date='2026-12-15', side='CN', inst='中国／国家主席习近平', authors='习近平', cat='G20与全球治理', kind='领导讲话', topic='科技创新与开放科学', src='https://www.fmprc.gov.cn/mfa_eng/xw/zyxw/202612/t20261216_12080706.html', research=False),
    dict(filename='T20_2026_US_COMMUNIQUE.pdf', zh='2026年二十国集团智库峰会公报', en='T20 U.S. Communiqué 2026', date='2026-12', side='INTL', inst='T20 U.S.／Stimson Center', cat='G20智库研究', kind='智库公报', topic='全球治理与2027年议程', src='https://ggin.stimson.org/wp-content/uploads/2026/12/2026-T20-U.S.-Communique.pdf', research=True),
    dict(filename='STIMSON_2026_AI_G20_UN.pdf', zh='让人工智能合作发挥作用：连接G20与联合国', en='Making AI Cooperation Work: Connecting the G20 and the UN', date='2026-10', side='INTL', inst='Stimson Center／Global Solutions Initiative', authors='Basu Chandola; Vidisha Mishra; Anirban Sarma; Mateo Rodriguez', cat='G20智库研究', kind='政策研究', topic='人工智能国际合作', src='https://ggin.stimson.org/wp-content/uploads/2026/10/Making-AI-Cooperation-Work.pdf', research=True),
    dict(filename='STIMSON_2026_G20_DEBT.pdf', zh='强化全球债务架构：G20在推进主权债务改革中的作用', en='Strengthening the Global Debt Architecture: The Role of the G20 in Advancing Sovereign Debt Reform', date='2026-10', side='INTL', inst='Stimson Center／Global Solutions Initiative', authors='Kathrin Berensmann; Richard H. Carey; C. Randall Henning; José Siaba Serrate; Rémy Alexandre Weber; Haihong Gao; Daouda Sembene', cat='G20智库研究', kind='政策研究', topic='主权债务改革', src='https://ggin.stimson.org/wp-content/uploads/2026/10/Strengthening-the-Global-Debt-Architecture-Policy-note.pdf', research=True),
    dict(filename='STIMSON_2026_G20_TRADE_ENV.pdf', zh='贸易相关环境措施与G20：互操作性、差异化和程序公平原则', en='Trade-Related Environmental Measures and the G20: Principles for Interoperability, Differentiation and Procedural Fairness', date='2026-10', side='INTL', inst='Stimson Center／Global Solutions Initiative', authors='Basile Chartier', cat='G20智库研究', kind='政策研究', topic='贸易与环境措施', src='https://ggin.stimson.org/wp-content/uploads/2026/10/Trade-Related-Environmental-measures-and-the-G20-policy-solutions-paper.pdf', research=True),
    dict(filename='C20_2026_SHADOW_STATEMENT.pdf', zh='民间社会关于G20人工智能行动的优先事项', en='Civil Society Priorities for G20 Action on Artificial Intelligence', date='2026-09-14', side='INTL', inst='Shadow C20 AI Governance Working Group', authors='Aapti Institute; Center for AI and Digital Policy; Data Privacy Brasil; Derechos Digitales; Global AI Youth Network; Paradigm Initiative', cat='G20智库研究', kind='民间社会政策声明', topic='人工智能治理与人权', src='https://www.derechosdigitales.org/wp-content/uploads/2026/09/For-Release-Shadow-C20-Preview-Statement-A4.pdf', research=True),
]


def load_const(filename, name):
    text = (REPO / filename).read_text(encoding='utf-8')
    match = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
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
    text = subprocess.check_output(['pdftotext', str(source), '-'], text=True, timeout=30)
    if pages < 1 or len(text.strip()) < 100:
        raise ValueError('Empty or unreadable PDF: ' + filename)
    return pages, round(source.stat().st_size / 1024), hashlib.sha256(source.read_bytes()).hexdigest()


def main():
    ORIGINALS.mkdir(exist_ok=True)
    lead, _, _ = load_const('leadership_data.js', 'LEAD')
    research, _, _ = load_const('longterm_data.js', 'LONGTERM')
    existing = {(d.get('src') or '').strip().lower() for d in lead + research}
    existing_titles = {(d.get('originalTitle') or '').strip().casefold() for d in lead + research}
    added = []
    for item in DOCS:
        if item['src'].lower() in existing or item['en'].casefold() in existing_titles:
            print('SKIP', item['filename'])
            continue
        pages, size, digest = verify(item['filename'])
        target = ORIGINALS / item['filename']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Conflicting target: ' + target.name)
        if not target.exists():
            shutil.copy2(SOURCE / item['filename'], target)
        entry = {
            'id': 'G20-2026-' + item['filename'].removesuffix('.pdf'),
            'title': item['zh'], 'originalTitle': item['en'], 'date': item['date'],
            'year': '2026', 'side': item['side'],
            'coll': '01' if item['research'] else '07',
            'collName': '中欧关系' if item['research'] else '领导讲话与最新政策',
            'cat': item['cat'], 'type': item['kind'], 'inst': item['inst'],
            'authors': item.get('authors', ''),
            'tags': ['G20', '2026年迈阿密峰会', item['topic'], item['kind']],
            'file': 'originals/' + item['filename'], 'fmt': 'pdf', 'sizeKB': size,
            'pages': pages, 'sha256': digest, 'src': item['src'],
            'external': False, 'hosted': False,
        }
        (research if item['research'] else lead).append(entry)
        existing.add(item['src'].lower())
        existing_titles.add(item['en'].casefold())
        added.append(entry)
    write_const('leadership_data.js', 'LEAD', lead)
    write_const('longterm_data.js', 'LONGTERM', research)
    print(json.dumps({'added': len(added), 'official_and_speeches': sum(not d['id'].startswith('G20-2026-T20') and not d['id'].startswith('G20-2026-STIMSON') and not d['id'].startswith('G20-2026-C20') for d in added), 'research': sum(d['coll'] == '01' for d in added)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
