# 업그레이드 결과 — Wagtail 2.16 / Django 4.0 / Py3.10 → Wagtail 8.1 / Django 6.1 / Py3.12

## 실행
    uv venv .venv --python 3.12 ; uv pip install --python .venv\Scripts\python.exe -r requirements\base.txt
    .\.venv\Scripts\python.exe manage.py migrate
    .\.venv\Scripts\python.exe manage.py update_index
    .\.venv\Scripts\python.exe manage.py runserver 8040

## 바꾼 것
- `wagtail.core.*` → `wagtail.*` (코드와 기존 마이그레이션 모두), `edit_handlers` → `panels`,
  StreamField/ImageChooser/SnippetChooser 패널 → `FieldPanel`
- `wagtail.contrib.modeladmin` → 패키지 `wagtail-modeladmin`
- `Query` 위치: `wagtail.contrib.search_promotions.models`
- `wagtailfontawesome`는 Wagtail 8에서 import 오류 → CSS·폰트를 `bakerydemo/static/wagtailfontawesome/`로 옮기고
  `fontawesome_tags.py`로 대체. 관리자 메뉴 아이콘은 Wagtail 기본 아이콘으로 변경
- 새 마이그레이션 2개: base 0007, blog 0004 (필드 옵션 변경뿐, 데이터 변화 없음)

## 기존 DB를 올릴 때 주의 (실제로 겪음)
migrate 마지막의 권한 이름 변경에서 `4 permission rename conflict(s)`가 난다.
`auth_permission`에서 codename이 `add/change/delete/view_revision`인 새 중복 행(참조 없음)을 지우고
migrate를 다시 돌리면 끝난다.

## 비교 (기준선: 원본 커밋을 Wagtail 2.16에서 띄워 캡처, notes/baseline/)
- /api/v2/pages/ 30건 항목 이름·값 동일, /api/v2/images/ 동일
- 30개 화면의 본문 텍스트 동일 (메뉴·빵 원산지/종류·매장 영업시간/상태 문구 포함)
- 블로그 글 순서, 태그 8개 필터 결과 동일. 문의 제출 → 감사 문구 동일
- DB: 페이지 · 빵/블로그/매장 · 이미지 · 문의 제출 행 동일 (렌디션은 캐시)
- **다른 점**: 검색어 `bread` — 기존은 Bagel+Black bread, 새 쪽은 Black bread만.
  두 DB의 검색 색인 내용은 같고 Bagel은 색인에 제목만 있다(원인은 못 찾음).
