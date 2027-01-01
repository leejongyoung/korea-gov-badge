#!/usr/bin/env python3
"""Check badge catalogues offline; regenerate the central and local lists by default."""
import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'docs/local-gov-catalog.json'
DOCUMENT = ROOT / 'docs/local-gov.md'
CENTRAL_DOCUMENT = ROOT / 'docs/central-gov.md'
CENTRAL_TYPES = ('부', '처', '실', '청', '위원회', '원')
PUBLIC_TYPES = {'시장형공기업', '준시장형공기업', '준정부기관', '공공기관', '출연연구기관', '연구기관'}
MUNICIPAL_TYPES = {'시', '군', '자치구'}
LEGACY_METRO = '광역자치단체(통합 전)'
NAV = '[사용법](../README.md) · [전체 배지 색인](index.md)'
PARENTS = {
    'seoul': '서울특별시', 'busan': '부산광역시', 'daegu': '대구광역시',
    'incheon': '인천광역시', 'daejeon': '대전광역시', 'ulsan': '울산광역시',
    'sejong': '세종특별자치시', 'gyeonggi': '경기도', 'gangwon': '강원특별자치도',
    'chungbuk': '충청북도', 'chungnam': '충청남도', 'jeonbuk': '전북특별자치도',
    'gyeongbuk': '경상북도', 'gyeongnam': '경상남도', 'jeju': '제주특별자치도',
    'jeonnam-gwangju': '전남광주통합특별시',
}


def validate(catalog, agencies):
    problems = []
    known = PUBLIC_TYPES | MUNICIPAL_TYPES | set(CENTRAL_TYPES) | {'청 (폐지)', '광역자치단체', LEGACY_METRO}
    for agency in agencies:
        if agency['type'] not in known:
            problems.append(f"uncatalogued agency type: {agency['id']}")
        if agency['type'] in {LEGACY_METRO, '청 (폐지)'} and agency.get('status') != 'legacy':
            problems.append(f"missing legacy status: {agency['id']}")
    for field in ('id', 'name'):
        for value, count in Counter(a[field] for a in agencies).items():
            if count > 1:
                problems.append(f'duplicate agency {field}: {value}')
    rows = catalog['municipalities']
    ids = [r['id'] for r in rows]
    if len(ids) != len(set(ids)):
        problems.append('duplicate municipality id')
    types = Counter(r['type'] for r in rows)
    counts = dict(metropolitan=len(PARENTS), municipal=len(rows),
                  city=types['시'], county=types['군'], district=types['자치구'])
    if catalog['counts'] != counts or types != {'시': 75, '군': 82, '자치구': 71}:
        problems.append(f'local counts differ from dated reference: {counts}')
    if len({(r['parent'], r['name']) for r in rows}) != len(rows):
        problems.append('duplicate name within parent')
    amap = {a['id']: a for a in agencies}
    metros = {a['id'] for a in agencies if a['type'] == '광역자치단체'}
    if metros != set(PARENTS):
        problems.append('current metropolitan government set differs from 16-parent catalogue')
    for id_ in metros:
        agency = amap[id_]
        if agency['name'] != PARENTS.get(id_) or agency.get('status') == 'legacy':
            problems.append('metropolitan name/status mismatch: ' + id_)
        expected_logo = None if agency.get('logo_status') == 'pending_official_symbol' else id_
        if agency['logo'] != expected_logo:
            problems.append('metropolitan logo/status mismatch: ' + id_)
    for row in rows:
        if row['parent'] not in metros or not row['id'].startswith(row['parent'] + '-'):
            problems.append(f"invalid parent or slug prefix: {row['id']}")
        available = row['id'] in amap
        if row['badge_status'] != ('available' if available else 'pending_logo'):
            problems.append(f"stale badge status: {row['id']}")
        if not available:
            continue
        agency = amap[row['id']]
        names = (row['name'], f"{PARENTS.get(row['parent'])} {row['name']}")
        if (agency['name'] not in names or agency['short_name'] != row['name']
                or any(agency.get(k) != row[k] for k in ('parent', 'type', 'en_name', 'en_short'))
                or agency['logo'] != row['id'] or agency.get('status') == 'legacy'):
            problems.append(f"agency/catalogue mismatch: {row['id']}")
    catalog_ids = set(ids)
    for a in agencies:
        if a['type'] in MUNICIPAL_TYPES and a['id'] not in catalog_ids:
            problems.append(f"uncatalogued municipal badge: {a['id']}")
    if any(r['parent'] in {'sejong', 'jeju'} for r in rows):
        problems.append('Sejong/Jeju administrative subdivisions must not count as municipalities')
    for city in catalog['administrative_cities']:
        if city['id'] in amap or city['badge_status'] != 'pending_logo':
            problems.append(f"administrative city status mismatch: {city['id']}")
    for old in ('gwangju', 'jeonnam'):
        if amap.get(old, {}).get('type') != LEGACY_METRO or amap[old].get('replaced_by') != 'jeonnam-gwangju':
            problems.append(f'legacy compatibility metadata missing: {old}')
    return problems


