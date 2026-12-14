# 차이 표 — Wagtail 8.1 · Django 6 · Python 3.12로 올리기

- 줄 번호는 **원본 커밋 f325353(`HEAD`)** 기준이다. 작업 트리는 이미 올려 둔 상태라 같은 파일이라도 줄이 다르다.
- 「실행」은 이 저장소에서 실제로 돌려 얻은 출력이다. 요구 범위는 설치된 패키지의 METADATA에서 읽었다.
- 상태: **해결** = 작업 트리에서 풀었다 / **열림** = 아직 안 풀었다 / **미확인** = 막는지 아닌지 확인 못 했다.

## 1. 올리기를 막는 것

| # | 막는 것 | 근거 | 어느 패키지가 어느 판 범위를 요구하나 | 상태 |
|---|---|---|---|---|
| B1 | Python 3.10 / 3.9 고정, PC에는 3.13만 있음 | `runtime.txt:1` `python-3.10.2` · `Dockerfile:1` `FROM python:3.9-slim` · `Dockerfile:33` `python3.9 -m venv` · 실행 `py --list` → 3.13만 | wagtail 8.1.1은 Python ≥3.11, Django 6.1.4는 Python ≥3.12 (METADATA `Requires-Python`) | 로컬 **해결**(uv로 3.12) · Dockerfile **열림** |
| B2 | Django 상한 | `requirements/base.txt:1` `Django>=4.0,<4.1` | wagtail 8.1.1은 `Django>=5.2` (METADATA). 목표 6.x는 `<4.1`과 겹치지 않음 | **해결** (6.1.4) |
| B3 | Wagtail 상한 | `requirements/base.txt:3` `wagtail>=2.16,<2.17` | 목표 `>=8.1,<8.2` | **해결** (8.1.1) |
| B4 | wagtailfontawesome가 Wagtail 8에서 안 뜸 | `requirements/base.txt:4` `>=1.1.3,<1.2` · `bakerydemo/settings/base.py:65` · `bakerydemo/templates/includes/head.html:30` · 실행: 설치된 1.2.1의 `wagtail_hooks.py:2` `pkg_resources`, `:11` `from wagtail.core import hooks`, `:13` `wagtail.wagtailcore` → `ModuleNotFoundError` | 1.2.1은 METADATA에 `wagtail>=1.4.0`이라 설치는 되지만 코드가 `wagtail.core`를 import해서 8.1에서 실패. 1.2.1보다 새 판이 있는지는 확인하지 않음 | **해결** (CSS·폰트를 프로젝트로 옮기고 앱 제거) |
| B5 | debug-toolbar 상한 | `requirements/base.txt:5` `django-debug-toolbar>=3.2,<4` · `bakerydemo/settings/base.py:66, 78` | Django 6에 맞는 9.0.0은 `django>=5.2` (METADATA). `<4`는 9.0.0을 막음 | **해결** (9.0.0) |
| B6 | django-dotenv 정확 고정 | `requirements/base.txt:2` `django-dotenv==1.4.1` · `manage.py:9` · `bakerydemo/wsgi.py:16` | 1.4.1이 Django 6/Py3.12에서 안 되는지는 확인하지 않음. 1.4.2로 올려 동작 | **미확인** |
| B7 | `wagtail.contrib.modeladmin` 제거 | `bakerydemo/settings/base.py:57` · `bakerydemo/base/wagtail_hooks.py:1` · 실행 `ModuleNotFoundError: No module named 'wagtail.contrib.modeladmin'` | 대체 패키지 `wagtail-modeladmin` 2.5.0 (Python ≥3.10) | **해결** |
| B8 | `wagtail.core.*` 이름 공간 제거 | `settings/base.py:60` · `urls.py:9` · `base/blocks.py:3` · `base/models.py:16-17` · `base/templatetags/navigation_tags.py:3` · `base/management/commands/load_initial_data.py:8` · `blog/models.py:14-15` · `breads/models.py:10-11` · `locations/models.py:9, 11` · `search/views.py:5` · 기존 마이그레이션 8개 36곳 (실행 `git grep -c "wagtail\.core" HEAD`: base 0001·9, 0002·6 / blog 0001·4, 0003·3 / breads 0001·4, 0003·3 / locations 0001·4, 0003·3) | 8.1은 `wagtail.models` · `wagtail.fields` · `wagtail.blocks` · `wagtail.urls`로 이동. 앱 이름은 `'wagtail'` | **해결** |
| B9 | 패널 클래스 제거 | `base/models.py:8, 14, 19, 60, 129-130, 253, 261, 265, 320-321, 356-357` · `blog/models.py:13, 16, 18, 38, 82-83, 156` · `breads/models.py:7-8, 14, 127-128, 174` · `locations/models.py:10, 13, 123, 169-170` (`edit_handlers`, `StreamFieldPanel`, `ImageChooserPanel`, `SnippetChooserPanel`) | 8.1은 `wagtail.admin.panels`의 `FieldPanel` 하나로 통합 | **해결** |
| B10 | 검색어 모델 위치 이동 | `bakerydemo/search/views.py:6` `from wagtail.search.models import Query` · 실행 `ImportError: cannot import name 'Query' from 'wagtail.search.models'` | 8.1은 `wagtail.contrib.search_promotions.models.Query` | **해결** |
| B11 | 기존 DB의 권한 이름 변경 충돌 | 실행 `migrate`: `Failed to rename permission 145 from 'add_pagerevision' to 'add_revision'` … `RuntimeError: 4 permission rename conflict(s) detected` (`django/contrib/auth/management/__init__.py:229`) | wagtail 2.16 DB를 8.1 마이그레이션으로 곧장 올릴 때 생김. 중복 `*_revision` 권한 4행 삭제 후 재실행 | **해결**(수동 절차, `notes/upgrade-report.md`) |
| B12 | 운영 설치 목록이 옛 판 | `requirements/production.txt:5` `uwsgi>=2.0.17,<2.1` → 실행 `Failed to build uwsgi==2.0.31` · `:8` `boto3==1.9.189` · `:12` `botocore>=1.12.33,<1.13` → 실행 dry-run `- urllib3==2.8.0 + urllib3==1.25.11`, `- requests==2.34.2` · `:7` `whitenoise>=5.0,<5.1` · `:10` `django-storages>=1.8,<1.9` · `:4` `dj-database-url==0.4.1` | 이 판들이 Django 6에서 도는지는 확인하지 않음. botocore 1.12가 urllib3 1.25로 끌어내리는 것은 확인 | **열림** (uwsgi 빌드 실패는 Windows 환경 결과) |
| B13 | 운영 검색 백엔드가 제거됨 | `bakerydemo/settings/production.py:54` `wagtail.search.backends.elasticsearch5` · `requirements/production.txt:2` `elasticsearch==5.5.3` · 실행 `ls wagtail/search/backends/` → `elasticsearch7/8/9`, `opensearch2/3`, `database` 뿐 | 8.1에 `elasticsearch5`가 없다. `ELASTICSEARCH_ENDPOINT`를 쓰는 운영에서만 걸림(`production.py:50`) | **열림** |
| B14 | Docker 이미지가 3.9 | `Dockerfile:1, 33` · `.travis.yml:23-25` (`manage.py check` · `makemigrations --check`) | B1과 같음. 이미지를 3.12로 올려야 CI가 의미 있음 | **열림** |

