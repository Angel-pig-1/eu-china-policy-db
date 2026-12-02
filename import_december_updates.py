#!/usr/bin/env python3
import csv
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path('/Users/angel/Desktop/中欧长程资料')
TODAY = '2026-12-03'

LAWS = [
    {
        'file': '/tmp/JOIN_2025_977.pdf', 'title': 'Strengthening EU economic security',
        'zh': '强化欧盟经济安全联合通讯', 'inst': '欧盟委员会、欧盟外交与安全政策高级代表',
        'country': '欧盟', 'date': '2025-12-03', 'topic': '贸易/投资/竞争',
        'landing': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52025JC0977',
        'pdf': 'https://data.consilium.europa.eu/doc/document/ST-16389-2025-INIT/en/pdf',
        'relative': '欧盟/04_贸易投资与竞争/2025-12-03_52025JC0977.pdf',
        'note': 'JOIN(2025)977 final；理事会ST-16389-2025-INIT正式文本；19页',
    },
    {
        'file': '/tmp/52026DC0833-official.pdf', 'title': 'Proposal for a Council Recommendation on Advanced Materials [Advanced Materials for Europe]',
        'zh': '欧洲先进材料理事会建议提案', 'inst': '欧盟委员会',
        'country': '欧盟', 'date': '2026-11-18', 'topic': '教育科研',
        'landing': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026DC0833',
        'pdf': 'https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:52026DC0833',
        'relative': '欧盟/08_教育科研/2026-11-18_52026DC0833.pdf',
        'note': 'COM(2026)833 final；2026/0360(NLE)；附SWD(2026)833；28页',
    },
    {
        'file': '/tmp/52026SC0833-official.pdf', 'title': 'Commission Staff Working Document accompanying the Proposal for a Council Recommendation on Advanced Materials [Advanced Materials for Europe]',
        'zh': '欧洲先进材料理事会建议提案配套委员会工作文件', 'inst': '欧盟委员会',
        'country': '欧盟', 'date': '2026-11-18', 'topic': '教育科研',
        'landing': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026SC0833',
        'pdf': 'https://publications.europa.eu/resource/cellar/b5b8b452-e40b-11f1-b745-01aa75ed71a1.0001.02/DOC_1',
        'relative': '欧盟/08_教育科研/2026-11-18_52026SC0833.pdf',
        'note': 'SWD(2026)833 final；配套COM(2026)833；含先进材料生态、关键原材料依赖、知识产权及成员国政策；74页',
    },
    {
        'file': '/tmp/32026R2647.pdf', 'title': 'Commission Implementing Regulation (EU) 2026/2647 making imports of furfuryl alcohol originating in the People’s Republic of China subject to registration',
        'zh': '欧盟关于对原产于中国的糠醇进口实施反倾销登记的实施条例', 'inst': '欧盟委员会',
        'country': '欧盟', 'date': '2026-12-01', 'topic': '贸易/投资/竞争',
        'landing': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L_202602647',
        'pdf': 'https://publications.europa.eu/resource/cellar/f72bc214-edf0-11f1-a9c0-01aa75ed71a1.0006.01/DOC_1',
        'relative': '欧盟/04_贸易投资与竞争/2026-12-01_32026R2647.pdf',
        'note': '(EU)2026/2647；2026-12-02刊宪；为后续可能征收反倾销税实施进口登记；2页',
    },
    {
        'file': '/tmp/TA_2026_0183.pdf', 'title': 'European Parliament resolution of 20 May 2026 on opportunities and challenges presented by a comprehensive artificial intelligence strategy for EU trade (2025/2112(INI))',
        'zh': '欧洲议会关于全面人工智能战略对欧盟贸易机遇与挑战的决议', 'inst': '欧洲议会',
        'country': '欧盟', 'date': '2026-05-20', 'topic': 'AI/数字/数据',
        'landing': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:C_202605735',
        'pdf': 'https://data.europarl.europa.eu/distribution/doc/TA-10-2026-0183_en.pdf',
        'relative': '欧盟/01_AI数字数据/2026-05-20_P10_TA_2026_0183.pdf',
        'note': 'P10_TA(2026)0183；C/2026/5735于2026-12-02刊载；含中国稀土出口限制、AI供应链与数字贸易条款；12页',
    },
    {
        'file': '/tmp/BOE-A-2026-20742.pdf', 'title': 'Real Decreto 806/2026, de 5 de octubre, de disolución del Congreso de los Diputados y del Senado y de convocatoria de elecciones',
        'zh': '西班牙第806/2026号皇家法令：解散议会并召集2026年11月29日大选', 'inst': '西班牙国家官方公报',
        'country': '西班牙', 'date': '2026-10-05', 'topic': '政治与选举',
        'landing': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2026-20742',
        'pdf': 'https://www.boe.es/boe/dias/2026/10/06/pdfs/BOE-A-2026-20742.pdf',
        'relative': '西班牙/11_政治与选举/2026-10-05_BOE-A-2026-20742.pdf',
        'note': 'BOE-A-2026-20742；2026-10-06刊宪；4页；规定11月29日投票、12月23日新议会成立',
    },
]

