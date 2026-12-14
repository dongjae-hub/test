"""기능 중심 테스트 — notes/keep.md 의 한 줄이 테스트 하나다.

지키는 것은 「옳은 동작」이 아니라 「지금(2022년 원본의) 동작」이다. 원본의 버그도 그대로 지키고,
버그로 보이는 곳은 `original_bug=` 설명으로 표시만 한다(고치지 않는다).
확인은 유저가 보는 글 · 순서 · 링크로만 한다(tests/support.py).
"""
from .support import (
    MOMENTS, Page, Screen, SiteTestCase, find, frozen, get, judge, links_of,
    path_only, strip_hosts, text_of, walk,
)

# 코드에서 읽은 원본 버그 후보 — 기록한 값을 본 뒤 확정해 아래 설명에 적었다.
BUG_SEARCH_BREAD = (
    "원본(Wagtail 2.16)은 `bread` 검색에 Bagel도 냈다. 이미지 `Rye Bread`(id 39)와 빵 Bagel(id 39)의 번호가 겹친 "
    "오류 결과로 보인다(추측). 올린 판(Wagtail 8.1)에서는 Bagel이 안 나오고, 사용자가 이 결과를 받아들여 "
    "기대값의 `bread` 항목만 올린 판 값으로 바꿨다(2026-12-14). 원본이 낸 값은 notes/golden-staging/T07_search.json.")
BUG_OPEN_DAYS = (
    "화요일 · 목요일 낮 12시에는 시간표상 영업 중이어도 「닫힘」으로 나온다(원본 출력으로 확인). "
    "코드는 요일을 `TUE` · `THU`로 만드는데 데이터의 요일은 `TUES` · `THUR`다(locations/models.py:187, locations/choices.py) — 이 불일치가 원인으로 보이나 추측.")


