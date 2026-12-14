# 문제 기록 (초안)

이 문서는 `notes/gap.md`를 문제 단위로 묶은 **초안**이다. 어떤 문제를 올릴지는 고른다 (각 문제의 `[ ]`에 체크).

- 출처: `notes/request.md`(목표) · `notes/gap.md`(차이 표) · `notes/keep.md`(체크리스트)
- 줄 번호는 gap.md와 같이 **원본 커밋 f325353 기준**이다. 작업 트리는 이미 올려 둔 상태(미커밋)라 같은 파일도 줄이 다르다.
- 「지금 상태」는 gap.md에 적힌 그대로다: **해결**(작업 트리에서 풀림) / **열림** / **미확인**
- 확인 명령은 저장소 루트의 PowerShell 기준이다. 서버는 이 세션에서 띄운 것이 8040에서 돌고 있을 수 있다. 죽었다면 `.\.venv\Scripts\python.exe manage.py runserver 8040`.

## 함께 풀어야 하는 묶음

| 묶음 | 문제 | 왜 얽혀 있나 |
|---|---|---|
| **A. 앱이 뜨는 데 필요한 코드 이관** | P2 · P3 · P4 · P5 · P6 · P7 | `manage.py check`는 첫 import 오류에서 멈춘다. 하나라도 남으면 서버가 안 떠서 나머지를 확인할 수 없다 (실제로 오류가 `modeladmin` → `wagtailfontawesome` → `Query` 순으로 하나씩 나왔다). P2의 판 범위가 P3~P7의 대체 패키지를 정한다 |
| **B. 기존 DB를 올리기** | P5(마이그레이션 import) · P8 · P17 | 옛 마이그레이션이 `wagtail.core`를 import하면 DB 이관이 시작도 안 된다. 이관이 끝나야 P17의 데이터를 비교할 수 있고, P8의 충돌은 이관 마지막에 난다 |
| **C. 운영 설치·검색** | P9 · P10 | `elasticsearch==5.5.3`(production.txt:2)과 `elasticsearch5` 백엔드(production.py:54)가 한 쌍이라 한쪽만 바꿀 수 없다 |
| **D. 검색 기능** | P7 · P14 | P7(`Query` import)을 풀어야 검색 화면이 뜨고, 그다음에야 P14(결과 차이)를 볼 수 있다 |

---

## 올리기를 막는 문제

### P1. Python 3.12 실행 환경이 없다 — [ ] 올림
- **근거**: `runtime.txt:1` `python-3.10.2` · `Dockerfile:1` `FROM python:3.9-slim` · `Dockerfile:33` `python3.9 -m venv` · `.travis.yml:23-25` · 실행 `py --list` → PC에 3.13만 있었음. wagtail 8.1.1은 Python ≥3.11, Django 6.1.4는 ≥3.12
- **지금 상태**: 로컬 가상환경과 `runtime.txt`는 **해결**, Dockerfile·CI 쪽은 **열림**
- **완료 상태**: 가상환경, `runtime.txt`, Dockerfile이 모두 3.12이고, CI가 3.12 이미지에서 `check`와 `makemigrations --check`를 통과한다
- **직접 확인**:
  1. `.\.venv\Scripts\python.exe --version` → `Python 3.12.x`
  2. `Get-Content runtime.txt` → 3.12 계열
  3. `Select-String -Path Dockerfile -Pattern "python"` → 3.9가 남아 있지 않다
- **얽힘**: 없음 (P9와 같은 Dockerfile을 건드리므로 같이 하면 편하다)