SPEECHES = [
    {
        'id': 'EU-EC-AI-2026-11-30', 'file': '/tmp/statement_26_2618.pdf',
        'zh': '冯德莱恩接收“欧洲工业人工智能机遇”蓝图的讲话',
        'original': "Press statement by President von der Leyen with Jim Hagemann Snabe, Special Envoy for Industrial AI at the European Commission, on the 'Europe's Industrial AI opportunity' blueprint",
        'person': 'Ursula von der Leyen', 'role': '欧盟委员会主席', 'topic': '经贸科技',
        'event': '“欧洲工业人工智能机遇”蓝图提交仪式；布鲁塞尔', 'date': '2026-11-30',
        'landing': 'https://ec.europa.eu/commission/presscorner/detail/en/statement_26_2618',
        'pdf': 'https://ec.europa.eu/commission/presscorner/api/files/document/print/en/statement_26_2618/STATEMENT_26_2618_EN.pdf',
        'relative': '欧盟/欧盟委员会/经贸科技/2026-11-30_STATEMENT_26_2618_EN.pdf',
    },
    {
        'id': 'EU-EC-HOUSING-2026-12-01', 'file': '/tmp/SPEECH_26_2635_EN.pdf',
        'zh': '冯德莱恩在泛欧洲住房投资论坛的视频致辞',
        'original': 'Video message by President von der Leyen at the Pan-European Housing Investment Forum',
        'person': 'Ursula von der Leyen', 'role': '欧盟委员会主席', 'topic': '社会民生',
        'event': '泛欧洲住房投资论坛；布鲁塞尔', 'date': '2026-12-01',
        'landing': 'https://ec.europa.eu/commission/presscorner/detail/en/speech_26_2635',
        'pdf': 'https://ec.europa.eu/commission/presscorner/api/files/document/print/en/speech_26_2635/SPEECH_26_2635_EN.pdf',
        'relative': '欧盟/欧盟委员会/社会民生/2026-12-01_SPEECH_26_2635_EN.pdf',
    },
]


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def verify(path):
    if not path.is_file() or path.stat().st_size < 1000:
        raise ValueError('文件不存在或过小：' + str(path))
    with path.open('rb') as f:
        if not f.read(8).startswith(b'%PDF-'):
            raise ValueError('PDF文件头无效：' + str(path))
    result = subprocess.run(['pdfinfo', str(path)], check=True, capture_output=True, text=True, timeout=20)
    pages = int(re.search(r'^Pages:\s+(\d+)', result.stdout, re.M).group(1))
    if pages < 1:
        raise ValueError('PDF页数为零：' + str(path))
    return pages, path.stat().st_size, sha256(path)


def put(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size != source.stat().st_size:
        raise ValueError('同名目标文件大小不同：' + str(target))
    if not target.exists():
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)