## 2. 올리면 깨질 수 있는 기능 — `notes\keep.md`의 기능마다

| # | keep.md 기능 | 위험 | 근거 (HEAD 기준) | 실제로 본 것 |
|---|---|---|---|---|
| K1 | 메뉴: 홈과 위 메뉴로 모든 화면에 간다 | **높음** — import 하나가 깨지면 모든 화면이 500 | `navigation_tags.py:3` (`wagtail.core.models`) · `:17` `Site.find_for_request` · `:41, :60` `top_menu*` · `urls.py:9` (URL 모듈 import) | 고친 뒤 30개 화면 모두 200, 메뉴 텍스트 동일 |
| K2 | ☰ 단추로 좁은 화면 메뉴 열기 | 낮음 — Wagtail과 무관한 정적 JS(jQuery 1.12.4 + bootstrap) | `templates/includes/header.html:8` (`navbar-toggle`, `data-toggle`) · `:23` (`navbar-collapse`) · `templates/base.html:42-43` | **미확인** — 눌러 보지 못함 |
| K3 | 블로그 글 목록 순서 | 낮음 | `blog/models.py:172-174` `order_by('-date_published')` (BlogIndexPage.get_context) | 글 링크 14개 순서 동일 |
| K4 | 태그를 누르면 그 태그의 글만 | 중간 — 태그 모델·라우팅 의존 | `blog/models.py:12` (routable_page) · `:181-182` `@route` · `:206-209` `get_posts` 필터 · `:18` 옛 `snippets.edit_handlers` import | 태그 8개 결과 동일. 마이그레이션 `blog.0004_alter_blogpagetag_tag`가 새로 생김 |
| K5 | 빵마다 원산지·종류 | 낮음–중간 — 스니펫 FK | `breads/models.py:104` `origin` · `:116` `bread_type` · `:19, :40, :62` `@register_snippet` · `templates/breads/bread_page.html:32-43` | 빵 화면 텍스트 동일 |
| K6 | 매장 영업시간·영업 상태 | 낮음 — 시각에 따라 달라짐 | `locations/models.py:185-186` `is_open()` (`datetime.now()`, 시간대 없음) · `templates/locations/location_page.html:22-26, 41-61` | 같은 시각 비교에서 동일 |
| K7 | 검색하면 맞는 글·빵·매장 | **높음** — 가져오기 오류 + 결과 순위 변동 | `search/views.py:6` (`Query` import) · `:26, :29, :32` 모델별 `.search()` · `settings/base.py:181` `database` 백엔드 | `bread` 검색에서 Bagel이 빠짐 (기준선 2건 → 새 1건). 색인 내용은 같아 원인 미상 |
| K8 | 문의를 보내면 감사 화면 | 중간 — 폼 모델 필드 변경 | `base/models.py:18` (`AbstractEmailForm, AbstractFormField`) · `:330` `FormField` · `:342` `FormPage` · `templates/base/form_page.html:27-51` | 마이그레이션 `base.0007_alter_formfield_choices_and_more`가 새로 생김(데이터 변화 없음). 감사 문구 동일 |
| K9 | 외부 연동 API 항목 이름·값 | 중간 — API 모듈 교체 가능성 | `api.py:1-4` (`wagtail.api.v2`, `images/documents ... api.v2.views`) · `:13-15` 엔드포인트 3개 · `urls.py:23` · 실행 wagtail 8.1.1 `Requires-Dist: django-ninja` 추가 | `/api/v2/pages/` 30건 · `/api/v2/images/` 동일 (documents는 데이터 0건이라 비교 못 함) |
| K10 | DB의 페이지와 이미지 | **높음** — 되돌릴 수 없음 | `base/migrations/0001_initial.py:58, 72, 87, 118` 옛 StreamField 정의 · 위 B8 · B11 | 기준선 복사본(`notes/baseline/bakerydemodb.legacy`)과 페이지·이미지·본문 테이블 동일. 렌디션은 캐시 |

