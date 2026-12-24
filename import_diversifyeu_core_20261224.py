#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
SOURCE_DIR = Path('/tmp/cea-diversifyeu-core')
DOCS = [
    {
        'id': 'DIVERSIFYEU_COM_2026_1180',
        'title': '欧委会《DiversifyEU：加快欧洲供应韧性》正式通讯（COM(2026)1180）',
        'originalTitle': "Communication from the Commission — DiversifyEU: Accelerating Europe's Supply Resilience, COM(2026) 1180 final",
        'file': 'COM_2026_1180.pdf', 'kind': 'policy', 'marker': 'COM(2026) 1180 final',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026DC1180',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1181',
        'title': '《供应多元化工具条例提案》（COM(2026)1181，2026/0389(COD)）',
        'originalTitle': 'Proposal for a Regulation establishing a framework for reducing or preventing high-risk dependencies by accelerating the diversification of supplies of goods and services',
        'file': 'COM_2026_1181.pdf', 'kind': 'law', 'marker': '2026/0389 (COD)',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1181',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1181_ANNEX_I',
        'title': '《供应多元化工具条例提案》附件I（COM(2026)1181）',
        'originalTitle': 'Annex to the Proposal for a Regulation establishing a framework for reducing or preventing high-risk dependencies',
        'file': 'COM_2026_1181_ANNEX_I.pdf', 'kind': 'law', 'marker': 'ANNEX',
        'src': 'https://eur-lex.europa.eu/resource.html?uri=cellar:e9d0b34b-f3d8-11f1-a9c0-01aa75ed71a1.0001.02/DOC_2&format=PDF',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1182',
        'title': '《贸易防御工具修订条例提案》（COM(2026)1182，2026/0385(COD)）',
        'originalTitle': 'Proposal for a Regulation amending Regulations (EU) 2016/1036, (EU) 2016/1037 and (EU) No 182/2011',
        'file': 'COM_2026_1182.pdf', 'kind': 'law', 'marker': '2026/0385(COD)',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1182',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1183_READYEU',
        'title': '《ReadyEU快速执行与威慑工具条例提案》（COM(2026)1183，2026/0386(COD)）',
        'originalTitle': 'Proposal for a Regulation amending Regulation (EU) No 654/2014 concerning the exercise of the Union’s rights for the application and enforcement of international trade rules',
        'file': 'COM_2026_1183.pdf', 'kind': 'law', 'marker': '2026/0386(COD)',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1183',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1185',
        'title': '《机动车车辆型式认证条例修订提案》（COM(2026)1185，2026/0387(COD)）',
        'originalTitle': 'Proposal for a Regulation amending Regulation (EU) 2018/858 for the purposes of strengthening the security of motor vehicles',
        'file': 'COM_2026_1185.pdf', 'kind': 'law', 'marker': '2026/0387(COD)',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1185',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1185_ANNEXES_1_2',
        'title': '《机动车车辆型式认证条例修订提案》附件1—2（COM(2026)1185）',
        'originalTitle': 'Annexes 1 to 2 to the Proposal for a Regulation amending Regulation (EU) 2018/858',
        'file': 'COM_2026_1185_ANNEXES_1_2.pdf', 'kind': 'law', 'marker': 'ANNEXES 1 to 2',
        'src': 'https://eur-lex.europa.eu/resource.html?uri=cellar:2b24cefb-f3ec-11f1-a9c0-01aa75ed71a1.0001.02/DOC_2&format=PDF',
    },
    {
        'id': 'DIVERSIFYEU_COM_2026_1186',
        'title': '《商业秘密指令修订提案》（COM(2026)1186，2026/0388(COD)）',
        'originalTitle': 'Proposal for a Directive amending Directive (EU) 2016/943 on the protection of undisclosed know-how and business information',
        'file': 'COM_2026_1186.pdf', 'kind': 'law', 'marker': '2026/0388 (COD)',
        'src': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52026PC1186',
    },
    {
        'id': 'DIVERSIFYEU_FS_26_2782',
        'title': '欧委会情况说明书：DiversifyEU（FS/26/2782）',
        'originalTitle': 'Factsheet on DiversifyEU',
        'file': 'FS_26_2782_DIVERSIFYEU.pdf', 'kind': 'policy', 'marker': 'DiversifyEU',
        'src': 'https://ec.europa.eu/commission/presscorner/detail/en/FS_26_2782',
    },
    {
        'id': 'DIVERSIFYEU_FACTSHEET_READYEU',
        'title': '欧委会情况说明书：ReadyEU快速执行与威慑工具',
        'originalTitle': 'Factsheet: ReadyEU',
        'file': 'READYEU.html', 'kind': 'policy', 'marker': 'ReadyEU in practice',
        'src': 'https://policy.trade.ec.europa.eu/economic-security/factsheet-readyeu_en',
    },
    {
        'id': 'DIVERSIFYEU_FACTSHEET_INSTRUMENT',
        'title': '欧委会情况说明书：供应多元化工具',
        'originalTitle': 'Factsheet: Diversification Instrument',
        'file': 'DIVERSIFICATION_INSTRUMENT.html', 'kind': 'policy', 'marker': 'Diversification Instrument in practice',
        'src': 'https://policy.trade.ec.europa.eu/economic-security/factsheet-diversification-instrument_en',
    },
    {
        'id': 'DIVERSIFYEU_FACTSHEET_TRADE_DEFENCE',
        'title': '欧委会情况说明书：更快、更高效的贸易防御',
        'originalTitle': 'Factsheet: Faster and more efficient trade defence',
        'file': 'TRADE_DEFENCE.html', 'kind': 'policy', 'marker': 'two months earlier',
        'src': 'https://policy.trade.ec.europa.eu/economic-security/factsheet-faster-and-more-efficient-trade-defence_en',
    },
    {
        'id': 'DIVERSIFYEU_FACTSHEET_SINGLE_MARKET',
        'title': '欧委会情况说明书：单一市场提案',
        'originalTitle': 'Factsheet - Single Market',
        'file': 'SINGLE_MARKET.html', 'kind': 'policy', 'marker': 'Motor Vehicle Type-Approval Regulation',
        'src': 'https://single-market-economy.ec.europa.eu/factsheets/factsheet-diversification-and-readiness-package-single-market-proposal_en',
    },
]


