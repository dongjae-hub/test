# 전후 비교 보고 — 완료 조건에 왔는지 (2026-12-14)

확인만 했다. 앱 코드 · 테스트 · 기대값 · DB를 이 보고를 쓰려고 고친 것은 없다.
참고: `notes/request.md` · `notes/keep.md` · 원본 기록(`tests/expected/` 와 그 원본 사본 `notes/golden-staging/`, `notes/baseline/`).
`notes/decisions.md`는 **없다**. 내가 받은 판단은 대화로만 받았고 아래 「내 판단」에 적었다.

## 결론

판·테스트·데이터는 원본과 같고, 화면은 **하나만 다르다**(검색 `bread`에서 Bagel이 빠짐 — 유저가 보는 결과가 달라진 것). 커밋은 하지 않았다. 직접 볼 것은 ☰ 단추와 운영 배포 경로다.

## 표

「달라짐」 열: **예** = 유저가 보는 결과가 달라진 것 / 아니오 = 유저가 보는 결과는 같음 / — = 비교 대상 아님.
근거의 명령은 모두 이 저장소 루트에서 내가 실행했다(`PS>` = PowerShell, 가상환경은 `.venv312`).

### 1. 판

| 항목 | 원본 | 지금 | 달라짐 | 근거 |
|---|---|---|---|---|
| Python | 3.10.20 | 3.12.13 | 아니오 | `PS> .\.venv-legacy\Scripts\python.exe --version` → `Python 3.10.20` / `PS> .\.venv312\Scripts\python.exe --version` → `Python 3.12.13` |
| Django | 4.0.10 | 6.1.4 | 아니오 | `uv pip list --python .venv-legacy…` → `django 4.0.10` / `… .venv312…` → `django 6.1.4` |
| Wagtail | 2.16.3 | 8.1.1 | 아니오 | 같은 명령 → `wagtail 2.16.3` / `wagtail 8.1.1` |
| 설치 목록 호환 | — | 호환 | — | `uv pip check` → `Checked 42 packages … All installed packages are compatible` |
| 앱이 뜬다 (C1) | — | 통과 | — | `manage.py check` → `System check identified 1 issue` (`wagtailadmin.W003 WAGTAILADMIN_BASE_URL` 경고만, CONTRACT가 허용) |
| 마이그레이션 빠짐 없음 (C2) | — | 통과 | — | `manage.py makemigrations --check --dry-run` → `No changes detected` |
| `requirements/base.txt` · `runtime.txt` | 2.16 · 4.0 · py3.10.2 | Django 6.0–6.1 · wagtail 8.1 · `python-3.12.0` | — | `Get-Content requirements\base.txt`, `runtime.txt` |
| 운영 경로 (Dockerfile · production) | py3.9 등 | **아직 옛 판** | — (운영만) | `Dockerfile:1 FROM python:3.9-slim`, `:33 python3.9 -m venv`; `requirements/production.txt:2 elasticsearch==5.5.3`, `:5 uwsgi>=2.0.17,<2.1`, `:8 boto3==1.9.189`; `bakerydemo/settings/production.py:54 wagtail.search.backends.elasticsearch5` (8.1에는 이 백엔드가 없다 — `notes/gap.md` B13) |

### 2. 기능 중심 테스트