### P2. 패키지 판 범위가 옛 판에 묶여 있다 — [ ] 올림
- **근거**: `requirements/base.txt:1` `Django>=4.0,<4.1` · `:3` `wagtail>=2.16,<2.17` · `:5` `django-debug-toolbar>=3.2,<4` · `:2` `django-dotenv==1.4.1`. wagtail 8.1.1은 `Django>=5.2`, debug-toolbar 9.0.0은 `django>=5.2` (각 METADATA)
- **지금 상태**: Django·Wagtail·debug-toolbar는 **해결**(6.1.4 · 8.1.1 · 9.0.0), django-dotenv 고정은 **미확인**(1.4.1이 막는지 안 봄. 1.4.2로 올려 동작함)
- **완료 상태**: `requirements/base.txt`만으로 새 가상환경이 만들어지고 서버가 뜬다. dotenv 고정이 문제인지 아닌지 결론이 적혀 있다
- **직접 확인**:
  1. `uv pip list --python .venv\Scripts\python.exe | Select-String -Pattern "^(django|wagtail) "` → Django 6.x, wagtail 8.1.x
  2. `uv pip install --dry-run --python .venv\Scripts\python.exe -r requirements\base.txt` → `Would make no changes`
  3. 새 폴더에서 `uv venv --python 3.12` 후 `uv pip install -r requirements\base.txt`가 오류 없이 끝나는지
- **얽힘**: **묶음 A**

### P3. wagtailfontawesome가 Wagtail 8에서 실패한다 — [ ] 올림
- **근거**: `requirements/base.txt:4` · `bakerydemo/settings/base.py:65` · `bakerydemo/templates/includes/head.html:30`. 실행: 설치된 1.2.1의 `wagtail_hooks.py:2` `pkg_resources`, `:11` `from wagtail.core import hooks`, `:13` `wagtail.wagtailcore` → `ModuleNotFoundError`
- **지금 상태**: **해결** (CSS·폰트를 `bakerydemo/static/wagtailfontawesome/`로 옮기고 `fontawesome_tags.py`로 대체, 앱 제거). 1.2.1보다 새 판이 있는지는 확인하지 않음
- **완료 상태**: 이 패키지 없이 앱이 뜨고, 화면의 아이콘(푸터의 GitHub·Twitter·링크)이 나온다
- **직접 확인**:
  1. 브라우저에서 http://127.0.0.1:8040/ 를 열고 맨 아래 푸터 아이콘 3개가 보이는지
  2. `Select-String -Path requirements\*.txt -Pattern "fontawesome"` → 출력 없음
  3. 개발자 도구 Network에서 `wagtailfontawesome/css/fontawesome.css`가 200
- **얽힘**: **묶음 A**. 관리자 메뉴 아이콘이 `fa-*`에서 기본 아이콘으로 바뀐 점은 P4와 같이 본다

### P4. `wagtail.contrib.modeladmin`이 제거됐다 — [ ] 올림
- **근거**: `bakerydemo/settings/base.py:57` · `bakerydemo/base/wagtail_hooks.py:1` · 실행 `ModuleNotFoundError: No module named 'wagtail.contrib.modeladmin'`. 대체 `wagtail-modeladmin` 2.5.0
- **지금 상태**: **해결**. 관리자 화면의 메뉴 동작은 직접 열어 보지 않음
- **완료 상태**: 서버가 뜨고, 관리자 화면에 "Bread Categories"와 "Bakery Misc" 메뉴가 보이며 항목을 열 수 있다 (유저 화면과 무관한 부분이라 checklist 밖)
- **직접 확인**:
  1. `.\.venv\Scripts\python.exe manage.py check` → 오류 없음 (`WAGTAILADMIN_BASE_URL` 경고 1개는 정상)
  2. http://127.0.0.1:8040/admin/ 로그인 후 왼쪽 메뉴에 두 항목이 있는지
- **얽힘**: **묶음 A**

