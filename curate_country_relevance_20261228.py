#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
REMOVE = {
    'EU32-2026-DE-W7208777642', 'EU32-2026-IE-W7252742959',
    'EU32-2026-HU-W7252818471', 'EU32-2026-SI-W7252856877',
    'EU32-2026-CY-W7252848522', 'EU32-2026-DE-W7252686424',
    'EU32-2026-FI-W7252717662', 'EU32-2026-DK-W7252920977',
    'EU32-2026-IE-W4414464598', 'EU32-2026-EE-W4411730185',
    'EU32-2026-DE-W7252842907', 'EU32-2026-FR-W7252857843',
    'EU32-2026-IT-W7214068025', 'EU32-2026-SE-W7221171948',
    'EU32-2026-LT-W7252713883', 'EU32-2026-FR-W7252879605',
    'EU32-2026-IT-W7252836537', 'EU32-2026-BE-W7135097758',
    'EU32-2026-GR-W7252673428', 'EU32-2026-LU-W7250385871',
    'EU32-2026-NO-W7252671782', 'EU32-2026-FR-W7252904080',
    'EU32-2026-NL-W7252917766', 'EU32-2026-LU-W7247573950',
    'EU32-2026-SK-W7252749567', 'EU32-2026-IT-W7252430027',
    'EU32-2026-NO-W7252581782', 'EU32-2026-NL-W7252978581',
    'EU32-2026-SE-W7239393735', 'EU32-2026-FI-W7171752620',
    'EU32-2026-GR-W7242428355', 'EU32-2026-NL-W7126015585',
    'EU32-2026-SK-W7252862026', 'EU32-2026-ES-W7242618133',
    'EU32-2026-PL-W7252885081', 'EU32-2026-EE-W7171633511',
    'EU32-2026-DE-W7248777762', 'EU32-2026-IT-W7253051230',
    'EU32-2026-PT-W7235421770',
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    path = REPO / 'country_data.js'
    text = path.read_text(encoding='utf-8')
    match = re.search(r'const\s+COUNTRY_EXT\s*=\s*', text)
    items, end = json.JSONDecoder().raw_decode(text[match.end():])
    found = {item['id'] for item in items if item.get('id') in REMOVE}
    if found != REMOVE:
        raise RuntimeError('Missing country curation IDs: ' + ', '.join(sorted(REMOVE - found)))
    kept = [item for item in items if item.get('id') not in REMOVE]
    print(f'COUNTRY_CURATION remove={len(found)} keep={len(kept)} apply={args.apply}')
    if args.apply:
        path.write_text(text[:match.end()] + json.dumps(kept, ensure_ascii=False, separators=(',', ':')) + text[end:], encoding='utf-8')


if __name__ == '__main__':
    main()