| 항목 | 고정할 때 | 지금 | 달라짐 | 근거 |
|---|---|---|---|---|
| 테스트 수 | 10 (keep.md 10줄 = 테스트 10개) | 10 | 아니오 | `PS> .\.venv312\Scripts\python.exe manage.py test -v 2` → `Found 10 test(s)` … `Ran 10 tests in 9.527s` / `OK`. `test_01`~`test_10` 모두 `... ok` |
| 건너뛴 것 | 없음 | 없음 | 아니오 | 같은 출력에 `skipped` 없음. `Select-String tests\*.py -Pattern "skip\|xfail\|Failure"` → 걸린 곳은 `support.py:63,128`의 HTML 태그 목록 변수 `_SKIP`뿐(테스트 건너뜀 아님) |
| 줄어든 것 | 값 수 T01 122 · T02 4 · T03 75 · T04 117 · T05 80 · T06 32 · T07 92 · T08 13 · T09 518 · T10 936 | T07만 87, 나머지 같음 | T07만 **예** | 지금 낸 값을 따로 기록(`BAKERY_RECORD_DIR`)해 원본이 낸 값(`notes/golden-staging`)과 견줌: `PS> python golden_diff.py notes\golden-staging <기록폴더>` → T07 `값 수 원본 92 지금 87 \| 차이 2건`, 그 외 9개 `차이 0건` |
| T07의 줄어든 내용 | `bread` 6건: Bagel · Black bread · 글 4개 | 5건: Black bread · 글 4개 | **예** | 위 출력: `/bread/결과 링크 … 개수 6 → 5`, `/bread/본문 글 … Bread Bage → Bread Blac` |
| 기대값 파일 | 원본 출력 10개 | T07의 `bread` 항목만 올린 판 값으로 바꿈, 나머지 9개 + T07의 다른 5개 검색어는 원본 그대로 | T07 `bread`만 **예** | 바꾸기 직전 병합 스크립트가 `다른 검색어: ['bread']`로 확인하고 `assert changed == ['bread']`. 이후 `manage.py test` OK 이므로 지금 기대값 = 지금 출력이고, 지금 출력 = 원본 출력(T07 `bread` 제외)이다 |
| 일부러 깨 보기 | — | 버그 10개 중 10개 FAIL | — | 앞 작업(`mutate.py`): 원본 태그 임시 작업 폴더에서 줄마다 버그 1개씩 → 자기 테스트가 FAIL. 이번에 다시 돌리지는 않았다 |
| 테스트의 약한 곳 | — | T02는 ☰ 연결만 본다. T01은 화면 주소를 API에서 받아 온다(T09·T10 버그가 T01도 FAIL시킴) | — | `tests/test_features.py` T02, `all_screen_paths()` |

### 3. 화면 — `notes/keep.md` 줄마다

원본 = 원본 코드(Wagtail 2.16)가 낸 출력. 지금 = 올린 판. 「실제 DB」= `bakerydemodb`를 읽기만 하고 원본 기록 `notes/baseline/legacy*.json`과 견줌(검색 · 문의 · 영업 상태는 DB에 쓰거나 시각에 따라 바뀌어 테스트 DB로 확인). 확인 전후 DB 파일 해시가 같음(`DB 파일 변하지 않음: True`).