### P5. `wagtail.core.*` 이름 공간이 제거됐다 (코드 + 옛 마이그레이션) — [ ] 올림
- **근거**: `settings/base.py:60` · `urls.py:9` · `base/blocks.py:3` · `base/models.py:16-17` · `base/templatetags/navigation_tags.py:3` · `base/management/commands/load_initial_data.py:8` · `blog/models.py:14-15` · `breads/models.py:10-11` · `locations/models.py:9, 11` · `search/views.py:5` · 옛 마이그레이션 8개 36곳 (gap.md B8)
- **지금 상태**: **해결**
- **완료 상태**: 저장소 어디에도 `wagtail.core` import가 없고, `makemigrations --check`가 새 변경을 요구하지 않는다
- **직접 확인**:
  1. `git grep -n "wagtail\.core" -- "*.py"` → 출력 없음
  2. `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run` → `No changes detected` (이미 생성된 `base/0007`, `blog/0004`가 있어야 함)
- **얽힘**: **묶음 A**, **묶음 B** (마이그레이션 파일)

### P6. 패널 클래스가 제거됐다 — [ ] 올림
- **근거**: `base/models.py:8, 14, 19, 60, 129-130, 253, 261, 265, 320-321, 356-357` · `blog/models.py:13, 16, 18, 38, 82-83, 156` · `breads/models.py:7-8, 14, 127-128, 174` · `locations/models.py:10, 13, 123, 169-170` (`edit_handlers` · `StreamFieldPanel` · `ImageChooserPanel` · `SnippetChooserPanel` → `FieldPanel`)
- **지금 상태**: **해결**. 관리자 편집 화면이 실제로 열리는지는 확인하지 않음
- **완료 상태**: 모델이 로드되고, 페이지 편집 화면에서 이미지·본문·태그 칸이 나온다
- **직접 확인**:
  1. `git grep -n "StreamFieldPanel\|ImageChooserPanel\|SnippetChooserPanel\|edit_handlers" -- "*.py"` → 출력 없음
  2. 관리자에서 빵 페이지 하나를 편집으로 열어 이미지 선택칸과 본문 칸이 나오는지 (저장은 하지 말 것)
- **얽힘**: **묶음 A** (P5와 같은 파일들)

### P7. 검색어 모델 `Query`가 이동했다 — [ ] 올림
- **근거**: `bakerydemo/search/views.py:6` `from wagtail.search.models import Query` · 실행 `ImportError: cannot import name 'Query' from 'wagtail.search.models'`. 새 위치 `wagtail.contrib.search_promotions.models.Query`
- **지금 상태**: **해결**
- **완료 상태**: 검색 화면이 500 없이 열린다
- **직접 확인**: http://127.0.0.1:8040/search/?q=blog → 결과 목록이 보임
- **얽힘**: **묶음 A**, **묶음 D** (P14)

### P8. 기존 DB를 올릴 때 권한 이름 변경이 충돌한다 — [ ] 올림
- **근거**: 실행 `migrate`: `Failed to rename permission 145 from 'add_pagerevision' to 'add_revision'` … `RuntimeError: 4 permission rename conflict(s) detected` (`django/contrib/auth/management/__init__.py:229`)
- **지금 상태**: **해결**하지만 **수동 절차**다 (새로 생긴 중복 `*_revision` 권한 4행을 지우고 `migrate` 재실행). 코드나 마이그레이션으로 자동화하지 않았다
- **완료 상태**: 기준선 DB 복사본에 `migrate`를 한 번만 돌려도 오류 없이 끝나거나, 수동 단계가 절차 문서에 정확히 적혀 있다
- **직접 확인** (⚠ 현재 DB를 덮어쓰므로 먼저 백업):
  1. `Copy-Item bakerydemodb bakerydemodb.mine`
  2. `Copy-Item notes\baseline\bakerydemodb.legacy bakerydemodb -Force`
  3. `.\.venv\Scripts\python.exe manage.py migrate` → 충돌 메시지가 나는지, 문서의 절차대로 끝나는지
  4. 끝나면 `Copy-Item bakerydemodb.mine bakerydemodb -Force`로 되돌린다
- **얽힘**: **묶음 B**