class FeatureTests(SiteTestCase):

    # ------------------------------------------------------------ 보조

    def all_screen_paths(self):
        """원본 API가 알려 주는 공개 화면 주소(홈 포함) — 서버 부분은 뺀다."""
        paths, offset = [], 0
        while True:
            body = self.client.get('/api/v2/pages/', {'limit': 20, 'offset': offset, 'order': 'id'}).json()
            paths += [path_only(item['meta']['html_url']) for item in body['items'] if item['meta'].get('html_url')]
            offset += 20
            if offset >= body['meta']['total_count']:
                return paths

    def child_paths(self, index_path, prefix):
        """목록 화면에서 prefix 로 시작하는 상세 화면 링크(중복 없이, 나온 순서대로)."""
        seen = []
        for _text, href in get(self.client, index_path).links:
            if href.startswith(prefix) and href != index_path and '?' not in href and href not in seen:
                seen.append(href)
        return seen

    # ------------------------------------------------------------ T1

    # 기능: 메뉴 — 홈과 위 메뉴로 모든 화면에 간다 (keep.md 1번째 줄)
    def test_01_menu_reaches_every_screen(self):
        home = get(self.client, '/')
        screens = {}
        for path in self.all_screen_paths():
            screen = get(self.client, path)
            screens[path] = {
                'status': screen.status,
                'tab title': screen.title,
                'menu same as home': screen.menu == home.menu,
            }
        judge(self, 'T01_menu', {
            'home status': home.status,
            'home menu (글자, 주소)': home.menu,
            'screen count': len(screens),
            'screens': screens,
        })

    # ------------------------------------------------------------ T2

    # 기능: 메뉴 — 좁은 화면에서 ☰ 단추로 메뉴가 열린다 (keep.md 2번째 줄)
    # 눌러서 열리는 동작은 브라우저가 필요해 여기서는 못 본다. 단추가 메뉴를 가리키는지만 본다.
    def test_02_menu_toggle_is_wired(self):
        home = get(self.client, '/')
        button = next((el for el in walk(home.root)
                       if el.tag == 'button' and el.attrs.get('aria-label') == 'Mobile menu'), None)
        observed = {'☰ 단추(라벨 Mobile menu)가 있다': button is not None}
        if button is not None:
            target = button.attrs.get('data-target', '')
            box = find(home.root, 'nav', id=target.lstrip('#')) if target.startswith('#') else None
            observed.update({
                '단추가 가리키는 상자': target,
                '그 상자가 문서에 있다': box is not None,
                '그 상자 안의 링크가 위 메뉴와 같다': box is not None and links_of(box) == home.menu,
            })
        judge(self, 'T02_menu_toggle', observed)

    # ------------------------------------------------------------ T3

    # 기능: 블로그 — 글 목록의 순서가 그대로다 (keep.md 3번째 줄: 글 링크 14개 = 글 6 + 태그 8)
    def test_03_blog_list_order(self):
        screen = get(self.client, '/blog/')
        posts = [[t, h] for t, h in screen.links if h.startswith('/blog/') and not h.startswith('/blog/tags/')]
        tags = [[t, h] for t, h in screen.links if h.startswith('/blog/tags/')]
        judge(self, 'T03_blog_list', {
            'status': screen.status,
            'tab title': screen.title,
            '글 카드 순서 (글자, 주소)': posts,
            '글 개수': len(posts),
            '태그 목록 (글자, 주소)': tags,
            '태그 개수': len(tags),
            '글 링크 + 태그 링크 개수': len(posts) + len(tags),
        })

    # ------------------------------------------------------------ T4

    # 기능: 블로그 — 태그를 누르면 그 태그의 글만 남는다 (keep.md 4번째 줄: 태그 8개)
    def test_04_blog_tag_filter(self):
        tags = [h for _t, h in get(self.client, '/blog/').links if h.startswith('/blog/tags/')]
        observed = {}
        for href in tags:
            screen = get(self.client, href)
            observed[href] = {
                'status': screen.status,
                '이동 (주소, 상태 코드)': screen.redirects,
                '머리글': screen.text[:160],
                '남은 글 (글자, 주소)': [[t, h] for t, h in screen.links
                                    if h.startswith('/blog/') and not h.startswith('/blog/tags/')],
            }
        judge(self, 'T04_blog_tags', {'태그 개수': len(tags), '태그별 결과': observed})

    # ------------------------------------------------------------ T5

    # 기능: 빵 — 빵마다 원산지와 종류가 보인다 (keep.md 5번째 줄)
    def test_05_bread_origin_and_type(self):
        index = get(self.client, '/breads/')
        details = {}
        for href in self.child_paths('/breads/', '/breads/'):
            screen = get(self.client, href)
            details[href] = {'status': screen.status, '본문 글': screen.text}
        judge(self, 'T05_breads', {
            '목록 status': index.status,
            '목록 본문 글': index.text,
            '목록 링크 (글자, 주소)': index.links,
            '빵 개수': len(details),
            '빵 상세': details,
        })

    # ------------------------------------------------------------ T6

    # 기능: 매장 — 영업시간과 영업 상태 문구가 보인다 (keep.md 6번째 줄) — 시각을 고정해 본다
    def test_06_location_hours_and_status(self):
        paths = self.child_paths('/locations/', '/locations/')
        observed = {'목록 본문 글': get(self.client, '/locations/').text, '매장 개수': len(paths), '시각별': {}}
        for label, moment in MOMENTS.items():
            with frozen(moment):
                observed['시각별'][label] = {p: get(self.client, p).text for p in paths}
        judge(self, 'T06_locations', observed, original_bug=BUG_OPEN_DAYS)

    # ------------------------------------------------------------ T7

    # 기능: 검색 — 검색하면 맞는 글 · 빵 · 매장이 나온다 (keep.md 7번째 줄: 검색어 6개)
    def test_07_search_results(self):
        observed = {}
        for query in ['blog', 'bread', 'cake', 'location', 'wheat', 'london']:
            screen = get(self.client, '/search/', q=query)
            observed[query] = {
                'status': screen.status,
                '본문 글': screen.text,
                '결과 링크 (글자, 주소)': screen.links,
            }
        judge(self, 'T07_search', observed, original_bug=BUG_SEARCH_BREAD)

    # ------------------------------------------------------------ T8

    # 기능: 문의 — 문의를 보내면 감사 화면이 뜬다 (keep.md 8번째 줄)
    def test_08_contact_thanks(self):
        form = get(self.client, '/contact-us/')
        labels = [text_of(el) for el in walk(form.root) if el.tag == 'label']
        sent = self.client.post('/contact-us/', {
            'subject': 'Hello', 'your_name': 'Tester', 'your_email': 'tester@example.com',
            'purpose': 'Question', 'body': 'Do you bake gluten free bread?',
        })
        after = Screen(sent)
        judge(self, 'T08_contact', {
            '폼 status': form.status,
            '폼 입력 칸 이름': labels,
            '보낸 뒤 status': after.status,
            '보낸 뒤 본문 글': after.text,
        })

    # ------------------------------------------------------------ T9

    # 기능: 외부 연동 API — /api/v2/pages/ 응답의 항목 이름과 값이 그대로다 (keep.md 9번째 줄: 30건, images 포함)
    def test_09_api_items_and_values(self):
        def collect(url):
            items, offset = [], 0
            while True:
                body = self.client.get(url, {'limit': 20, 'offset': offset, 'order': 'id'}).json()
                items += body['items']
                offset += 20
                if offset >= body['meta']['total_count']:
                    return body['meta']['total_count'], items

        pages_total, pages = collect('/api/v2/pages/')
        images_total, images = collect('/api/v2/images/')
        judge(self, 'T09_api', strip_hosts({
            'pages total_count': pages_total,
            'pages 항목 이름': sorted({key for item in pages for key in item}),
            'pages meta 항목 이름': sorted({key for item in pages for key in item['meta']}),
            'pages 항목': pages,
            'images total_count': images_total,
            'images 항목 이름': sorted({key for item in images for key in item}),
            'images 항목': images,
        }))

    # ------------------------------------------------------------ T10

    # 기능: 데이터 — DB의 페이지와 이미지가 그대로다 (keep.md 10번째 줄)
    def test_10_pages_and_images_data(self):
        from wagtail.images.models import Image
        pages = [[p.id, p.title, p.slug, p.url_path, p.content_type.model, p.live, p.depth, p.show_in_menus]
                 for p in Page.objects.order_by('path').select_related('content_type')]
        images = [[i.id, i.title, i.width, i.height, i.collection.name]
                  for i in Image.objects.order_by('id').select_related('collection')]
        judge(self, 'T10_data', {
            '페이지 개수': len(pages),
            '페이지 (id, 제목, slug, 주소, 종류, 공개, 깊이, 메뉴에 표시)': pages,
            '이미지 개수': len(images),
            '이미지 (id, 제목, 가로, 세로, 컬렉션)': images,
        })
