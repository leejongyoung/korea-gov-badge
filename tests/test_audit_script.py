"""감사 스크립트의 출처 기록 일관성과 대조 동작 검증."""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "logo-sources.json"
SCRIPT = ROOT / "scripts" / "audit_logo_sources.py"

spec = importlib.util.spec_from_file_location("audit_logo_sources", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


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


class AuditBehaviorTests(unittest.TestCase):
    def run_audit(self, tmp, responses, original_hashes=None):
        original_hashes = original_hashes or {}
        sources = {"items": [
            {"id": "a", "original_sha256": original_hashes.get("a", "aa" * 32),
             "source_url": "https://upload.wikimedia.org/w/a.svg", "note": "원본 404"},
            {"id": "b", "original_sha256": original_hashes.get("b", "bb" * 32),
             "source_url": "https://upload.wikimedia.org/w/b.svg"},
            {"id": "c", "original_sha256": original_hashes.get("c", "cc" * 32),
             "source_url": "https://upload.wikimedia.org/w/c.svg"},
        ]}
        path = Path(tmp) / "logo-sources.json"
        path.write_text(json.dumps(sources))

        def fetch(url, timeout=20):
            response = responses[url.rsplit("/", 1)[-1]]
            if isinstance(response, Exception):
                raise response
            return response

        with mock.patch.object(audit, "SOURCES", path), \
             mock.patch.object(audit, "fetch", side_effect=fetch), \
             mock.patch.object(sys, "argv", ["audit_logo_sources.py", "--delay", "0"]), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            code = audit.main()
        return code, json.loads(path.read_text()), out.getvalue()

    def test_same_hash_clears_previous_failure_note(self):
        original = b"ok"
        with tempfile.TemporaryDirectory() as tmp:
            code, data, _ = self.run_audit(tmp, {
                "a.svg": original,
                "b.svg": urllib.error.HTTPError("u", 404, "x", {}, None),
                "c.svg": b"differ",
            }, original_hashes={"a": hashlib.sha256(original).hexdigest()})
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            self.assertNotIn("note", items["a"])
            self.assertEqual(items["b"]["note"], "원본 404")
            self.assertEqual(items["c"]["note"], "원본 해시 불일치")

    def test_http_error_is_classified_by_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, out = self.run_audit(tmp, {
                "a.svg": urllib.error.HTTPError("u", 404, "x", {}, None),
                "b.svg": urllib.error.HTTPError("u", 429, "x", {}, None),
                "c.svg": b"differ",
            })
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["a"]["note"], "원본 404")
            self.assertEqual(items["b"]["note"], "요청 실패 HTTP 429")
            self.assertEqual(items["c"]["note"], "원본 해시 불일치")

    def test_failure_appends_to_existing_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            sources = {"items": [
                {"id": "a", "original_sha256": hashlib.sha256(b"ok").hexdigest(),
                 "source_url": "https://upload.wikimedia.org/w/a.svg",
                 "note": "공식 사이트 헤더 로고."},
                {"id": "b", "original_sha256": "bb" * 32,
                 "source_url": "https://upload.wikimedia.org/w/b.svg"},
            ]}
            path = Path(tmp) / "logo-sources.json"
            path.write_text(json.dumps(sources))
            responses = {
                "a.svg": urllib.error.HTTPError("u", 404, "x", {}, None),
                "b.svg": urllib.error.URLError("연결 실패"),
            }

            def fetch(url, timeout=20):
                response = responses[url.rsplit("/", 1)[-1]]
                if isinstance(response, Exception):
                    raise response
                return response

            with mock.patch.object(audit, "SOURCES", path), \
                 mock.patch.object(audit, "fetch", side_effect=fetch), \
                 mock.patch.object(sys, "argv", ["audit_logo_sources.py", "--delay", "0"]), \
                 contextlib.redirect_stdout(io.StringIO()) as out:
                code = audit.main()
            items = {item["id"]: item for item in json.loads(path.read_text())["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["a"]["note"], "공식 사이트 헤더 로고. 원본 404")
            self.assertEqual(items["b"]["note"], "요청 실패")
            self.assertIn("동일 0건, 404 1건, 요청 실패 1건, 불일치 0건", out.getvalue())

    def test_offsite_sources_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            sources = {
                "items": [
                    {"id": "x", "original_sha256": "xx" * 32,
                     "source_url": "https://www.jincheon.go.kr/symbol.zip"},
                ]
            }
            path = Path(tmp) / "logo-sources.json"
            path.write_text(json.dumps(sources))
            def fetch(url, timeout=20):
                raise AssertionError("위키미디어가 아닌 URL은 요청하면 안 됨")
            with mock.patch.object(audit, "SOURCES", path), \
                 mock.patch.object(audit, "fetch", side_effect=fetch), \
                 mock.patch.object(sys, "argv", ["audit_logo_sources.py", "--delay", "0"]), \
                 contextlib.redirect_stdout(io.StringIO()):
                code = audit.main()
            data = json.loads(path.read_text())
            self.assertEqual(code, 0)
            self.assertNotIn("note", data["items"][0])

    def test_network_error_records_failure_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, data, out = self.run_audit(tmp, {
                "a.svg": urllib.error.URLError("연결 실패"),
                "b.svg": TimeoutError(),
                "c.svg": b"differ",
            })
            items = {item["id"]: item for item in data["items"]}
            self.assertEqual(code, 0)
            self.assertEqual(items["a"]["note"], "원본 404 요청 실패")
            self.assertEqual(items["b"]["note"], "요청 실패")
            self.assertIn("요청 실패 2건", out)


if __name__ == "__main__":
    unittest.main()