### P9. 운영 설치 목록이 옛 판이다 — [ ] 올림
- **근거**: `requirements/production.txt:5` `uwsgi>=2.0.17,<2.1` → 실행 `Failed to build uwsgi==2.0.31` (Windows) · `:8` `boto3==1.9.189` · `:12` `botocore>=1.12.33,<1.13` → 실행 dry-run `- urllib3==2.8.0 + urllib3==1.25.11`, `- requests==2.34.2` · `:7` `whitenoise>=5.0,<5.1` · `:10` `django-storages>=1.8,<1.9` · `:4` `dj-database-url==0.4.1`
- **지금 상태**: **열림**. 이 판들이 Django 6에서 도는지는 확인하지 않았다
- **완료 상태**: 운영 이미지(Linux, Python 3.12)에서 `requirements/production.txt`가 설치되고, 서버가 뜨고, urllib3·requests가 옛 판으로 끌려 내려가지 않는다
- **직접 확인**: `docker build`로 이미지를 만들거나(Dockerfile이 3.12일 때), `uv pip install --dry-run --python .venv\Scripts\python.exe -r requirements\production.txt`에서 uwsgi 외의 오류가 없는지. Windows에서는 uwsgi 때문에 실패하는 게 정상
- **얽힘**: **묶음 C**, P1(Dockerfile)

### P10. 운영 검색 백엔드 `elasticsearch5`가 없다 — [ ] 올림
- **근거**: `bakerydemo/settings/production.py:54` `wagtail.search.backends.elasticsearch5` · `requirements/production.txt:2` `elasticsearch==5.5.3` · 실행 `wagtail/search/backends/` 안에 `elasticsearch7/8/9`, `opensearch2/3`, `database`만 있음. `ELASTICSEARCH_ENDPOINT`를 설정한 운영에서만 걸린다 (`production.py:50`)
- **지금 상태**: **열림**
- **완료 상태**: `production.py`가 8.1에 있는 백엔드를 가리키고, 그에 맞는 `elasticsearch` 클라이언트 판이 `production.txt`에 있다. 또는 운영에서 검색을 `database` 백엔드로 쓰기로 정했다
- **직접 확인**: `.\.venv\Scripts\python.exe -c "import importlib; importlib.import_module('wagtail.search.backends.elasticsearch5')"` → 지금은 `ModuleNotFoundError`(문제 재현). 고친 뒤에는 `production.py`에 적힌 모듈 이름으로 같은 명령이 오류 없이 끝나야 한다
- **얽힘**: **묶음 C**

---

## 체크리스트 기능을 깨뜨릴 수 있는 문제

### P11. 메뉴: 홈과 위 메뉴로 모든 화면에 간다 (keep.md K1) — [ ] 올림
- **위험**: 높음. import 하나가 깨지면 모든 화면이 500
- **근거**: `base/templatetags/navigation_tags.py:3` (`wagtail.core.models`) · `:17` `Site.find_for_request` · `:41, :60` `top_menu*` · `urls.py:9`
- **지금 상태**: 고친 뒤 30개 화면 모두 200, 메뉴 텍스트 동일 (기준선과 비교). 하위 메뉴(드롭다운) 항목은 따로 보지 않았다
- **완료 상태**: 위 메뉴의 모든 항목과 홈이 모든 화면에서 열리고, 하위 메뉴가 있는 항목은 펼쳐진다
- **직접 확인**: http://127.0.0.1:8040/ 에서 Breads · Locations · Blog · Gallery · Contact Us · About을 차례로 눌러 열고, 각 화면에서 로고(홈)로 돌아온다
- **얽힘**: P5 (같은 import가 원인)

### P12. 메뉴: 좁은 화면에서 ☰ 단추로 메뉴가 열린다 (K2) — [ ] 올림
- **위험**: 낮음. Wagtail과 무관한 정적 JS (jQuery 1.12.4 + bootstrap)
- **근거**: `templates/includes/header.html:8` (`navbar-toggle`, `data-toggle`) · `:23` (`navbar-collapse`) · `templates/base.html:42-43`
- **지금 상태**: **미확인**. 단추를 눌러 본 적이 없다
- **완료 상태**: 좁은 화면에서 ☰를 누르면 메뉴가 펼쳐지고, 다시 누르면 접힌다
- **직접 확인**: 브라우저 창 너비를 약 700px 이하로 줄이고 ☰를 누른다. 안 열리면 개발자 도구 Console 오류와 Network의 `js/jquery-1.12.4.min.js` · `js/bootstrap.min.js`가 200인지 본다
- **얽힘**: 없음

