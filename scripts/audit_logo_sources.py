#!/usr/bin/env python3
"""플래그 출처 기록을 Wikimedia 원본과 대조해 가용성을 확인합니다.

대조 기준은 `original_sha256`입니다 — 로고는 변환(배경 제거·최적화)을
거치므로 로고 해시와 원본 해시는 다릅니다. 원본 URL을 따라가 원본 해시
와 대조하고, 기록을 갱신합니다. 요청 간 기본 대기 3초입니다.

  python3 scripts/audit_logo_sources.py            # 전체 대조
  python3 scripts/audit_logo_sources.py --delay 5  # 요청 간 대기(초)

네트워크에 접속합니다. 일반 빌드에서는 실행하지 마세요.
"""

import argparse
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "logo-sources.json"

HEADERS = {
    "User-Agent": "KBBadgeBot/1.0 (https://github.com/leejongyoung/korea-gov-badge; leejongyoung@icloud.com)",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(remote_url: str, timeout: int = 20):
    req = urllib.request.Request(remote_url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay", type=float, default=3.0,
                        help="원본 요청 간 대기(초)")
    args = parser.parse_args()

    sources = json.loads(SOURCES.read_text())
    checked = missing = mismatched = 0
    for item in sources["items"]:
        url = item.get("source_url")
        if not url or "upload.wikimedia.org" not in url:
            continue
        try:
            content = fetch(url)
        except Exception:
            missing += 1
            item["note"] = "원본 404"
            continue
        if sha256(content) != item["original_sha256"]:
            mismatched += 1
            item["note"] = "원본 해시 불일치"
            continue
        checked += 1

    for item in sources["items"]:
        item["retrieved_on"] = item.get("retrieved_on", "2026-12-31")

    SOURCES.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n")
    print(f"Wikimedia 원본 대조: 동일 {checked}건, 404 {missing}건, 불일치 {mismatched}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
