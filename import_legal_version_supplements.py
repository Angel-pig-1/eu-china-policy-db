#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from build_archive_summary import load_const

REPO = Path(__file__).resolve().parent
ROOT = Path('/tmp/cea-legal-version-supplements')

SPECS = [
    {
        'id': 'LAW-FR-DATA-1978-ORIGINAL',
        'title': '法国《信息、文件与自由法》（1978年原始公报）',
        'originalTitle': "Loi n° 78-17 du 6 janvier 1978 relative à l'informatique, aux fichiers et aux libertés — Journal officiel",
        'date': '1978-01-06', 'versionYear': '1978', 'adoptedDate': '1978-01-06',
        'country': '法国', 'legalType': '数据与个人信息保护', 'region': '欧盟成员国',
        'file': 'FR_1978_DATA_PROTECTION_ORIGINAL.pdf', 'fmt': 'pdf',
        'src': 'https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000886460',
        'mirrorUrl': 'https://www.cigref.fr/archives/histoire-cigref/wp-content/uploads/2011/06/JO-1978.pdf',
        'inst': '法国政府公报 / Légifrance', 'provenanceType': 'Légifrance原始公报溯源',
        'versionNote': '1978年原始公布文本；后续版本见2019年WIPO记录及CNIL现行合并文本',
        'versionStatus': '历史原始文本', 'historyAvailable': True,
    },
    {
        'id': 'LAW-FR-DATA-1978-CURRENT',
        'title': '法国《信息、文件与自由法》（现行合并文本）',
        'originalTitle': "Loi n° 78-17 du 6 janvier 1978 relative à l'informatique, aux fichiers et aux libertés — version consolidée",
        'date': '2026-12-27', 'versionYear': '2026', 'adoptedDate': '1978-01-06',
        'country': '法国', 'legalType': '数据与个人信息保护', 'region': '欧盟成员国',
        'file': 'FR_1978_DATA_PROTECTION_CURRENT.html', 'fmt': 'html',
        'src': 'https://www.cnil.fr/fr/la-loi-informatique-et-libertes',
        'inst': '法国国家信息与自由委员会（CNIL）', 'provenanceType': 'CNIL官方现行文本',
        'versionNote': 'CNIL发布的现行完整正文；与1978年原始公报及Légifrance版本记录互证',
        'versionStatus': '现行合并文本', 'historyAvailable': True,
        'profileUrl': 'https://www.legifrance.gouv.fr/loda/id/JORFTEXT000000886460',
    },
    {
        'id': 'LAW-XK-INVEST-2006',
        'title': '科索沃《外国投资法》（2006年第02/L-33号）',
        'originalTitle': 'Law No. 02/L-33 on Foreign Investment',
        'date': '2006-07-06', 'versionYear': '2006', 'adoptedDate': '2006-07-06',
        'country': '科索沃', 'legalType': '投资与外资审查', 'region': '非欧盟欧洲',
        'file': 'XK_2006_FOREIGN_INVESTMENT.pdf', 'fmt': 'pdf',
        'src': 'https://gzk.rks-gov.net/ActDetail.aspx?ActID=2425&langid=2',
        'mirrorUrl': 'https://www.italaw.com/sites/default/files/laws/italaw12011.pdf',
        'inst': '科索沃议会 / 官方公报', 'provenanceType': '科索沃官方公报溯源 / UNCTAD文本镜像',
        'versionNote': '历史版本；经2014年第04/L-220号法废止并替代',
        'versionStatus': '已废止', 'historyAvailable': True, 'replacedBy': 'LAW-XK-INVEST-2014',
    },
    {
        'id': 'LAW-XK-INVEST-2014',
        'title': '科索沃《外国投资法》（2014年第04/L-220号）',
        'originalTitle': 'Law No. 04/L-220 on Foreign Investment',
        'date': '2014-01-09', 'versionYear': '2014', 'adoptedDate': '2013-12-12',
        'country': '科索沃', 'legalType': '投资与外资审查', 'region': '非欧盟欧洲',
        'file': 'XK_2014_FOREIGN_INVESTMENT.pdf', 'fmt': 'pdf',
        'src': 'https://gzk.rks-gov.net/ActDetail.aspx?ActID=8982&langid=2',
        'mirrorUrl': 'https://www.italaw.com/sites/default/files/laws/italaw7116.pdf',
        'inst': '科索沃议会 / 官方公报', 'provenanceType': '科索沃官方公报溯源 / UNCTAD全文镜像',
        'versionNote': '替代2006年第02/L-33号法；经2024年第08/L-209号可持续投资法废止',
        'versionStatus': '已废止', 'historyAvailable': True,
        'replaces': 'LAW-XK-INVEST-2006', 'replacedBy': 'LAW-XK-INVEST-2024',
    },
    {
        'id': 'LAW-XK-INVEST-2024',
        'title': '科索沃《可持续投资法》（2024年第08/L-209号）',
        'originalTitle': 'Law No. 08/L-209 on Sustainable Investments',
        'date': '2024-08-22', 'versionYear': '2024', 'adoptedDate': '2023-10-19',
        'country': '科索沃', 'legalType': '投资与外资审查', 'region': '非欧盟欧洲',
        'file': 'XK_2024_SUSTAINABLE_INVESTMENTS.html', 'fmt': 'html',
        'src': 'https://gzk.rks-gov.net/ActDetail.aspx?ActID=96277&langid=2',
        'mirrorUrl': 'https://investmentpolicy.unctad.org/investment-laws/laws/543/kosovo-law-no-08-l-209-on-sustainable-investments',
        'inst': '科索沃议会 / 官方公报', 'provenanceType': '科索沃官方公报溯源 / UNCTAD完整文本',
        'versionNote': '2024年9月生效；第53条明确废止2014年外国投资法及战略投资法',
        'versionStatus': '现行文本', 'historyAvailable': True, 'replaces': 'LAW-XK-INVEST-2014',
    },
    {
        'id': 'LAW-XK-DATA-2019',
        'title': '科索沃《个人数据保护法》（2019年第06/L-082号）',
        'originalTitle': 'Law No. 06/L-082 on Protection of Personal Data',
        'date': '2019-02-25', 'versionYear': '2019', 'adoptedDate': '2019-01-30',
        'country': '科索沃', 'legalType': '数据与个人信息保护', 'region': '非欧盟欧洲',
        'file': 'XK_2019_PERSONAL_DATA.pdf', 'fmt': 'pdf',
        'src': 'https://gzk.rks-gov.net/ActDetail.aspx?ActID=18616&langid=2',
        'mirrorUrl': 'https://www.dataguidance.com/sites/default/files/law_no._06_l_-082_on_protection_of_personal_data_0.pdf',
        'inst': '科索沃议会 / 官方公报', 'provenanceType': '科索沃官方公报溯源 / 完整英文文本镜像',
        'versionNote': '第110条明确废止2010年第03/L-172号个人数据保护法',
        'versionStatus': '官方公布文本', 'historyAvailable': True,
    },
]


