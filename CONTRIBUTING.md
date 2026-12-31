# 정부·공공기관 배지 기여 가이드

[사용법](README.md) · [전체 색인](docs/index.md) · [변경 이력과 버전](CHANGELOG.md)

## 누락·오류 신고

[이슈](https://github.com/leejongyoung/korea-gov-badge/issues)에 기관명, ID 또는 기존 경로, 현재 표시와 기대 표시, 기관 공식 페이지 URL과 확인일을 적어 주세요. 조직 개편은 시행일과 이전 명칭도 필요합니다. 로고는 원본 배포 페이지, 이용 조건, 별도 허락 여부를 구분해 주세요. 허락을 받지 않은 원본이나 개인정보는 첨부하지 마세요.

## 수정 순서

1. [agencies.json](agencies.json)에서 비슷한 항목을 찾습니다. `id`는 소문자 영문·숫자·하이픈을 권장합니다. `name`은 URL이므로 동명 기관에는 지역을 붙입니다. `short_name`은 검색어, `en_short`는 오른쪽 표시, `type`은 분류, `en_name`은 영문 검색어입니다. 홈페이지를 모르면 상급 기관 주소를 추정해 넣지 마세요. 개편 전 URL과 이름은 `status: legacy`로 남기고 현재 항목을 별도로 추가합니다.
2. 지방 항목은 [행정구역 원본](docs/local-gov-catalog.json)과 `parent`를 대조합니다. 심벌 확인 전에는 [지방 대기 목록](docs/logo-pending.json) 또는 [공공기관 대기 목록](docs/public-logo-pending.json)에 근거를 남기세요. 명칭만 제공할 때는 `logo: null`과 `logo_status: pending_official_symbol`을 함께 지정합니다. 공공기관은 [수동 카탈로그](docs/public-enterprises.md)도 수정합니다.
3. [출처와 이용 조건](docs/logo-attribution.md) 및 [원본 기록](docs/logo-sources.json)에 권리자·출처·확인일·변환 내역·허락 범위를 기록합니다. 출처 기록은 `python3 scripts/audit_logo_sources.py`로 Wikimedia 원본과 해시를 대조할 수 있습니다. 원본 URL을 따라가 `original_sha256`과 대조하고 가용성을 갱신합니다. 요청 간 기본 대기 3초이며 네트워크에 접속하므로 일반 빌드에서는 실행하지 않습니다. `gov`는 정부상징 적용 기관에만 사용합니다. 개별 SVG는 `assets/logos/`에 두고 `viewBox`, 출처 설명, 여백과 최소 크기를 유지하세요. 스크립트·외부 리소스는 넣지 않습니다. [크기 예산](scripts/size-budget.json)을 넘기면 원본부터 검토합니다. 선택적으로 Node.js와 `npx`로 `python3 scripts/optimize_logos.py assets/logos/파일명.svg`를 실행할 수 있습니다. 첫 실행은 SVGO를 다운로드합니다.
4. 아래 순서로 생성하고 검사합니다. 일괄 생성은 원본에 없는 SVG를 정리하므로 개인용 배지는 `badges/` 밖에 보관하세요. 생성된 중앙·지방 문서와 색인, SVG를 직접 편집하지 마세요.

```sh
# 저장소 루트, Python 3.12 표준 라이브러리
python3 scripts/generate.py
python3 scripts/check_catalog.py
python3 scripts/catalog.py --write-index
```

## 웹 검색과 GitHub Pages

`web/`의 HTML·CSS·JavaScript와 일러스트를 수정합니다. 배지 데이터는 CLI와 같은 원본에서 읽으며 검색용 목록을 별도로 관리하지 않습니다. SVG를 생성한 뒤 다음 명령으로 확인합니다.

```sh
node --check web/app.js
python3 scripts/build_pages.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory _site
```

[로컬 페이지](http://127.0.0.1:8000/)에서 검색·분류·지역, 빈 결과 초기화, 색상·스타일 변경과 모바일 설정 창을 확인합니다. `main`은 로컬 빌드 파일을, 정식판은 GitHub 태그의 SVG를 표시하고 저장합니다. 각 버전에서 미리보기와 저장 파일을 비교하고 Markdown·HTML·URL 복사 및 새로고침 후 버전 복원을 확인하세요. 정식판 파일을 불러오지 못하면 이전 파일을 저장할 수 없어야 합니다. 자동 복사가 차단되면 선택된 코드를 직접 복사하세요.

저장소 관리자는 첫 게시 전에 **Settings → Pages → Build and deployment → Source → GitHub Actions**를 선택합니다. PR에서는 검증과 빌드만 합니다. `main`에 푸시하거나 **Actions → Verify badges → Run workflow**에서 `main`을 선택하면 검증 성공 후 `_site/`만 게시합니다. `_site/`는 커밋하지 않습니다.

### 정식판 목록 갱신

**배지 변동**은 선택한 두 버전의 ID별 차이만 집계합니다. 같은 ID의 검색·표시 정보나 `badges/<ID>/` 안의 SVG가 하나라도 다르면 변경 1건입니다. 한글 별칭이나 중간에 바뀌었다가 복원된 항목은 따로 세지 않습니다. ID 교체는 기존 ID 삭제와 새 ID 추가로 표시합니다.

웹의 **변경 사항**은 `main`의 `## 미출시`와 각 태그의 `CHANGELOG.md`에서 해당 버전 제목 아래의 `- ` 목록을 표시합니다. 정식판은 `## v1.3.0`처럼 제목을 쓰고 다음 문단 첫머리에 `YYYY-MM-DD` 날짜를 적으세요. 링크는 설명만 표시하므로 주요 변경 내용을 목록에 직접 적습니다.

GitHub Release를 정식으로 게시하거나 수정·공개 취소·삭제하면 `main`에서 **Verify badges**를 다시 실행합니다. 공개된 `vMAJOR.MINOR.PATCH`만 높은 버전순으로 표시하며 초안, 사전 출시판, Release 없는 태그는 제외합니다. 목록 조회에 실패하면 기존 사이트를 유지합니다. 방문자 브라우저는 GitHub API를 호출하지 않습니다.

검색에는 각 태그의 `agencies.json`과 `docs/logo-sources.json`을 사용합니다. 로컬·PR 미리보기는 `CHANGELOG.md`에 기록된 로컬 태그만 표시합니다. 태그가 없는 소스 압축 파일에서는 `main`만 표시합니다. 실제 게시 목록으로 빌드하려면 먼저 `git fetch --tags`로 태그를 받고 다음을 실행하세요. 공개 버전의 데이터가 누락되면 배포를 중단합니다.

```sh
releases=$(mktemp)
gh api --paginate --slurp 'repos/leejongyoung/korea-gov-badge/releases?per_page=100' > "$releases" &&
  PAGES_RELEASES="$releases" python3 scripts/build_pages.py
rm "$releases"
```

저장소의 `GITHUB_TOKEN`으로 만든 Release는 후속 이벤트가 발생하지 않을 수 있습니다. 이때는 **Verify badges → Run workflow → main**을 실행하세요.

## 테스트 작성

테스트는 `tests/`에 둡니다. 표준 라이브러리 `unittest`만 사용합니다. 파일 이름은 `test_*.py`, 클래스는 `unittest.TestCase`를 상속합니다. 외부 의존성이나 네트워크를 필요로 하지 않습니다.

빌드 스크립트를 테스트하려면 `sys.path`에 `scripts/`를 추가합니다.

```python
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
    import build_pages
```

데이터 변경을 목업하려면 `patch.object()`로 모듈 변수를 교체합니다. 임시 파일이 필요하면 `tempfile.TemporaryDirectory()`와 `addCleanup()`을 씁니다.

```python
with patch.object(build_pages, 'records', lambda tag=None: records[tag or 'main']):
    items, indexes = build_pages.search_catalog(versions)
```

CLI 동작을 검사하려면 `subprocess.run()`으로 스크립트를 실행하고 반환 코드와 출력을 확인합니다.

실행은 `python3 -m unittest discover -s tests -v` 또는 특정 파일 `python3 -m unittest tests.test_build_pages`로 합니다.

## 제출 전 검사

```sh
python3 scripts/catalog.py --check
python3 -m unittest discover -s tests -v
python3 scripts/generate.py --check
python3 scripts/check_catalog.py --check
```

ID와 한글 경로를 모두 열어 기본형·테두리형·작은 화면에서 글자 잘림과 심벌 왜곡을 확인하세요. SVG의 `role="img"`, `aria-label`, `title`과 삽입 문서의 대체 텍스트를 유지하고 색만으로 상태를 나타내지 마세요. PR에 원본과 생성물, 이전 URL 호환 여부, 출처·허락 상태, 실행한 검사 결과를 포함하고 사용자에게 보이는 변화는 [미출시 항목](CHANGELOG.md#미출시)에 적어 주세요. 자동 검사 통과가 상징 사용 허락을 대신하지 않습니다.
