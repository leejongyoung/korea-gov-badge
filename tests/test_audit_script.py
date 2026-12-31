"""감사 스크립트의 출처 기록 일관성 검증."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "logo-sources.json"
SCRIPT = ROOT / "scripts" / "audit_logo_sources.py"


class SourcesConsistencyTests(unittest.TestCase):
    def load_sources(self):
        return json.loads(SOURCES.read_text())

    def test_items_have_required_fields(self):
        required = {"id", "name", "license_as_listed", "original_sha256", "logo_sha256"}
        for item in self.load_sources()["items"]:
            missing = required - item.keys()
            self.assertFalse(missing, f"{item['id']} 누락 필드: {missing}")

    def test_ids_are_unique(self):
        ids = [item["id"] for item in self.load_sources()["items"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_sha256_fields_are_hex(self):
        for item in self.load_sources()["items"]:
            for key in ("original_sha256", "logo_sha256"):
                self.assertRegex(item[key], r"^[0-9a-f]{64}$", f"{item['id']} {key}")

    def test_script_parses(self):
        import ast
        ast.parse(SCRIPT.read_text())


if __name__ == "__main__":
    unittest.main()
