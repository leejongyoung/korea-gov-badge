import copy
import hashlib
import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_catalog', ROOT / 'scripts/check_catalog.py')
catalog_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog_check)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / 'docs/local-gov-catalog.json').read_text())
        self.agencies = json.loads((ROOT / 'agencies.json').read_text())

    def test_current_catalogue_and_document_match(self):
        self.assertEqual(catalog_check.validate(self.catalog, self.agencies), [])
        self.assertEqual(catalog_check.render(self.catalog, self.agencies), (ROOT / 'docs/local-gov.md').read_text())

    def test_each_badge_has_one_named_preview_and_legacy_is_separate(self):
        documents = [(ROOT / 'docs' / name).read_text() for name in
                     ('central-gov.md', 'local-gov.md', 'public-enterprises.md')]
        previews = re.findall(r'!\[([^]]+)\]\(\.\./badges/([^/]+)/flat\.svg\)', '\n'.join(documents))
        self.assertCountEqual(previews, [(a['name'], a['id']) for a in self.agencies])
        current, historical = documents[0].split('## 이전 명칭')
        for agency in self.agencies:
            if agency.get('status') == 'legacy' and agency['type'] != '광역자치단체(통합 전)':
                path = f"../badges/{agency['id']}/flat.svg"
                self.assertIn(path, historical)
                self.assertNotIn(path, current)

    def test_mismatched_local_name_or_logo_is_rejected(self):
        agency = next(a for a in self.agencies if a['type'] == '자치구')
        for key, value in (('name', '다른 지역 ' + agency['short_name']), ('logo', 'gov')):
            with self.subTest(field=key):
                original = agency[key]
                agency[key] = value
                problems = catalog_check.validate(self.catalog, self.agencies)
                self.assertIn('agency/catalogue mismatch: ' + agency['id'], problems)
                agency[key] = original

    def test_pending_symbol_cannot_be_replaced_with_an_old_logo(self):
        merged = next(a for a in self.agencies if a.get('logo_status') == 'pending_official_symbol')
        merged['logo'] = 'gwangju'
        self.assertIn('metropolitan logo/status mismatch: ' + merged['id'],
                      catalog_check.validate(self.catalog, self.agencies))

    def test_invalid_coverage_is_not_reported_as_implemented(self):
        # 미등록 자치구를 available로 표시하면 낡은 배지 상태로 잡혀야 한다
        self.catalog['municipalities'].append({
            'id': 'test-pending', 'name': '테스트', 'en_name': 'Test', 'en_short': 'TEST',
            'parent': 'ulsan', 'type': '자치구', 'badge_status': 'available'
        })
        problems = catalog_check.validate(self.catalog, self.agencies)
        self.assertTrue(any('stale badge status' in p for p in problems))

    def test_duplicate_or_wrong_parent_is_rejected(self):
        original = copy.deepcopy(self.catalog)
        self.catalog['municipalities'][1] = copy.deepcopy(self.catalog['municipalities'][0])
        self.assertTrue(any('duplicate municipality' in p for p in catalog_check.validate(self.catalog, self.agencies)))
        original['municipalities'][0]['parent'] = 'jeonnam'
        self.assertTrue(any('invalid parent' in p for p in catalog_check.validate(original, self.agencies)))

    def test_public_logo_backlog_matches_catalogue_not_supported_agencies(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        candidate_ids = set()
        for line in text.splitlines():
            if line.startswith('| **'):
                cells = line.strip('|').split('|')
                candidate_ids.update(re.findall('`([^`]+)`', cells[2]))
        pending = json.loads((ROOT / 'docs/public-logo-pending.json').read_text())['items']
        ids = [row['id'] for row in pending]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), candidate_ids - {a['id'] for a in self.agencies})
        for row in pending:
            if row.get('checked_on'):
                self.assertTrue(row.get('official_source') or row.get('commons_page'))

    def check_public(self, text):
        sources = json.loads((ROOT / 'docs/logo-sources.json').read_text())
        pending = json.loads((ROOT / 'docs/public-logo-pending.json').read_text())
        return catalog_check.validate_public_previews(text, self.agencies, sources, pending)

    def test_public_previews_use_their_own_ci_and_permission_marker(self):
        self.assertEqual(self.check_public((ROOT / 'docs/public-enterprises.md').read_text()), [])

    def test_missing_supported_public_badge_is_rejected(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        without_kepco = '\n'.join(line for line in text.splitlines() if '`kepco`' not in line)
        self.assertIn('missing public catalogue ids: kepco', self.check_public(without_kepco))

    def test_public_rows_cannot_swap_names_or_hide_a_pending_status(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        for original, replacement in (('**한국전력공사**', '**한국가스공사**'),
                                      ('**한국지역난방공사**', '**인천국제공항공사**'),
                                      ('| CI 포함 | ![한국전자통신연구원](../badges/etri/flat.svg)', '| CI 포함 |')):
            with self.subTest(original=original):
                self.assertTrue(self.check_public(text.replace(original, replacement, 1)))

    def test_wrong_ci_in_implemented_row_is_rejected(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        text = text.replace('![한국전자통신연구원](../badges/etri/flat.svg)',
                            '![한국생명공학연구원](../badges/kribb/flat.svg)', 1)
        self.assertTrue(any('identity/marker' in p for p in self.check_public(text)))

    def test_wrong_ci_or_duplicate_cell_in_available_row_is_rejected(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        wrong = text.replace('../badges/kepco/flat.svg', '../badges/bpa/flat.svg', 1)
        self.assertTrue(any('identity/marker' in p for p in self.check_public(wrong)))
        extra = text.replace('![한국전력공사](../badges/kepco/flat.svg)',
                             '![한국전력공사](../badges/kepco/flat.svg) | ![BPA](../badges/bpa/flat.svg)', 1)
        self.assertTrue(any('invalid public catalogue row' in p for p in self.check_public(extra)))

    def test_missing_permission_star_is_rejected(self):
        text = (ROOT / 'docs/public-enterprises.md').read_text()
        self.assertTrue(any('identity/marker' in p for p in self.check_public(
            text.replace(' [\\* 재배포 허락 미확인](logo-attribution.md)', '', 1))))

    def test_incheon_current_districts_and_jeju_exception(self):
        incheon = {r['name'] for r in self.catalog['municipalities'] if r['parent'] == 'incheon'}
        self.assertEqual(incheon, {'제물포구', '영종구', '검단구', '서해구', '미추홀구', '연수구', '남동구', '부평구', '계양구', '강화군', '옹진군'})
        self.assertEqual(len(self.catalog['administrative_cities']), 2)
        self.assertFalse(any(r['parent'] in {'jeju', 'sejong'} for r in self.catalog['municipalities']))

    def test_advertised_public_ci_is_wired_and_present_in_all_badges(self):
        spec = importlib.util.spec_from_file_location('audit_generator', ROOT / 'scripts/generate.py')
        generate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generate)
        logos = generate.load_logos()
        sources = {x['id']: x for x in json.loads((ROOT / 'docs/logo-sources.json').read_text())['items']}
        agencies = {a['id']: a for a in self.agencies}
        advertised = set(re.findall(r'\.\./badges/([^/]+)/flat\.svg', (ROOT / 'docs/public-enterprises.md').read_text()))
        self.assertTrue(advertised)
        for agency_id in sorted(advertised):
            with self.subTest(agency=agency_id):
                agency = agencies[agency_id]
                self.assertEqual(agency.get('logo'), agency_id)
                self.assertIn(agency_id, sources)
                content = logos[agency_id][4]
                self.assertTrue(content)
                for directory in (agency_id, agency['name']):
                    for style in generate.STYLES:
                        for suffix in ('', '-abbr', '-agency', '-navy', '-black', '-green', '-red', '-gray'):
                            path = ROOT / 'badges' / directory / f'{style}{suffix}.svg'
                            self.assertTrue(path.is_file(), str(path))
                            self.assertIn(content, path.read_text(), str(path))

    def test_new_logo_hashes_and_pending_coverage(self):
        sources = json.loads((ROOT / 'docs/logo-sources.json').read_text())
        for source in sources['items']:
            raw = (ROOT / 'assets/logos' / (source['id'] + '.svg')).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source['logo_sha256'])
            self.assertIn(source['license_as_listed'], {'Public domain', 'KOGL Type 1', 'Not established'})
            if source['license_as_listed'] == 'Not established':
                self.assertEqual(source['permission_status'], 'not_verified')
                self.assertFalse(source['reuse_permission_confirmed'])
                self.assertTrue(source['source_page'].startswith('https://'))
                self.assertTrue(source['policy_url'].startswith('https://'))
                self.assertTrue(source['restrictions'])
                self.assertIn('재배포 허락 미확인', raw.decode('utf-8'))
            if source['license_as_listed'] == 'KOGL Type 1':
                self.assertTrue(source['source_page'].startswith('https://'))
                self.assertIn('공공누리', raw.decode('utf-8'))
        pending = json.loads((ROOT / 'docs/logo-pending.json').read_text())
        # Every pending municipality must remain visible in the implementation backlog.
        entries = pending.get('items', pending.get('municipalities', []))
        self.assertEqual({r['id'] for r in entries}, {r['id'] for r in self.catalog['municipalities'] if r['badge_status'] == 'pending_logo'})


if __name__ == '__main__':
    unittest.main()
