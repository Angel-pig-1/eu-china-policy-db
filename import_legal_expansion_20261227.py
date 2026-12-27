#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import taxonomy
from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
WIPO_ROOT = Path('/tmp/cea-wipo-full-catalog-7')
EXTRA_ROOT = Path('/tmp/cea-legal-thin-expansion')

SPECS = [
    {
        'id': 'LAW-BE-DATA-2018', 'title': '比利时《个人数据保护法》（2018年7月30日法）',
        'originalTitle': 'Act of 30 July 2018 on the Protection of Natural Persons with regard to the Processing of Personal Data',
        'date': '2018-07-30', 'versionYear': '2018', 'adoptedDate': '2018-07-30', 'country': '比利时', 'region': '欧盟成员国',
        'legalType': '数据与个人信息保护', 'file': 'BE_2018_DATA_PROTECTION.pdf', 'fmt': 'pdf',
        'src': 'https://www.dataprotectionauthority.be/publications/act-of-30-july-2018.pdf',
        'inst': '比利时数据保护局', 'provenanceType': '比利时数据保护局官方英文全文',
        'versionNote': '2018年官方公布英文文本；配套GDPR实施制度',
    },
    {
        'id': 'LAW-IT-DATA-2003-2022', 'title': '意大利《个人数据保护法典》（2003年第196号立法令，英文参考文本）',
        'originalTitle': 'Italian Personal Data Protection Code — Legislative Decree No. 196 of 30 June 2003',
        'date': '2003-06-30', 'versionYear': '2022', 'adoptedDate': '2003-06-30', 'country': '意大利', 'region': '欧盟成员国',
        'legalType': '数据与个人信息保护', 'file': 'IT_2003_DATA_PROTECTION_CODE.pdf', 'fmt': 'pdf',
        'src': 'https://registrodelleopposizioni.it/wp-content/uploads/2022/07/ITALIAN_PERSONAL_DATA_PROTECTION_CODE.pdf',
        'inst': '意大利个人数据保护制度 / Registro delle Opposizioni', 'provenanceType': '官方机构英文参考文本',
        'versionNote': '2022年发布英文参考文本；原始法为2003年第196号立法令，含后续GDPR适配修订',
        'profileUrl': 'https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2003-06-30;196',
    },
    {
        'id': 'LAW-IT-DATA-2018-101', 'title': '意大利第101号立法令：国家个人数据保护制度与GDPR衔接（2018年）',
        'originalTitle': 'Decreto Legislativo 10 agosto 2018, n. 101 — Disposizioni per l’adeguamento della normativa nazionale al regolamento (UE) 2016/679',
        'date': '2018-08-10', 'versionYear': '2018', 'adoptedDate': '2018-08-10', 'country': '意大利', 'region': '欧盟成员国',
        'legalType': '数据与个人信息保护', 'file': 'IT_2018_DATA_ADAPTATION_DECREE.html', 'fmt': 'html',
        'src': 'https://www.gazzettaufficiale.it/eli/id/2018/09/04/18G00129/sg',
        'inst': '意大利官方公报', 'provenanceType': 'Gazzetta Ufficiale原始公布全文',
        'versionNote': '2018年9月4日官方公报原始文本；修订2003年第196号个人数据保护法典',
    },
    {
        'id': 'LAW-MK-DATA-2005', 'title': '北马其顿《个人数据保护法》（2005年原始版本）',
        'originalTitle': 'Law on Personal Data Protection — Official Gazette No. 7/05',
        'date': '2005-01-25', 'versionYear': '2005', 'adoptedDate': '2005-01-25', 'country': '北马其顿', 'region': '非欧盟欧洲',
        'legalType': '数据与个人信息保护', 'file': 'MK_2005_DATA_PROTECTION.pdf', 'fmt': 'pdf',
        'src': 'https://rai-see.org/wp-content/uploads/2015/08/Law-on-Personal-Data-Protection.pdf',
        'inst': '北马其顿议会 / 官方公报', 'provenanceType': 'RAI法律全文镜像；官方公报7/05溯源',
        'versionNote': '2005年英文文本；后经2008、2015年修订并由2020年新法替代',
        'versionStatus': '历史版本', 'historyAvailable': True,
    },
    {
        'id': 'LAW-MK-DATA-2021-CONSOLIDATED', 'title': '北马其顿《个人数据保护法》（2021年合并文本）',
        'originalTitle': 'Закон за заштита на личните податоци — пречистен текст (42/20 и 294/21)',
        'date': '2021-12-28', 'versionYear': '2021', 'adoptedDate': '2020-02-24', 'country': '北马其顿', 'region': '非欧盟欧洲',
        'legalType': '数据与个人信息保护', 'file': 'MK_2021_DATA_PROTECTION_CONSOLIDATED.pdf', 'fmt': 'pdf',
        'src': 'https://sdsm.org.mk/wp-content/uploads/2022/03/%D0%B7%D0%B0%D0%BA%D0%BE%D0%BD-%D0%B7%D0%B0-%D0%B7%D0%B0%D1%88%D1%82%D0%B8%D1%82%D0%B0-%D0%BD%D0%B0-%D0%BB%D0%B8%D1%87%D0%BD%D0%B8%D1%82%D0%B5-%D0%BF%D0%BE%D0%B4%D0%B0%D1%82%D0%BE%D1%86%D0%B8.pdf',
        'inst': '北马其顿议会 / 官方公报', 'provenanceType': '合并文本镜像；官方公报42/20、294/21溯源',
        'versionNote': '含2020年第42号法及2021年第294号修正法的合并文本',
        'versionStatus': '合并文本', 'historyAvailable': True,
    },
    {
        'id': 'LAW-MT-DATA-CAP586', 'title': '马耳他《数据保护法》（第586章，官方合并文本）',
        'originalTitle': 'Data Protection Act — Cap. 586 of the Laws of Malta',
        'date': '2018-05-22', 'versionYear': '2023', 'adoptedDate': '2018-05-22', 'country': '马耳他', 'region': '欧盟成员国',
        'legalType': '数据与个人信息保护', 'file': 'MT_DATA_PROTECTION_ACT.pdf', 'fmt': 'pdf',
        'src': 'https://legislation.mt/eli/cap/586/eng/pdf',
        'inst': 'Legislation Malta', 'provenanceType': '马耳他国家法律门户官方合并文本',
        'versionNote': '国家法律门户英文合并文本；PDF含截至2023年的修订标记',
        'versionStatus': '修订或合并文本', 'historyAvailable': True,
    },
    {
        'id': 'LAW-PT-DATA-2019-58', 'title': '葡萄牙第58/2019号法律：GDPR国内实施法',
        'originalTitle': 'Lei n.º 58/2019, de 8 de agosto — Assegura a execução do Regulamento (UE) 2016/679',
        'date': '2019-08-08', 'versionYear': '2019', 'adoptedDate': '2019-08-08', 'country': '葡萄牙', 'region': '欧盟成员国',
        'legalType': '数据与个人信息保护', 'file': 'PT_2019_GDPR_IMPLEMENTATION.html', 'fmt': 'html',
        'src': 'https://diariodarepublica.pt/dr/detalhe/lei/58-2019-123815982',
        'inst': '葡萄牙共和国官方公报', 'provenanceType': 'Diário da República官方完整正文',
        'versionNote': '2019年8月8日官方完整正文；确保GDPR在葡萄牙国内法秩序中实施',
    },
]


