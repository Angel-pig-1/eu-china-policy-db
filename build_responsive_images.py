#!/usr/bin/env python3
import json
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parent
PHOTOS = REPO / 'assets' / 'photos'
NAMES = [
    'europa-building.webp',
    'eu-flags.webp',
    'european-parliament.webp',
    'research-library.webp',
    'eu-china-summit-2025.webp',
    'euuk-press-2026.webp',
    'about-eu-china-friendly.webp',
]


def main():
    manifest = {}
    for name in NAMES:
        path = PHOTOS / name
        with Image.open(path) as image:
            width, height = image.size
            variants = []
            for target_width in [640, 960]:
                if target_width >= width:
                    continue
                target = path.with_name(path.stem + '-' + str(target_width) + '.webp')
                target_height = round(height * target_width / width)
                resized = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
                resized.save(target, 'WEBP', quality=74, method=6)
                variants.append({'file': target.name, 'width': target_width, 'height': target_height, 'bytes': target.stat().st_size})
            manifest[name] = {'width': width, 'height': height, 'bytes': path.stat().st_size, 'variants': variants}
    (REPO / 'data' / 'image_variants.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({name: {'originalKB': round(data['bytes'] / 1024), 'variants': [(v['width'], round(v['bytes'] / 1024)) for v in data['variants']]} for name, data in manifest.items()}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