### P13. 블로그: 태그를 누르면 그 태그의 글만 남는다 (K4) — [ ] 올림
- **위험**: 중간. 태그 모델과 라우팅에 의존
- **근거**: `blog/models.py:12` (routable_page) · `:181-182` `@route` · `:206-209` `get_posts` 필터 · `:18` 옛 `snippets.edit_handlers` import
- **지금 상태**: 태그 8개 각각의 결과가 기준선과 동일. 마이그레이션 `blog.0004_alter_blogpagetag_tag`가 새로 생겼다
- **완료 상태**: 태그를 누르면 "Viewing all blog posts by 태그"와 그 태그의 글만 나온다. 없는 태그 주소는 블로그 목록으로 돌아간다
- **직접 확인**: http://127.0.0.1:8040/blog/ 에서 태그 `fermentation`을 누르면 글 2개, `baking`·`dessert`는 각 1개가 남는다 (기준선 값)
- **얽힘**: P5 · P6 (같은 파일), 마이그레이션은 묶음 B

### P14. 검색: 검색하면 맞는 글·빵·매장이 나온다 (K7) — [ ] 올림
- **위험**: 높음. 결과가 달라졌다
- **근거**: `search/views.py:26, 29, 32` 모델별 `.search()` · `settings/base.py:181` `database` 백엔드. 실행 비교: `bread` 검색이 기준선 `Bagel, Black bread` → 새 판 `Black bread`
- **지금 상태**: **열림**. 두 DB의 색인 내용은 같고 Bagel은 색인에 제목(`Bagel`)만 있어 원인을 못 찾았다. 기준선의 Bagel 결과가 우연이었는지도 판단하지 못했다
- **완료 상태**: `bread` 검색이 기준선과 같은 두 결과를 내거나, 차이를 받아들이기로 하고 그 판단이 적혀 있다. 나머지 검색어(`blog`, `location`, `wheat`, `london`, `cake`)는 동일을 유지
- **직접 확인**: http://127.0.0.1:8040/search/?q=bread 에서 `Bagel`이 있는지. 머리글 검색창에 `bread`를 넣고 제출해도 같은 결과인지 (폼 주소가 `/search`, `header.html:15`)
- **얽힘**: **묶음 D** (P7). 검색어 기록(`search/views.py:38-41`)은 keep.md 밖이라 「올리지 않은 줄」에 있다

### P15. 문의: 문의를 보내면 감사 화면이 뜬다 (K8) — [ ] 올림
- **위험**: 중간. 폼 모델 필드가 바뀌었다
- **근거**: `base/models.py:18` (`AbstractEmailForm, AbstractFormField`) · `:330` `FormField` · `:342` `FormPage` · `templates/base/form_page.html:27-51`
- **지금 상태**: 감사 문구가 기준선과 동일. 마이그레이션 `base.0007_alter_formfield_choices_and_more`가 새로 생겼다(데이터 변화 없음)
- **완료 상태**: 유효한 값으로 보내면 "Thanks! We've received your message…"가 뜨고, 필수 칸을 비우면 폼이 다시 나온다
- **직접 확인**: http://127.0.0.1:8040/contact-us/ 에서 칸을 모두 채워 제출. (보낸 내용이 DB에 한 줄 남는다. 기록을 깨끗이 두려면 이 확인은 마지막에)
- **얽힘**: 마이그레이션은 묶음 B

