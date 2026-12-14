# 검증 기준 — bakerydemo를 Wagtail 8.1 · Django 6 · Python 3.12로 올리기

- 검증 기준 = 올리기 전후에 바뀌면 안 되는 기능과, 「됐다」고 보는 조건, 고칠 파일의 범위를 적은 문서다.
- 목표와 요청: `notes/request.md` · 규칙: `CLAUDE.md` · 문제 기록: `notes/problems.md` · 차이 근거: `notes/gap.md` · 확인한 결과: `notes/keep.md`
- 테스트가 「맞다」고 볼 값은 **2022년 원본이 실제로 낸 출력**이다(`tests/expected/`). 업무 규칙으로 계산한 값이 아니고, 올린 판이 지금 내는 값을 베낀 것도 아니다.
- 표의 `제안`은 이 문서를 쓰면서 Claude가 정한 부분이다. 내가 읽고 바꾼다.

## 목표

| 항목 | 올리기 전 (원본) | 올린 뒤 |
|---|---|---|
| Wagtail | 2.16 | 8.1 |
| Django | 4.0 | 6 |
| Python | 3.10 | 3.12 |

- 목표 판으로 **한 번에** 올린다. 중간 판을 거치지 않는다(CLAUDE.md 「공통 규칙」).
- 유저가 쓰는 화면과 외부 연동 API는 그대로다.

## 유지할 기능

한 줄 = 「유저가 하는 일 → 보이는 결과」다. 요청(`notes/request.md`)의 여덟 줄이 모두 들어 있다.

| 번호 | 요청의 줄 | 유저가 하는 일 → 보이는 결과 | 원본 출력(기대값) |
|---|---|---|---|
| K1 | 메뉴 | 홈과 위 메뉴를 누른다 → 모든 화면이 열린다 | `tests/expected/` — 아직 없음 |
| K2 | 메뉴 | 좁은 화면에서 ☰ 단추를 누른다 → 메뉴가 열린다 | `tests/expected/` — 아직 없음 (사람 눈 확인) |
| K3 | 블로그 | 블로그 목록을 연다 → 글이 기존 순서대로 나온다 | `tests/expected/` — 아직 없음 |
| K4 | 블로그 | 태그를 누른다 → 그 태그의 글만 남는다 | `tests/expected/` — 아직 없음 |
| K5 | 빵 | 빵 화면을 연다 → 빵마다 원산지와 종류가 보인다 | `tests/expected/` — 아직 없음 |
| K6 | 매장 | 매장 화면을 연다 → 영업시간과 영업 상태 문구가 보인다 | `tests/expected/` — 아직 없음 |
| K7 | 검색 | 검색한다 → 맞는 글 · 빵 · 매장이 나온다 | `tests/expected/` — 아직 없음 |
| K8 | 문의 | 문의를 보낸다 → 감사 화면이 뜬다 | `tests/expected/` — 아직 없음 |
| K9 | 외부 연동 API | `/api/v2/pages/`를 부른다 → 항목 이름과 값이 그대로다 | `tests/expected/` — 아직 없음 |
| K10 | 데이터 | 올린 뒤 DB를 연다 → 페이지와 이미지가 그대로다 | `tests/expected/` — 아직 없음 |

- 줄마다 지금까지 확인한 결과와 근거는 `notes/keep.md` · `notes/gap.md` 2절에 있다.
- 원본이 낸 출력을 떠 둔 기록은 `notes/baseline/`에 있다(원본 커밋을 Wagtail 2.16으로 띄워 받은 것). 이것을 기대값으로 삼을지는 내가 정한다.

## 완료 기준

「됐다」는 아래 명령의 출력으로만 확인한다. 말로 하는 보고는 근거가 되지 않는다. 명령은 CLAUDE.md 「실행 환경」의 앱 Python으로 한 줄에 하나씩 돌린다.