## 3. keep.md에 아직 없지만 같이 위험한 기능

| # | 기능 | 근거 | 실제로 본 것 |
|---|---|---|---|
| E1 | 본문 블록(제목·문단·이미지·인용·임베드)이 그려진다 | `base/blocks.py:53-64` `BaseStreamBlock` · `:64-67` `embed_block` · `templates/blocks/*.html` · B8 (StreamField 이전) | 30개 화면 본문 텍스트 동일 |
| E2 | 보낸 문의가 저장되고 메일이 나간다 | `base/models.py:342` `AbstractEmailForm` · `settings/dev.py:5` 콘솔 메일 · `settings/production.py:31` 콘솔 메일 | 제출 1건은 기준선과 동일. 메일 발송 자체는 확인하지 않음 |
| E3 | 검색어와 조회수가 기록된다 | `search/views.py:38` `Query.get` · `:41` `query.add_hit()` | 테이블 이름이 `wagtailsearch_query` → `wagtailsearchpromotions_query`로 바뀜. 처음 데이터 비교에서 `wagtailsearch%` 테이블은 제외했음 |
| E4 | 문서(documents) API·내려받기 | `api.py:15` · `urls.py:15` `documents/` | DB에 문서 0건이라 동작을 못 봄 |

## 4. 이 표를 읽을 때
- 「해결」은 작업 트리에서만 풀렸다. **커밋은 하지 않았다**.
- 「열림」 3개(B12 · B13 · B14)는 운영 배포 경로이고, 요청의 「유지할 기능」과는 무관하게 남아 있다.
- 「미확인」은 B6, K2, E2, E4다.