### P16. 외부 연동 API의 항목 이름과 값이 그대로다 (K9) — [ ] 올림
- **위험**: 중간. 8.1.1이 `django-ninja`를 새로 요구한다 (METADATA)
- **근거**: `api.py:1-4` · `:13-15` 엔드포인트 3개 · `urls.py:23`
- **지금 상태**: `/api/v2/pages/` 30건과 `/api/v2/images/`가 기준선과 동일. `/api/v2/documents/`는 데이터가 0건이라 비교하지 못했다
- **완료 상태**: 외부 연동이 쓰는 항목 이름·값이 기준선과 같다. documents도 빈 목록이 기준선과 같은 모양으로 나온다
- **직접 확인**: http://127.0.0.1:8040/api/v2/pages/?limit=20 → `meta.total_count`가 30, 각 항목의 키가 `id` · `meta` · `title`. 기준선 저장본은 `notes\baseline\legacy.json`의 `api_list`
- **얽힘**: 없음

### P17. 데이터: DB의 페이지와 이미지가 그대로다 (K10) — [ ] 올림
- **위험**: 높음. 되돌릴 수 없다
- **근거**: `base/migrations/0001_initial.py:58, 72, 87, 118` 옛 StreamField 정의 · P5 · P8
- **지금 상태**: 기준선 복사본(`notes\baseline\bakerydemodb.legacy`)과 페이지·빵·블로그·매장·이미지·본문 테이블이 동일. 렌디션(`wagtailimages_rendition`)은 캐시라 제외했다. **검색 테이블(`wagtailsearch%`)은 비교에서 뺐다**
- **완료 상태**: 기준선 DB를 올린 결과의 페이지·이미지 수와 내용이 같고, 검색어 기록(P14 옆) 같은 비교에서 뺀 테이블도 설명이 붙어 있다
- **직접 확인**: `.\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('bakerydemodb'); print(c.execute('select count(*) from wagtailcore_page').fetchone(), c.execute('select count(*) from wagtailimages_image').fetchone())"` → `(31,) (37,)` (기준선도 같은 값)
- **얽힘**: **묶음 B** (P5 · P8)

---

## 올리지 않은 줄

| gap.md 줄 | 올리지 않은 이유 |
|---|---|
| K3 블로그 글 목록 순서 | 위험 낮음(`blog/models.py:172-174` 정렬 한 줄)이고 글 링크 14개 순서가 기준선과 같았다. 문제로 세울 만한 차이가 없다 |
| K5 빵 원산지·종류 | 위험 낮음~중간이지만 빵 화면 본문이 기준선과 같았고 막는 요인이 없다 |
| K6 매장 영업시간·상태 | 위험 낮음. 시각에 따라 달라지는 값이라 「같은 시각 비교」만 하면 된다. 문제가 아니라 확인 요령이다 |
| E1 본문 블록 렌더링 | keep.md에 없는 기능. 다만 StreamField 이전이라 위험은 높다. 체크리스트에 넣을지 정한 뒤 올린다 |
| E2 문의 저장·메일 발송 | keep.md에 없다. 메일은 콘솔 백엔드(`settings/dev.py:5`)라 보이는 결과가 없다 |
| E3 검색어·조회수 기록 | keep.md에 없다. 테이블 이름이 바뀌었고(`wagtailsearch_query` → `wagtailsearchpromotions_query`) 비교하지 않았다 |
| E4 문서(documents) 내려받기 | keep.md에 없다. DB에 문서가 0건이라 확인할 수 없다 |
| B2·B3·B5와 B6을 각각 문제로 쪼개는 것 | P2 한 줄로 묶었다. 같은 파일(`requirements/base.txt`)이고 같이 풀리므로 쪼개면 중복이다 |
| B14 Docker·CI를 따로 세우는 것 | P1에 합쳤다. Python 판이 같은 원인이다 |
| B11 중 코드 자동화 | 문제 P8에 포함. 자동화는 따로 올리지 않았다 (다른 DB를 올릴 일이 없으면 수동 절차로 충분) |