def _review_complete(row):
    try:
        checked = row.get('checked_on', '')
        source = urlsplit(row.get('official_source') or row.get('commons_page', ''))
        note = row.get('note')
        return (date.fromisoformat(checked).isoformat() == checked
                and source.scheme in {'http', 'https'} and bool(source.hostname)
                and isinstance(note, str) and bool(note.strip()))
    except (ValueError, TypeError, AttributeError):
        return False


def validate_pending(catalog, pending):
    """Check backlog bookkeeping, not the legal correctness of source claims."""
    rows = pending['items']
    ids = [row['id'] for row in rows]
    problems = []
    if len(ids) != len(set(ids)):
        problems.append('duplicate pending logo id')
    expected = {row['id']: row['name'] for row in catalog['municipalities']
                if row['badge_status'] == 'pending_logo'}
    if set(ids) != expected.keys():
        problems.append('pending logo coverage differs from unimplemented municipalities')
    reviewed_reasons = {'restricted_use_terms', 'restricted_or_conflicting_use_terms',
                        'reuse_permission_unverified'}
    for row in rows:
        if expected.get(row['id']) != row['name'] or not row.get('reason'):
            problems.append(f"pending logo name/reason mismatch: {row['id']}")
        if ('checked_on' in row or row.get('reason') in reviewed_reasons) and not _review_complete(row):
            problems.append(f"review evidence incomplete: {row['id']}")
    return problems


def _preview(agency):
    return f"![{agency['name']}](../badges/{agency['id']}/flat.svg)"


def validate_public_previews(text, agencies, sources, pending):
    """Verify both sides of the manually curated table, including missing badges."""
    amap = {a['id']: a for a in agencies if a['type'] in PUBLIC_TYPES}
    smap = {s['id']: s for s in sources['items']}
    pmap = {p['id']: p for p in pending['items']}
    problems, seen = [], set()
    if len(smap) != len(sources['items']):
        problems.append('duplicate logo source id')
    if len(pmap) != len(pending['items']):
        problems.append('duplicate public pending id')
    if pmap.keys() & {a['id'] for a in agencies}:
        problems.append('public pending id already has a badge')
    for id_, row in pmap.items():
        if row.get('status') != 'pending_logo' or not row.get('reason'):
            problems.append('invalid public pending status/reason: ' + id_)
        if ('checked_on' in row or row.get('reason') != 'not_yet_verified') and not _review_complete(row):
            problems.append('public review evidence incomplete: ' + id_)

    summary = f'**{len(amap) + len(pmap)}곳 중 {len(amap)}곳 제공 · {len(pmap)}곳 로고 대기**'
    if summary not in text:
        problems.append('stale public catalogue counts: expected ' + summary)
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith(('| 기관명 |', '| :---')):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) != 5 or not re.fullmatch(r'`[a-z0-9-]+`', cells[2]):
            problems.append('invalid public catalogue row: ' + cells[0])
            continue
        id_ = cells[2][1:-1]
        if id_ in seen:
            problems.append('duplicate public catalogue id: ' + id_)
        seen.add(id_)
        agency = amap.get(id_)
        if agency is None:
            if (id_ not in pmap or cells[0] != f"**{pmap[id_]['name']}**"
                    or cells[3:] != ['로고 대기', '—'] or '../badges/' in line):
                problems.append('unimplemented public CI or pending identity mismatch: ' + id_)
            continue
        source = smap.get(id_, {})
        marker = (' [\\* 재배포 허락 미확인](logo-attribution.md)'
                  if source.get('permission_status') == 'not_verified' else '')
        if (agency['logo'] != id_ or source.get('name') != agency['name']
                or cells != [f"**{agency['name']}**", agency['en_name'], f'`{id_}`',
                             'CI 포함', _preview(agency) + marker]):
            problems.append('public CI identity/marker mismatch: ' + id_)
    missing = (amap.keys() | pmap.keys()) - seen
    if missing:
        problems.append('missing public catalogue ids: ' + ', '.join(sorted(missing)))
    return problems