| # | 확인 | 명령 | 통과 조건 |
|---|---|---|---|
| C1 | 앱이 뜬다 | `.\.venv\Scripts\python.exe manage.py check` | 오류 없음 (`WAGTAILADMIN_BASE_URL` 경고는 허용) |
| C2 | 마이그레이션이 빠지지 않았다 | `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | `No changes detected` |
| C3 | 유지할 기능이 원본과 같다 | `.\.venv\Scripts\python.exe manage.py test` | `Ran N tests` 에서 **N ≥ 1**, 모두 OK, 실패 0. K1 · K3~K10마다 테스트가 하나 이상(제안) |
| C4 | 판이 목표와 같다 | `uv pip list --python .venv\Scripts\python.exe` | Django 6.x · wagtail 8.1.x, `.venv\Scripts\python.exe --version`이 3.12.x |
| C5 | 사람 눈으로만 볼 것 | 내가 화면에서 | K2(☰ 단추), K7에서 `bread` 검색의 Bagel 차이를 내가 받아들이거나 고치기로 정함 |

- 테스트가 0개이면 `manage.py test`는 오류 없이 끝나지만(`NO TESTS RAN`) **완료가 아니다**. C3의 N이 1 이상이어야 한다.
- 테스트가 실패하면 테스트와 기대값은 그대로 두고 멈춘다(CLAUDE.md). 완료 기준을 바꿔서 통과시키지 않는다.
- 운영 배포 경로(P1 Dockerfile · P9 · P10)는 내가 올리기로 고른 문제만 완료 기준에 넣는다(제안).

## 변경 범위

### 고칠 파일 (`notes/problems.md`의 문제를 올리기로 고른 만큼)

| 구분 | 파일 | 문제 |
|---|---|---|
| 설치 · 판 | `requirements/base.txt` · `runtime.txt` (묻고 고친다) | P1 · P2 |
| 설정 · 주소 | `bakerydemo/settings/base.py` · `bakerydemo/urls.py` | P3 · P4 · P5 |
| 모델 · 블록 | `bakerydemo/base/blocks.py` · `base/models.py` · `blog/models.py` · `breads/models.py` · `locations/models.py` | P5 · P6 |
| 관리자 · 태그 | `bakerydemo/base/wagtail_hooks.py` · `base/templatetags/navigation_tags.py` · `base/management/commands/load_initial_data.py` | P4 · P5 |
| 검색 | `bakerydemo/search/views.py` | P7 |
| 마이그레이션 | 기존 8개(`base` 0001 · 0002, `blog` 0001 · 0003, `breads` 0001 · 0003, `locations` 0001 · 0003)의 import 줄만 · 새로 만든 `base/0007` · `blog/0004` | P5 · P8 |
| 아이콘 | `bakerydemo/templates/includes/head.html` · `bakerydemo/base/templatetags/fontawesome_tags.py`(새) · `bakerydemo/static/wagtailfontawesome/`(새) | P3 |
| 운영(고르면) | `requirements/production.txt` · `bakerydemo/settings/production.py` · `Dockerfile` · `.travis.yml` | P1 · P9 · P10 |

### 고치지 않을 파일

| 파일 | 이유 |
|---|---|
| `tests/expected/**` | 기대값. CLAUDE.md 「폴더」 — 고치지 않는다 |
| `notes/baseline/**` | 2022년 원본이 낸 출력과 DB 사본의 기록(제안) |
| `bakerydemo/api.py` | 외부 연동 API의 항목 이름 · 값이 그대로여야 한다. 이번에 바꿀 이유가 없다 |
| `bakerydemo/base/fixtures/**` | 원본 시드 데이터와 이미지 |
| `bakerydemo/templates/**` (`includes/head.html` 제외) · `bakerydemo/static/**` (`wagtailfontawesome/` 제외) | 화면이 그대로여야 한다 |
| `bakerydemodb` | 실제 DB. 직접 편집하지 않는다. 올리는 일은 `migrate`로만 하고, 먼저 복사본으로 확인한다(제안) |
| `.venv-legacy/` | 원본 판(Wagtail 2.16) 실행 환경. 원본 출력을 다시 받을 때 쓴다 |
| `.claude/` | 묻고 고친다(CLAUDE.md 「폴더」) |

## 하지 말 것

- 테스트 · 기대값 · 이 문서의 「완료 기준」을 테스트를 통과시키려고 고치지 않는다.
- 커밋 · 태그 · push는 내가 한다.