| keep.md 줄 | 원본 | 지금 | 달라짐 | 근거 |
|---|---|---|---|---|
| 1 메뉴: 홈과 위 메뉴로 모든 화면에 간다 | 화면 30개 200, 메뉴 6개(Breads · Locations · Blog · Gallery · Contact Us · About) | 같음 | 아니오 | 실제 DB: `메뉴/화면 {'기록 화면 수': 30, '같음': 30, '글 다름': 0, '상태 다름': 0}`, `홈 메뉴 링크: ['/breads/','/locations/','/blog/','/gallery/','/contact-us/','/about/']`. 테스트 `test_01` OK |
| 2 메뉴: 좁은 화면에서 ☰ 단추로 열린다 | 단추가 `#main-navigation`을 가리킴 | 같음(**연결만**) | 아니오(연결) / **눌러서 열리는지는 미확인** | 실제 DB: `☰ 단추 마크업: True True True` (`aria-label="Mobile menu"`, `data-target="#main-navigation"`, `id="main-navigation"`). 테스트 `test_02` OK. 눌러 보지는 않았다 |
| 3 블로그: 글 목록 순서 | 글 링크 14개, 글 6개 | 같음 | 아니오 | 실제 DB: `블로그 링크 같음: True 14 14`, `블로그 목록 글 링크 순서가 원본 기록과 같음: True`. `test_03` OK |
| 4 블로그: 태그를 누르면 그 태그의 글만 | 태그 8개, 남는 글 baking 1 · dessert 1 · fermentation 2 · fire 1 · grain 2 · sandwich 1 · soda 1 · yeast 3 | 같음 | 아니오 | 실제 DB: `태그 8개 필터(실제 DB) 원본과 같음: {… 모두 (200, True)} \| 모두 같음: True 8`. `test_04` OK. (첫 확인 스크립트는 태그 주소 모양이 달라 결과가 비어 있었고 그것은 증거로 쓰지 않았다. 위 줄이 다시 확인한 것) |
| 5 빵: 원산지·종류가 보인다 | 빵 11개의 본문 글 | 같음 | 아니오 | `test_05` OK. 실제 DB: 화면 30개(빵 포함) 글 동일 |
| 6 매장: 영업시간·영업 상태 문구 | 6곳 × 5개 시각 | 같음. 월·수 낮 12시 열림, 화·목 낮 12시·수 새벽 3시 닫힘 | 아니오 | `test_06` OK(시각 고정). 실제 DB 화면 30개 글 동일. **화·목 「닫힘」은 원본이 원래 그렇게 낸 값**(원본 버그로 표시, `tests/test_features.py` `BUG_OPEN_DAYS`, 원인은 추측) |
| 7 검색: 글·빵·매장이 나온다 | `bread` 6건(Bagel 포함), `blog` 0 · `cake` 8 · `location` 0 · `wheat` 2 · `london` 0 | `bread` 5건(**Bagel 없음**), 나머지 5개 검색어 같음 | `bread`만 **예** | 위 2절 T07 출력. 원인: 원본 색인에 이미지 `Rye Bread`(id 39) 항목이 있고 같은 번호 빵 Bagel(id 39)이 함께 나옴 — 원본 판 shell: `image 39 Rye Bread`, `BreadPage.search('bread')→['Bagel','Black bread']`. 번호 충돌이 원인이라는 해석은 **추측** |
| 8 문의: 보내면 감사 화면 | 입력 칸 5개, "Thanks! We've received your message and will get back to you shortly." | 같음 | 아니오 | `test_08` OK(테스트 DB에서 보냄). 실제 DB에는 보내지 않음 |
| 9 외부 연동 API | `/api/v2/pages/` 30건(키 `id` `meta` `title`), images 37 | 같음 | 아니오 | 실제 DB: `API pages 같음: True 30 30`, `API images 같음: True`. `test_09` OK. documents는 DB에 0건이라 비교하지 못함 |
| 10 데이터: 페이지·이미지 | 31 · 37 | 31 · 37 | 아니오 | 아래 4절 |

### 4. 데이터

`notes/baseline/bakerydemodb.legacy`(원본 사본)와 `bakerydemodb`(지금)를 읽기 전용으로 견줌: `PS> python data_cmp.py`.