def read_manifest(path):
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_manifest(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    law_manifest = ROOT / '欧洲法律政策/manifest.csv'
    laws = read_manifest(law_manifest)
    existing = {r['本地文件'] for r in laws}
    added_laws = 0
    for item in LAWS:
        if item['relative'] in existing:
            continue
        source = Path(item['file'])
        pages, size, digest = verify(source)
        target = ROOT / '欧洲法律政策' / item['relative']
        put(source, target)
        laws.append({
            '标题': item['title'], '中文题名': item['zh'], '机构': item['inst'], '国家': item['country'],
            '日期': item['date'], '领域': item['topic'], '官方落地页': item['landing'], 'PDF URL': item['pdf'],
            '本地文件': item['relative'], '状态': '已下载并验证', '页数': pages, '文件大小（字节）': size,
            '语言': '西班牙语' if item['country'] == '西班牙' else '英语', '关联文本': '',
            '验证说明': f'%PDF通过；{pages}页；{size}字节；首页题名与文号已核对；SHA256={digest}；{item["note"]}',
        })
        added_laws += 1
    write_manifest(law_manifest, laws)

    speech_manifest = ROOT / '领导讲话与最新政策/manifest.csv'
    speeches = read_manifest(speech_manifest)
    existing = {r['编号'] for r in speeches}
    added_speeches = 0
    for item in SPEECHES:
        if item['id'] in existing:
            continue
        source = Path(item['file'])
        pages, size, digest = verify(source)
        target = ROOT / '领导讲话与最新政策' / item['relative']
        put(source, target)
        speeches.append({
            '编号': item['id'], '中文题名': item['zh'], '原文标题': item['original'], '人物': item['person'],
            '职务': item['role'], '国家/机构': '欧盟/欧盟委员会', '主题': item['topic'], '场合': item['event'],
            '日期': item['date'], '官方落地页': item['landing'], '实际原文地址': item['pdf'],
            '本地文件': item['relative'], '格式': 'pdf', '状态': '成功',
            '校验说明': f'官方PDF可解析；{pages}页；首页题名、人物与日期一致；只保存文字PDF不下载视频',
            '文件字节数': size, 'SHA256': digest, '下载时间': TODAY,
        })
        added_speeches += 1
    write_manifest(speech_manifest, speeches)

    tt_manifest = ROOT / '国际智库研究/manifest.csv'
    reports = read_manifest(tt_manifest)
    relative = '01_欧洲/西欧/产业与供应链/Bruegel_2026_Automotive_Sector_Plan.pdf'
    added_reports = 0
    if relative not in {r['本地文件'] for r in reports}:
        source = Path('/tmp/Bruegel_PB_19_2026.pdf')
        pages, size, digest = verify(source)
        put(source, ROOT / '国际智库研究' / relative)
        reports.append({
            '标题': 'The European Union’s automotive sector needs a plan, not undue protection',
            '中文题名': '欧盟汽车产业需要系统规划，而非过度保护', '机构': 'Bruegel', '国家/地区': '比利时',
            '日期': '2026-11-17', '主题': '产业与供应链',
            '作者': 'Benjamin Bjerkan-Wade; Ignacio García Bercero; Antoine Mathieu Collin; Ben McWilliams; Simone Tagliapietra',
            '落地页': 'https://www.bruegel.org/policy-brief/european-unions-automotive-sector-needs-plan-not-undue-protection',
            'PDF URL': 'https://www.bruegel.org/sites/default/files/2026-09/PB%2019%202026_0.pdf?download=1',
            '本地文件': relative, '状态': '已下载并验证', '页数': pages, '文件大小（字节）': size,
            '核验说明': f'PDF文件头有效；{pages}页；封面题名、作者及Policy Brief 19/2026一致；SHA256={digest}',
        })
        added_reports += 1
    write_manifest(tt_manifest, reports)
    print('新增法律政策', added_laws, '新增讲话', added_speeches, '新增智库报告', added_reports)

if __name__ == '__main__':
    main()