def main():
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    start = match.end()
    library, end = json.JSONDecoder().raw_decode(text[start:].lstrip())
    start += len(text[start:]) - len(text[start:].lstrip())
    existing = []
    for filename, name in [('library_data.js', 'LIB'), ('era_data.js', 'ERA'), ('longterm_data.js', 'LONGTERM')]:
        existing.extend(load_const(filename, name))
    ids = {d.get('id') for d in existing}
    hashes = {d.get('sha256') for d in existing if d.get('sha256')}
    added = []
    for spec in SPECS:
        if spec['id'] in ids:
            continue
        source = ROOT / spec['file']
        data = source.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        if sha256 in hashes:
            continue
        if spec['fmt'] == 'pdf':
            if not data.startswith(b'%PDF-'):
                raise ValueError('Invalid PDF: ' + str(source))
            info = subprocess.check_output(['pdfinfo', str(source)], text=True)
            pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
            if pages < 1:
                raise ValueError('Empty PDF: ' + str(source))
        elif len(data) < 10000 or spec['originalTitle'].split('—')[0].strip()[:20] not in source.read_text(encoding='utf-8', errors='ignore'):
            raise ValueError('Incomplete HTML: ' + str(source))
        target = REPO / 'originals' / spec['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != sha256:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        item = dict(spec)
        item.update({
            'year': spec['versionYear'], 'side': 'EU' if spec['region'] == '欧盟成员国' else 'INTL',
            'cat': '国家法律 / ' + spec['country'] + ' / ' + spec['legalType'],
            'topic': '欧洲各国' + spec['legalType'] + '法律', 'type': '法律法规',
            'authors': '', 'tags': [spec['country'], spec['legalType'], spec['versionYear'], '法律版本', '官方溯源'],
            'file': 'originals/' + spec['file'], 'sizeKB': round(len(data) / 1024),
            'sha256': sha256, 'external': False, 'hosted': False,
            'jurisdiction': spec['country'], 'chinaRelated': False,
            'provenance': spec['src'], 'coll': '01', 'collName': '法律法规与条约',
        })
        if spec['fmt'] == 'pdf':
            item['pages'] = pages
        item.pop('mirrorUrl', None)
        library.append(item)
        added.append(item)
        ids.add(item['id'])
        hashes.add(sha256)
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:start + end - 1] + insertion + text[start + end - 1:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'ids': [d['id'] for d in added]}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