def render_central(agencies):
    groups = {kind: [] for kind in (*CENTRAL_TYPES, '이전 명칭')}
    for agency in agencies:
        kind = agency['type']
        if kind in CENTRAL_TYPES or kind == '청 (폐지)':
            groups['이전 명칭' if agency.get('status') == 'legacy' else kind].append(agency)
    current = sum(len(groups[kind]) for kind in CENTRAL_TYPES)
    legacy = len(groups['이전 명칭'])
    lines = [
        '# 대한민국 중앙정부 배지 카탈로그', '',
        NAV + ' · [지방자치단체](local-gov.md) · [공기업·공공기관](public-enterprises.md)', '',
        f'**배지 {current + legacy}개**: 기본 목록 {current}개와 이전 명칭 {legacy}개입니다. '
        '정부 전체 조직도나 법정 기관 수가 아니라 [저장소 등록 정보](../agencies.json) 기준입니다.', '',
        '개편된 부·처·청·위원회의 한글 명칭은 [대한민국 정책브리핑 행정부처 바로가기](https://www.korea.kr/etc/ministry.do)'
        '에서 확인했습니다(2026-12-29). 영문 표기와 약칭은 저장소의 검색용 정보입니다. '
        '배지 주소에는 약칭이 아니라 **식별자**를 사용하세요. 예를 들어 국무조정실은 `opm`입니다.', '',
        '도안 열은 배지에 넣은 정부상징 또는 기관별 그림을 구분합니다. 기관의 승인이나 최신 디자인 규정 충족을 뜻하지 않습니다.', '',
        ' · '.join(f"[{kind}](#{kind.replace(' ', '-')})" for kind in groups), '',
    ]
    for kind, rows in groups.items():
        lines += [f'## {kind}', '']
        if kind == '이전 명칭':
            lines += ['기존 링크와 과거 자료용 배지입니다. 예를 들어 `mogef`는 여성가족부, '
                      '`mogef-current`는 성평등가족부입니다. 같은 영문 약칭을 사용해도 경로는 다릅니다.', '']
        lines += ['| 기관명 | 영문 표기 | 약칭 | 식별자 | 도안 | 배지 |',
                  '| :--- | :--- | :--- | :--- | :--- | :--- |']
        for row in sorted(rows, key=lambda r: r['name']):
            artwork = '정부상징' if row['logo'] == 'gov' else '개별 도안'
            lines.append(f"| **{row['name']}** | {row['en_name']} | {row['en_short']} | "
                         f"`{row['id']}` | {artwork} | {_preview(row)} |")
        lines.append('')
    return '\n'.join(lines)


