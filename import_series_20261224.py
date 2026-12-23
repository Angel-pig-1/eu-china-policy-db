#!/usr/bin/env python3
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import taxonomy

REPO = Path(__file__).resolve().parent
SOURCE = Path('/tmp/cea-series-20261224')
DOCS = [
    ('ETNC_2015_MAPPING.pdf', 'ETNC 2015：欧洲—中国关系的自下而上观察', 'Mapping Europe-China Relations: A Bottom-Up Approach', '2015-11', '欧洲中国研究与年度系列', 'European Think-tank Network on China (ETNC)', 'Mikko Huotari; Miguel Otero-Iglesias; John Seaman; Alice Ekman', 'https://www.ui.se/globalassets/ui.se-eng/publications/other-publications/mapping-europe-china-relations.pdf'),
    ('ETNC_2016_SILK_ROADS.pdf', 'ETNC 2016：欧洲与中国的新丝绸之路', 'Europe and China’s New Silk Roads', '2016-12', '欧洲中国研究与年度系列', 'European Think-tank Network on China (ETNC)', 'Frans-Paul van der Putten; John Seaman; Mikko Huotari; Alice Ekman; Miguel Otero-Iglesias', 'https://www.ui.se/globalassets/ui.se-eng/research/etnc-report-2016.pdf'),
    ('ETNC_2020_COVID.pdf', 'ETNC 2020：新冠疫情与欧中关系国别分析', 'Covid-19 in Europe-China Relations: A Country-Level Analysis', '2020-04', '欧洲中国研究与年度系列', 'European Think-tank Network on China (ETNC)', 'John Seaman', 'https://www.ui.se/globalassets/ui.se-eng/research/asia/etnc-special-report_covid-19_-2020.pdf'),
    ('ETNC_2026_FORECAST.pdf', 'ETNC 2026：碎片化的欧洲——应对作为技术创新力量的中国', 'Fragmented Europe: Dealing with China as a Technology and Innovation Power', '2026', '欧洲中国研究与年度系列', 'European Think-tank Network on China (ETNC)', 'Bernhard Bartsch; Claus Wessling', 'https://www.ui.se/globalassets/ui.se-eng/publications/other-publications/mericsetnc_report_2026_web.pdf'),
    ('ECA_AR_2023.pdf', '欧洲审计院2023财年欧盟预算执行年度报告', 'Annual reports on the implementation of the EU budget for the 2023 financial year', '2024-10-15', '年度审计与欧盟预算', '欧洲审计院（ECA）', '', 'https://www.eca.europa.eu/ECAPublications/AR-2023/AR-2023_EN.pdf'),
    ('ECA_AR_2024.pdf', '欧洲审计院2024财年欧盟预算执行年度报告', 'Annual reports on the implementation of the EU budget for the 2024 financial year', '2025-07-10', '年度审计与欧盟预算', '欧洲审计院（ECA）', '', 'https://www.eca.europa.eu/ECAPublications/AR-2024/AR-2024_EN.pdf'),
    ('ECA_AR_2025.pdf', '欧洲审计院2025财年欧盟预算执行年度报告', 'Annual reports on the implementation of the EU budget for the 2025 financial year', '2026-07-09', '年度审计与欧盟预算', '欧洲审计院（ECA）', '', 'https://www.eca.europa.eu/ECAPublications/AR-2025/AR-2025_EN.pdf'),
]


def verify(path):
    if not path.is_file() or not path.read_bytes().startswith(b'%PDF-'):
        raise ValueError('Invalid PDF: ' + path.name)
    info = subprocess.check_output(['pdfinfo', str(path)], text=True, timeout=45)
    pages = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
    text = subprocess.check_output(['pdftotext', '-f', '1', '-l', str(min(3, pages)), str(path), '-'], text=True, timeout=45)
    if pages < 1 or len(text.strip()) < 40:
        raise ValueError('Unverifiable PDF: ' + path.name)
    return pages, round(path.stat().st_size / 1024), hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    path = REPO / 'library_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+LIB\s*=\s*', text)
    remainder = text[match.end():]
    start = match.end() + len(remainder) - len(remainder.lstrip())
    library, end = json.JSONDecoder().raw_decode(text[start:])
    closing_bracket = start + end - 1
    sources = {str(d.get('src') or '').lower() for d in library}
    ids = {d.get('id') for d in library}
    added = []
    for filename, zh, en, date, cat, inst, authors, src in DOCS:
        doc_id = 'SERIES-' + filename.removesuffix('.pdf')
        if src.lower() in sources or doc_id in ids:
            continue
        pages, size, digest = verify(SOURCE / filename)
        target = REPO / 'originals' / filename
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Conflicting target: ' + filename)
        if not target.exists():
            shutil.copy2(SOURCE / filename, target)
        item = {
            'id': doc_id, 'title': zh, 'originalTitle': en, 'date': date,
            'year': date[:4], 'side': 'INTL' if filename.startswith('ETNC') else 'EU',
            'cat': cat, 'topic': cat, 'type': '智库报告' if filename.startswith('ETNC') else '官方文件',
            'inst': inst, 'authors': authors,
            'tags': [cat, '年度报告', '连续出版物'], 'file': 'originals/' + filename,
            'fmt': 'pdf', 'sizeKB': size, 'pages': pages, 'sha256': digest,
            'src': src, 'external': False, 'hosted': False,
        }
        item.update(dict(zip(['coll', 'collName'], taxonomy.classify_genre(item))))
        library.append(item)
        added.append(item)
        ids.add(doc_id)
        sources.add(src.lower())
    if added:
        insertion = ',\n' + ',\n'.join(json.dumps(d, ensure_ascii=False) for d in added) + '\n'
        path.write_text(text[:closing_bracket] + insertion + text[closing_bracket:], encoding='utf-8')
    print(json.dumps({'added': len(added)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