| 항목 | 원본 | 지금 | 달라짐 | 근거 |
|---|---|---|---|---|
| 페이지 | 31 | 31, 공통 열 값 같음 | 아니오 | `wagtailcore_page 행 31 → 31 \| 공통 열 값 같음 \| 지금만 열 ['latest_revision_id']` |
| 이미지 | 37 | 37, 공통 열 값 같음 | 아니오 | `wagtailimages_image 행 37 → 37 \| 같음 \| 지금만 열 ['description']` |
| 빵 · 블로그 · 매장 · 영업시간 · 폼 · 홈 · 사람 등 | 같은 행 수 | 모두 공통 열 값 같음 | 아니오 | 같은 출력: `breads_breadpage 11→11`, `blog_blogpage 6→6`, `blog_blogpagetag 12→12`, `locations_locationpage 6→6`, `…operatinghours 42→42`, `base_formfield 5→5`, `breads_country 25→25`, `breads_breadtype 18→18`, `taggit_tag 13→13`, `auth_user 1→1` |
| 문의 제출 | 1 | 1, 같음 | 아니오 | `wagtailforms_formsubmission 1 → 1 \| 같음` |
| 페이지 권한 | 7행, `permission_type` 열 | 7행, `permission_id` 열 | 아니오(관리자 권한 구조만) | `wagtailcore_grouppagepermission 7→7 \| 원본에만 열 ['permission_type'] \| 지금만 열 ['permission_id']` |
| 검색어 | 3행(`chocolate` · `london` · `circus`) | 3행, 값 같음(올릴 때 사라져 있던 것을 원본 값으로 복원) | 아니오 | 복원 스크립트 출력: `복원 후: 조회수 [(1,'2019-02-11',2,1),(2,'2019-02-15',1,2),(3,'2019-02-24',1,3)]` = 원본 조회수. 현재 `wagtailsearchpromotions_query` 3행 |
| 색인 | 72 | 72 | 아니오 | `update_index` → `indexed 72 objects`, `색인 행 72` |
| 이미지 렌디션 캐시 | 0 | 84 | 아니오(캐시) | 이전에 화면을 열어 생긴 것으로 보이나 이번 확인 중에는 늘지 않음(**추측**: 이전 캡처). 사용자 데이터 아님 |
| 사라진 테이블 | `wagtailcore_pagerevision`(0행) · `wagtailimages_uploadedimage`(0) · `wagtaildocs_uploadeddocument`(0) · `wagtailsearch_query`(3→옮김) | `revision` 등으로 대체 | 아니오 | 원본 pagerevision 0행 → 지금 revision 0행. 사라진 3개는 원래 0행 |
| DB 무결성 · 마이그레이션 | — | 적용됨(wagtailcore `0098`, base `0007`), 밀린 것 없음 | — | `pragma integrity_check` → `ok`, `migrate --check` 종료 0, `showmigrations --plan`에 `[ ]` 없음 |
| 올린 뒤 백업 | — | `notes/backup/bakerydemodb.2026-12-14` | — | 해시 같음(앞 작업) |

### 5. 커밋

| 항목 | 상태 | 달라짐 | 근거 |
|---|---|---|---|
| 새 커밋 | **없음**. 사용자가 한다 | — | `git log --oneline` → `f325353 first commit` · `e6ce35a 레거시 시작…`뿐 |
| `legacy-start` 태그 | `e6ce35a`를 가리킴, 그대로 | — | `git rev-parse "legacy-start^{commit}"` = `e6ce35a651f0db50841713cae149db1809024bd4` (`git tag`는 규칙상 못 불러 `rev-parse`로 확인) |
| 추적 파일 변경 | 22개(+118 −96), 스테이징 0 | — | `git diff --shortstat` → `22 files changed, 118 insertions(+), 96 deletions(-)`, `git diff --cached --name-only` 0건 |
| 새 파일(추적 안 됨) | `.claude/` `CLAUDE.md` `harness/` `notes/` `tests/`, 마이그레이션 2개(`base/0007` · `blog/0004`), `fontawesome_tags.py`, `static/wagtailfontawesome/` | — | `git status --short` |
| 무시되는 것 | `.venv` · `.venv312` · `.venv-legacy` · `bakerydemodb` | — | `git check-ignore -v` → `.gitignore:23 .venv*/`, `.gitignore:15 bakerydemodb` |
| 커밋에 딸려 들어갈 것 | `notes/backup/`·`notes/baseline/`의 DB 사본(약 1.2~1.4MB 3개)과 서버 로그 `.err`·`.log`는 무시되지 않아 `git add -A`에 들어감 | — | `Get-ChildItem notes\backup, notes\baseline` 크기 목록, `.gitignore`에 해당 줄 없음 |
| CRLF 경고 | `requirements/base.txt` · `runtime.txt` | — | `git diff --shortstat` 경고: `CRLF will be replaced by LF` |

