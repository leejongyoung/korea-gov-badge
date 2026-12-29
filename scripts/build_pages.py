#!/usr/bin/env python3
"""Build a project-relative GitHub Pages site from the verified badge files."""

import json
import shutil

from catalog import DEFAULT, RAW_ROOT, entries
from check_catalog import CENTRAL_TYPES, PUBLIC_TYPES
from generate import COLOR_THEMES, OUTPUT, ROOT, STYLES

WEB = ROOT / 'web'
SITE = ROOT / '_site'
FEATURED = ['mois', 'msit', 'seoul', 'kasa', 'knpa', 'mcee', 'kist']


def records():
    sources = json.loads((ROOT / 'docs/logo-sources.json').read_text(encoding='utf-8'))
    pending = {s['id'] for s in sources['items'] if s.get('permission_status') == 'not_verified'}
    rows = list(entries())
    names = {r['id']: r['name'] for r, _, _ in rows}
    for r, kind, symbol in rows:
        if r.get('status') == 'legacy':
            group = '이전 명칭'
        elif r['type'] in CENTRAL_TYPES:
            group = '중앙기관'
        elif r['type'] in PUBLIC_TYPES:
            group = '공공기관'
        else:
            group = '지방자치단체'
        region = names.get(r.get('parent'), '')
        if r['type'].startswith('광역자치단체'):
            region = r['name']
        yield dict(id=r['id'], name=r['name'], short=r['short_name'], en=r['en_name'],
                   abbr=r['en_short'], kind=kind, symbol=symbol, group=group, region=region,
                   note='재배포 허락 미확인' if r['id'] in pending else '')


def build():
    items = list(records())
    colors = {key: theme['message_color'] for key, theme in COLOR_THEMES.items()}
    data = dict(items=items, featured=FEATURED, styles=STYLES, colors=colors,
                defaultColor=DEFAULT, rawRoot=RAW_ROOT)
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = (WEB / 'index.html').read_text(encoding='utf-8')
    if template.count('@@CATALOG@@') != 1:
        raise ValueError('missing or duplicate catalog slot')
    SITE.mkdir(exist_ok=True)
    for name in ('app.js', 'site.css', 'city.svg', 'icon.svg'):
        shutil.copyfile(WEB / name, SITE / name)
    # Include only canonical IDs and selectable variants, not every alias.
    filenames = [f'{style}{"" if color == DEFAULT else "-" + color}.svg'
                 for style in STYLES for color in colors]
    for item in items:
        destination = SITE / 'badges' / item['id']
        destination.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            shutil.copyfile(OUTPUT / item['id'] / filename, destination / filename)
    (SITE / 'index.html').write_text(template.replace('@@CATALOG@@', payload), encoding='utf-8')
    print(f'_site: {len(items)} entries, {len(items) * len(filenames)} previews')


if __name__ == '__main__':
    build()