def render(catalog, agencies):
    amap = {a['id']: a for a in agencies}
    rows = catalog['municipalities']
    groups = defaultdict(list)
    for row in rows:
        groups[row['parent']].append(row)
    supported = sum(r['badge_status'] == 'available' for r in rows)
    historical = [a for a in agencies if a['type'] == LEGACY_METRO]
    lines = [
        '# 대한민국 지방자치단체 배지 카탈로그', '',
        NAV + ' · [중앙정부](central-gov.md) · [공기업·공공기관](public-enterprises.md)', '',
        f"행정구역 기준일: **{catalog['effective_on']}** · 출처 확인일: **{catalog['verified_on']}**", '',
        f'**배지 {len(PARENTS) + supported + len(historical)}개**: 광역 {len(PARENTS)}곳, '
        f'기초 {len(rows)}곳 중 {supported}곳, 통합 전 광역 {len(historical)}곳입니다. '
        f'기초 {len(rows) - supported}곳은 로고 대기로 아직 배지가 없습니다.', '',
        '[광역자치단체](#광역자치단체) · [기초자치단체](#기초자치단체) · [통합 전 명칭](#통합-전-명칭) · [자료와 출처](#자료와-출처)', '',
        '## 광역자치단체', '',
        '광역명을 선택하면 기초자치단체 목록으로 이동합니다. 명칭만 제공하는 배지에는 다른 기관의 로고를 대신 넣지 않습니다.', '',
        '| 자치단체 | 식별자 | 제공 상태 | 배지 |', '| :--- | :--- | :--- | :--- |',
    ]
    for id_, name in PARENTS.items():
        agency = amap[id_]
        state = '명칭만 제공 · 심벌 확인 대기' if agency['logo'] is None else '로고 포함'
        label = f'[{name}](#{name})' if id_ in groups else name
        lines.append(f'| {label} | `{id_}` | {state} | {_preview(agency)} |')
    lines += ['', '## 기초자치단체', '',
              '시 75곳 · 군 82곳 · 자치구 70곳입니다. 세종특별자치시에는 별도 기초자치단체가 없으며 '
              '제주특별자치도의 제주시·서귀포시는 행정시로 이 집계에서 제외합니다. 두 행정시 배지도 제공하지 않습니다.', '',
              '인천은 제물포구·영종구·검단구·서해구를 반영했습니다. 옛 전남의 시·군과 광주의 자치구는 '
              '전남광주통합특별시에서 찾을 수 있습니다. 같은 이름의 자치단체는 상위 지역이 포함된 **식별자**로 구분하세요.', '']
    for parent, name in PARENTS.items():
        if parent not in groups:
            continue
        group = groups[parent]
        count = Counter(r['type'] for r in group)
        detail = ' · '.join(f'{k} {v}' for k, v in sorted(count.items()))
        lines += [f'### {name}', '', f'{len(group)}곳: {detail} · [다른 지역 찾기](#광역자치단체)', '',
                  '| 명칭 | 구분 | 식별자 | 제공 상태 | 배지 |', '| :--- | :--- | :--- | :--- | :--- |']
        for row in group:
            available = row['badge_status'] == 'available'
            badge = _preview(amap[row['id']]) if available else '—'
            state = '로고 포함' if available else '로고 대기'
            lines.append(f"| {row['name']} | {row['type']} | `{row['id']}` | {state} | {badge} |")
        lines.append('')
    lines += ['## 통합 전 명칭', '',
              '과거 자료와 기존 링크를 위한 배지입니다. 광역자치단체 집계에는 포함하지 않습니다.', '',
              '| 통합 전 명칭 | 기존 식별자 | 통합 후 식별자 | 이전 배지 |', '| :--- | :--- | :--- | :--- |']
    for agency in historical:
        lines.append(f"| {agency['name']} | `{agency['id']}` | `{agency['replaced_by']}` | {_preview(agency)} |")
    lines += ['', '## 자료와 출처', '',
              '- [기초자치단체 데이터와 기준일](local-gov-catalog.json) · [로고 대기 사유](logo-pending.json)',
              '- [시 로고 출처와 해시](city-logo-sources.json) · [추가 로고 출처와 해시](logo-sources.json)',
              '- [출처 표시와 이용 조건](logo-attribution.md). 로고 포함 여부와 최신 브랜드 지침 확인 여부는 다릅니다.', '',
              '2025년 말 행정안전부 목록에 2026년 7월 인천 개편과 전남·광주 통합을 반영했습니다. '
              '아래 출처의 설명은 위 출처 확인일 기준입니다.', '']
    for source in catalog['sources']:
        lines.append(f"- [{source['scope']}]({source['url']})")
    lines.append('')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    agencies = json.loads((ROOT / 'agencies.json').read_text(encoding='utf-8'))
    pending = json.loads((ROOT / 'docs/logo-pending.json').read_text(encoding='utf-8'))
    public_sources = json.loads((ROOT / 'docs/logo-sources.json').read_text(encoding='utf-8'))
    public_pending = json.loads((ROOT / 'docs/public-logo-pending.json').read_text(encoding='utf-8'))
    public_text = (ROOT / 'docs/public-enterprises.md').read_text(encoding='utf-8')
    problems = (validate(catalog, agencies) + validate_pending(catalog, pending)
                + validate_public_previews(public_text, agencies, public_sources, public_pending))
    if problems:
        for p in problems:
            print(p)
        return 1
    for path, content in ((CENTRAL_DOCUMENT, render_central(agencies)), (DOCUMENT, render(catalog, agencies))):
        if args.check:
            if not path.is_file() or path.read_text(encoding='utf-8') != content:
                problems.append(f'{path.name} is stale; run python3 scripts/check_catalog.py')
        else:
            path.write_text(content, encoding='utf-8')
    if problems:
        for problem in problems:
            print(problem)
        return 1
    if args.check:
        print(f'Verified central, local and public catalogues for {len(agencies)} badges')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