## 확인하지 못한 것 — 직접 볼 방법

| # | 확인 못한 것 | 왜 | 직접 볼 방법 |
|---|---|---|---|
| 1 | ☰ 단추를 눌러 메뉴가 열리는지 (keep.md 2) | 브라우저가 필요하다. 연결만 확인함 | `.\.venv312\Scripts\python.exe manage.py runserver 8040` 후 브라우저 `http://localhost:8040/`. 창 너비를 약 700px 이하로 줄여 ☰ 단추를 누르면 Breads … About 메뉴가 펼쳐지는지 본다 |
| 2 | 실제 서버에서 문의를 보내 감사 화면이 뜨는지 | 실제 DB에 쓰지 않으려고 테스트 DB로만 확인 | 서버를 띄우고 `/contact-us/`에서 값을 채워 보낸다. 화면에 "Thanks! We've received your message…"가 뜨면 된다. 실제 DB에 제출 1건이 늘어난다(필요하면 `notes/backup/bakerydemodb.2026-12-14`로 되돌릴 수 있다) |
| 3 | 매장 「열림/닫힘」이 지금 시각에서 맞는지 | 테스트는 시각을 고정함 | `/locations/`에서 매장을 열어 "This location is currently open/closed" 문구를 본다. 화·목은 시간표상 영업 중이어도 「닫힘」으로 나오는 것이 원본과 같은 동작이다 |
| 4 | 검색 `bread`를 눈으로 보기 | 달라진 줄이라 사람이 판단 | 서버를 띄우고 `/search/?q=bread`. 원본은 Bagel이 맨 위에 나왔고 지금은 Black bread가 맨 위다(검색하면 `wagtailsearchpromotions_query`에 기록이 쌓인다) |
| 5 | 문서(documents) API · 내려받기 | DB에 문서가 0건 | 관리자에서 문서를 하나 올린 뒤 `/api/v2/documents/` 확인 |
| 6 | 보낸 문의의 메일 발송 | 콘솔 메일만 설정됨, 확인 안 함 | 서버 터미널에 메일 본문이 출력되는지 본다(개발 설정) |
| 7 | 운영 배포 경로 (Dockerfile · production.txt · `elasticsearch5`) | 올리지 않았고 돌려 보지 않았다 | 위 1절 줄 번호를 보고, 올릴지 정한다. `uv pip install --dry-run -r requirements\production.txt`로 설치가 되는지부터 볼 수 있다 |

## 내 판단 (대화에서 받은 것 — `notes/decisions.md`가 없어 여기에 적는다)

| 날짜 | 판단 | 영향 |
|---|---|---|
| 2026-12-14 | 검색 `bread`에서 Bagel이 빠진 올린 판 결과를 받아들인다 | 기대값 `T07_search.json`의 `bread` 항목만 올린 판 값으로 바꿈 |
| 2026-12-14 | 실제 DB 올리기는 순서대로 진행, 올릴 때 사라진 검색어 3행은 원본 값으로 복원 | 검색어 3행 복원, 색인 다시 만듦 |

## 내가 판단할 것

1. **달라진 한 줄**: 검색 `bread`에서 Bagel이 빠지는 것을 최종으로 받아들일지(이미 받아들이기로 했으나 `notes/decisions.md`에는 기록되지 않았다). 받아들이면 `decisions.md`에 한 줄 적어 두는 것을 권한다.
2. **직접 볼 것** 1번(☰ 단추)은 사람 눈으로만 볼 수 있다. 이것이 안 보이면 완료 조건 C5가 남는다.
3. **운영 배포 경로**(Dockerfile 3.9 · production.txt · `elasticsearch5`)를 이번에 함께 올릴지, 나중으로 둘지.
4. **커밋 전에**: `notes/backup/`·`notes/baseline/`의 DB 사본과 로그를 커밋에서 뺄지(`.gitignore`에 넣을지).
