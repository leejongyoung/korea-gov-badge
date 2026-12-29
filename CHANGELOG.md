# 변경 이력

[사용법](README.md) · [기여·검사](CONTRIBUTING.md) · [공개된 태그](https://github.com/leejongyoung/korea-gov-badge/tags)

## 미출시

## v1.1.0

2026-12-29 · [웹에서 v1.1.0 배지 복사](https://leejongyoung.github.io/korea-gov-badge/?version=v1.1.0)

- Markdown·HTML·URL을 복사할 때 `main`(최신) 또는 정식판을 선택할 수 있습니다. 공유 주소에도 복사 버전이 유지됩니다.
- 정식판을 게시하면 복사 버전 목록이 자동으로 갱신됩니다. 초안과 사전 출시판은 표시하지 않습니다.

기존 `main`과 `v1.0.0` 배지 주소는 그대로 사용할 수 있습니다. 이번 버전으로 고정하려면 복사 버전에서 `v1.1.0`을 선택하세요.

## v1.0.0

2026-12-29 · 첫 정식판 · [배지 293개](docs/index.md) · [웹 검색](https://leejongyoung.github.io/korea-gov-badge/)

- GitHub Pages에서 분류·지역 검색, 스타일·색상 미리보기, 코드 복사 및 SVG 저장을 지원합니다.
- [행정부처 목록](https://www.korea.kr/etc/ministry.do)과 대조해 재정경제부·기획예산처·산업통상부·기후에너지환경부·성평등가족부·국가데이터처·지식재산처·방송미디어통신위원회를 추가했습니다. 옛 명칭과 URL은 유지합니다. `mogef`는 여성가족부, `mogef-current`는 성평등가족부입니다.
- 국무조정실·행정중심복합도시건설청·공소청·중대범죄수사청 홈페이지와 일부 군 약칭을 정정했습니다.
- 전체 색인과 검색, Markdown·HTML·URL 출력을 추가하고 기관별 제공 상태와 출처 안내를 정리했습니다.

이 버전으로 고정하려면 기존 주소의 `/main/badges/`를 `/v1.0.0/badges/`로 바꾸세요. [기관별 출처와 이용 조건](docs/logo-attribution.md)은 코드 라이선스와 별개입니다.

## 버전 정책

정식판은 `vMAJOR.MINOR.PATCH` 태그로 구분합니다. 공개 배지 경로 삭제·호환되지 않는 CLI 변경은 MAJOR, 배지·검색 기능 추가는 MINOR, 호환되는 표기·이미지·문서 수정은 PATCH입니다. 미출시는 공개 버전이 아닙니다.

릴리스 전 [검사](CONTRIBUTING.md#제출-전-검사)와 기존 URL 확인을 마치고 미출시 내용을 `## v숫자.숫자.숫자` 제목 아래로 옮겨 날짜와 이전 경로 안내를 적습니다. 승인한 커밋에만 동일한 태그를 붙입니다. CI는 `v`로 시작하는 태그 형식과 제목을 검사하며 자동 배포하지 않습니다. 공개한 태그는 옮기지 않고 수정판을 냅니다. 고정 사용 시 raw URL의 `main`을 존재하는 태그 또는 전체 커밋 SHA로 바꾸세요.