def verify(path, marker):
    data = path.read_bytes()
    result = {
        'sizeKB': round(len(data) / 1024),
        'sha256': hashlib.sha256(data).hexdigest(),
    }
    if path.suffix == '.pdf':
        if not data.startswith(b'%PDF-'):
            raise ValueError('Invalid PDF: ' + str(path))
        info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45)
        pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
        text = subprocess.check_output(['pdftotext', str(path), '-'], text=True, timeout=60)
        if pages < 1 or marker.replace(' ', '') not in text.replace(' ', '') or len(text.strip()) < 200:
            raise ValueError('Unverifiable PDF: ' + str(path))
        result['pages'] = pages
        result['fmt'] = 'pdf'
    else:
        text = data.decode('utf-8')
        if marker not in text or len(text) < 10000 or 'Just a moment' in text:
            raise ValueError('Unverifiable HTML: ' + str(path))
        result['fmt'] = 'html'
    return result


def main():
    canonical = {
        'DIVERSIFYEU_COM_2026_1180': 'originals/LAW_2026-12-09_COM_1180.pdf',
        'DIVERSIFYEU_COM_2026_1181': 'originals/LAW_2026-12-09_COM_1181.pdf',
        'DIVERSIFYEU_COM_2026_1182': 'originals/LAW_2026-12-09_COM_1182.pdf',
        'DIVERSIFYEU_COM_2026_1183_READYEU': 'originals/LAW_2026-12-09_COM_1183.pdf',
        'DIVERSIFYEU_COM_2026_1185': 'originals/LAW_2026-12-09_COM_1185.pdf',
        'DIVERSIFYEU_COM_2026_1186': 'originals/LAW_2026-12-09_COM_1186.pdf',
    }
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    remainder = text[match.end():]
    start = match.end() + len(remainder) - len(remainder.lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    closing_bracket = start + end - 1
    old_count = len(library)
    library = [d for d in library if d.get('id') not in canonical]
    removed = old_count - len(library)
    if removed:
        payload = json.dumps(library, ensure_ascii=False, separators=(',', ':'))
        text = text[:start] + payload + text[start + end:]
        closing_bracket = start + len(payload) - 1
    existing_ids = {d.get('id') for d in library}
    existing_sources = {str(d.get('src') or '').rstrip('/').lower() for d in library}
    added = []
    for doc in DOCS:
        source = SOURCE_DIR / doc['file']
        metadata = verify(source, doc['marker'])
        if doc['id'] in canonical:
            original = REPO / canonical[doc['id']]
            if not original.is_file() or hashlib.sha256(original.read_bytes()).hexdigest() != metadata['sha256']:
                raise ValueError('Canonical original mismatch: ' + str(original))
            continue
        if doc['id'] in existing_ids or doc['src'].rstrip('/').lower() in existing_sources:
            continue
        target = REPO / 'originals' / doc['file']
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != metadata['sha256']:
            raise ValueError('Conflicting target: ' + str(target))
        if not target.exists():
            shutil.copy2(source, target)
        entry = {
            'id': doc['id'], 'title': doc['title'], 'originalTitle': doc['originalTitle'],
            'date': '2026-12-09', 'year': '2026', 'side': 'EU',
            'cat': 'DiversifyEU / 核心官方文件', 'topic': 'DiversifyEU',
            'type': '法律法规' if doc['kind'] == 'law' else '官方文件',
            'inst': '欧盟委员会', 'authors': '',
            'tags': ['DiversifyEU', '核心文件', '供应多元化'],
            'file': 'originals/' + doc['file'], 'src': doc['src'],
            'external': False, 'hosted': False,
            'region': '欧盟机构', 'jurisdiction': '欧盟',
            'legalType': '条例与指令' if doc['kind'] == 'law' else '官方政策与行政文件',
            'chinaRelated': False,
        }
        entry.update(metadata)
        entry.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(entry))))
        library.append(entry)
        added.append(entry)
        existing_ids.add(doc['id'])
        existing_sources.add(doc['src'].rstrip('/').lower())
    if added or removed:
        insertion = (',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n') if added else ''
        path.write_text(text[:closing_bracket] + insertion + text[closing_bracket:], encoding='utf-8')
    print(json.dumps({'added': len(added), 'duplicatesRemoved': removed, 'ids': [d['id'] for d in added]}, ensure_ascii=False, indent=2))

    legal_path = REPO / 'legal_data.js'
    legal_text = legal_path.read_text(encoding='utf-8')
    for number in [1180, 1181, 1182, 1183, 1185, 1186]:
        canonical_file = f'"file":"originals/LAW_2026-12-09_COM_{number}.pdf"'
        legal_text = legal_text.replace(f'"file":"LAW_2026-12-09_COM_{number}.pdf"', canonical_file)
        legal_text = legal_text.replace(f'"file":"originals/COM_2026_{number}.pdf"', canonical_file)
        if canonical_file not in legal_text:
            raise ValueError('Missing legal index path: COM ' + str(number))
    legal_text = legal_text.replace(
        '"themes":["产品合规与市场监管","DiversifyEU"]',
        '"themes":["产品合规与市场监管"]',
    )
    legal_path.write_text(legal_text, encoding='utf-8')

    era_path = REPO / 'era_data.js'
    era_text = era_path.read_text(encoding='utf-8')
    era_start = re.search(r'const\s+ERA\s*=\s*', era_text).end()
    era = json.JSONDecoder().raw_decode(era_text[era_start:].lstrip())[0]
    for item in era:
        match = re.fullmatch(r'LATEST-LAW-LAW_2026-12-09_COM_(1180|1181|1182|1183|1185|1186)', item.get('id', ''))
        if match:
            item['cat'] = 'DiversifyEU / 核心官方文件'
            item['tags'] = ['DiversifyEU', '核心文件', '供应多元化']
        elif item.get('id') == 'LATEST-LAW-LAW_2026-12-10_COM_1184':
            item['cat'] = '产品合规与市场监管'
            item['tags'] = ['产品合规与市场监管']
            item['topic'] = '产品合规与市场监管'
    era_path.write_text('const ERA=' + json.dumps(era, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')


if __name__ == '__main__':
    main()