MK_INVESTMENT_DOCS = [
    {'id': 'LAW-MK-INVEST-AGENCY-2010', 'title': '北马其顿《外国投资与出口促进署设立法》（2010年基础法）', 'originalTitle': 'Law on Establishment of the Agency for Foreign Investments and Export Promotion — Official Gazette 57/10', 'date': '2010', 'versionYear': '2010', 'file': 'MK_2010_INVESTMENT_AGENCY_LAW.pdf', 'versionNote': '2010年基础法；后续见2011、2014、2018年修正案；官方扫描版', 'versionStatus': '历史基础法'},
    {'id': 'LAW-MK-INVEST-AGENCY-2011', 'title': '北马其顿《外国投资与出口促进署设立法》2011年修正案', 'originalTitle': 'Law amending the Agency for Foreign Investments and Export Promotion Act — Official Gazette 36/11', 'date': '2011', 'versionYear': '2011', 'file': 'MK_2011_INVESTMENT_AGENCY_AMENDMENT.pdf', 'versionNote': '2011年修正案；官方扫描版', 'versionStatus': '历史修正文本'},
    {'id': 'LAW-MK-INVEST-AGENCY-2014', 'title': '北马其顿《外国投资与出口促进署设立法》2014年修正案', 'originalTitle': 'Law amending the Agency for Foreign Investments and Export Promotion Act — Official Gazette 41/14', 'date': '2014', 'versionYear': '2014', 'file': 'MK_2014_INVESTMENT_AGENCY_AMENDMENT.pdf', 'versionNote': '2014年修正案；官方扫描版', 'versionStatus': '历史修正文本'},
    {'id': 'LAW-MK-INVEST-AGENCY-2018', 'title': '北马其顿《外国投资与出口促进署设立法》2018年修正案', 'originalTitle': 'Law amending the Agency for Foreign Investments and Export Promotion Act — Official Gazette 64/18', 'date': '2018', 'versionYear': '2018', 'file': 'MK_2018_INVESTMENT_AGENCY_AMENDMENT.pdf', 'versionNote': '2018年修正案；官方扫描版', 'versionStatus': '修正文本'},
    {'id': 'LAW-MK-INVEST-FINANCIAL-2021', 'title': '北马其顿《投资财政支持法》（2021年合并文本）', 'originalTitle': 'Закон за финансиска поддршка на инвестиции — консолидиран текст 2021', 'date': '2021', 'versionYear': '2021', 'file': 'MK_2021_FINANCIAL_SUPPORT_INVESTMENTS_CONSOLIDATED.pdf', 'versionNote': '2021年官方投资促进机构发布的合并文本', 'versionStatus': '合并文本'},
]
_mk_page = Path('/tmp/cea-mk-invest-laws.html')
if _mk_page.exists():
    from urllib.parse import urljoin
    _mk_links = list(dict.fromkeys(__import__('html').unescape(u) for u in re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', _mk_page.read_text(), re.I)))[:5]
    for _doc, _link in zip(MK_INVESTMENT_DOCS, _mk_links):
        _doc.update({'country': '北马其顿', 'region': '非欧盟欧洲', 'legalType': '投资、竞争与贸易', 'fmt': 'pdf', 'inst': 'Invest North Macedonia', 'provenanceType': '北马其顿官方投资促进机构法律目录', 'historyAvailable': True, 'src': urljoin('https://investnorthmacedonia.gov.mk/documents/', _link)})
        SPECS.append(_doc)


def norm(value):
    return re.sub(r'[^\w]+', '', str(value or '').casefold())


def main():
    existing = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM'), ('leadership_data.js', 'LEAD'), ('country_data.js', 'COUNTRY_EXT')]:
        existing.extend(load_const(filename, name))
    ids = {d.get('id') for d in existing}
    sources = {str(d.get('src') or '').rstrip('/').lower() for d in existing if d.get('src')}
    titles = {(norm(d.get('originalTitle') or d.get('title')), str(d.get('date') or '')) for d in existing}
    hashes = {d.get('sha256') for d in existing if d.get('sha256')}
    candidates = []
    manifest = WIPO_ROOT / 'manifest.json'
    if manifest.exists():
        for item in json.loads(manifest.read_text())['items']:
            if item.get('status') == 'valid':
                candidates.append((item, WIPO_ROOT, True))
    for spec in SPECS:
        candidates.append((spec, EXTRA_ROOT, False))
    added = []
    for item, root, from_wipo in candidates:
        title_key = (norm(item.get('originalTitle') or item['title']), str(item.get('date') or ''))
        if item['id'] in ids or item['src'].rstrip('/').lower() in sources or title_key in titles:
            continue
        source = root / item['file']
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest in hashes:
            continue
        if item['fmt'] == 'pdf':
            if not data.startswith(b'%PDF-'):
                raise ValueError('Invalid PDF: ' + str(source))
            info = subprocess.check_output(['pdfinfo', str(source)], text=True)
            pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
            if pages < 1:
                raise ValueError('Empty PDF: ' + str(source))
        elif len(data) < 5000:
            raise ValueError('Incomplete HTML: ' + str(source))
        target = REPO / 'originals' / item['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        entry = dict(item)
        year = str(item.get('versionYear') or item.get('year') or str(item.get('date') or '')[:4])
        if not year:
            match_year = re.search(r'\b(?:18|19|20)\d{2}\b', str(item.get('originalTitle') or ''))
            year = match_year.group() if match_year else ''
        legal_type = item.get('legalType') or '知识产权'
        tags = [item['country'], legal_type, year, '法律版本', '官方溯源']
        if from_wipo:
            tags.extend([item.get('catalogSection') or 'WIPO国家完整目录', item.get('subjectMatter') or '知识产权'])
        entry.update({
            'date': item.get('date') or year, 'year': year, 'side': 'EU' if item['region'] == '欧盟成员国' else 'INTL',
            'cat': '国家法律 / ' + item['country'] + ' / ' + legal_type,
            'topic': '欧洲各国' + legal_type + '法律', 'type': '法律法规', 'authors': '',
            'tags': [x for x in tags if x], 'file': 'originals/' + item['file'], 'sizeKB': round(len(data) / 1024),
            'sha256': digest, 'external': False, 'hosted': False, 'jurisdiction': item['country'],
            'chinaRelated': False, 'provenance': item['src'], 'provenanceType': item.get('provenanceType') or 'WIPO Lex国家完整目录',
            'versionYear': year, 'versionNote': item.get('versionNote') or '版本信息见官方来源',
            'versionStatus': item.get('versionStatus') or '官方列示文本',
            'historyAvailable': bool(item.get('historyAvailable')) or from_wipo,
            'coll': '01', 'collName': taxonomy.GENRE_DEFS['01'],
        })
        if item['fmt'] == 'pdf':
            entry['pages'] = pages
        library_path = REPO / 'library_data.js'
        added.append(entry)
        ids.add(entry['id']); sources.add(entry['src'].rstrip('/').lower()); titles.add(title_key); hashes.add(digest)
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    start = match.end() + len(text[match.end():]) - len(text[match.end():].lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:start + end - 1] + insertion + text[start + end - 1:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'wipoCatalog': sum('-WIPO-' in d['id'] for d in added), 'countries': dict(Counter(d['country'] for d in added)), 'formats': dict(Counter(d['fmt'] for d in added))}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
