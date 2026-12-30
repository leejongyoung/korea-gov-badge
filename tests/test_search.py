import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unicodedata import normalize

ROOT = Path(__file__).resolve().parents[1]


def search(*args, root=ROOT):
    return subprocess.run([sys.executable, str(root / 'scripts/catalog.py'), *args],
                          text=True, capture_output=True)


class SearchTests(unittest.TestCase):
    def test_parent_region_disambiguates_same_short_name(self):
        result = search(normalize('NFD', '서울 강서구'), '--color', 'blue', '--format', 'markdown')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), '![강서구 GANGSEO](https://raw.githubusercontent.com/'
                         'leejongyoung/korea-gov-badge/main/badges/seoul-gangseo/flat.svg)')

    def test_current_and_legacy_and_text_only(self):
        rows = search('MoGeF').stdout.splitlines()
        self.assertTrue(any('성평등가족부' in row and '옛 명칭' not in row for row in rows))
        self.assertTrue(any('여성가족부' in row and '옛 명칭' in row for row in rows))
        self.assertIn('명칭만', search('전남광주통합특별시', '광역자치단체').stdout)

    def test_shortcode_and_html(self):
        result = search('행안부', '--style', 'flat-square', '--color', 'navy', '--format', 'html')
        self.assertIn('/mois/flat-square-navy.svg" alt="행정안전부 MOIS"', result.stdout)

    def test_json_format_prints_machine_readable_row(self):
        result = search('mois', '--format', 'json', '--style', 'outline', '--color', 'navy')
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual(row['id'], 'mois')
        self.assertEqual(row['name'], '행정안전부')
        self.assertEqual(row['url'], 'https://raw.githubusercontent.com/leejongyoung/'
                         'korea-gov-badge/main/badges/mois/outline-navy.svg')
        first = json.loads(search('--format', 'json').stdout.splitlines()[0])
        self.assertEqual(first['id'], 'bai')
        self.assertEqual(first['name'], '감사원')
        self.assertEqual(len(search('--format', 'json').stdout.splitlines()), 293)

    def test_metadata_flags_list_colors_and_styles(self):
        colors = search('--list-colors').stdout.splitlines()
        self.assertEqual(colors[0], 'blue\t#134f8c')
        self.assertEqual(len(colors), 6)
        styles = search('--list-styles').stdout.splitlines()
        self.assertEqual(styles, ['flat', 'flat-square', 'plastic', 'for-the-badge', 'outline'])

    def test_no_match_is_not_successful_empty_output(self):
        result = search('no-such-id-999', '--format', 'url')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('검색 결과', result.stderr)

    def test_alias_collision_rejected_before_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'scripts').mkdir()
            for script in ('catalog.py', 'generate.py'):
                shutil.copy(ROOT / 'scripts' / script, root / 'scripts')
            records = json.loads((ROOT / 'agencies.json').read_text(encoding='utf-8'))
            records[0]['name'] = records[1]['id'].upper()
            (root / 'agencies.json').write_text(json.dumps(records), encoding='utf-8')
            result = search('--write-index', root=root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('duplicate badge path', result.stderr)
