"""기능 중심 테스트의 공통 부품.

이 테스트는 「옳은 동작」이 아니라 「지금(2022년 원본의) 동작」을 지킨다.
기대값은 원본이 실제로 낸 출력에서만 꺼낸다 — 손으로 쓰지 않는다.

- 기록 모드: 환경변수 BAKERY_RECORD_DIR 가 있으면 비교하지 않고, 지금 코드가 낸 값을 그 폴더에 파일로 쓴다.
  원본(태그 legacy-start + 원본 판 가상환경)에서 한 번 돌려 기대값을 받는다.
- 비교 모드(기본): 기대값 폴더의 파일과 지금 코드가 낸 값을 견준다.
  기대값 폴더는 tests/expected/ 이고, 환경변수 BAKERY_GOLDEN_DIR 로 바꿀 수 있다.
- 확인은 유저가 보는 글 · 순서 · 링크로만 한다. HTML 구조가 바뀌어도 깨지지 않게 글자와 링크만 본다.
- 이 파일은 원본(Wagtail 2.16)과 올린 판(Wagtail 8.1) 양쪽에서 돌아가야 한다.
"""
import contextlib
import io
import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

try:  # Wagtail 3+
    from wagtail.models import Page
except ImportError:  # Wagtail 2.x
    from wagtail.core.models import Page

HERE = Path(__file__).resolve().parent
GOLDEN_DIR = Path(os.environ.get('BAKERY_GOLDEN_DIR') or HERE / 'expected')
RECORD_DIR = os.environ.get('BAKERY_RECORD_DIR') or ''

# 시각에 따라 바뀌는 값(매장 영업 상태)을 위한 고정 시각 — 2022-04-11은 월요일이다.
NOON = datetime(2022, 4, 13, 12, 0, 0)  # 수요일 낮: 다른 테스트의 기본 시각
MOMENTS = {
    '월 낮 12시': datetime(2022, 4, 11, 12, 0, 0),
    '화 낮 12시': datetime(2022, 4, 12, 12, 0, 0),
    '수 낮 12시': NOON,
    '목 낮 12시': datetime(2022, 4, 14, 12, 0, 0),
    '수 새벽 3시': datetime(2022, 4, 13, 3, 0, 0),
}


def frozen(moment):
    """매장의 「지금」(locations/models.py의 datetime.now())을 moment로 고정한다."""

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment

    return mock.patch('bakerydemo.locations.models.datetime', Frozen)


# ---------------------------------------------------------------- 화면 읽기

_VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
         'meta', 'param', 'source', 'track', 'wbr'}
_SKIP = {'script', 'style', 'noscript', 'template'}


class Node:
    __slots__ = ('tag', 'attrs', 'kids')

    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.kids = tag, attrs, []


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('#root', {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs))
        self.stack[-1].kids.append(node)
        if tag not in _VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].kids.append(Node(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def parse(html):
    builder = _Builder()
    builder.feed(html)
    builder.close()
    return builder.root


def walk(node):
    """문서 순서대로 모든 요소를 돌려준다."""
    for kid in node.kids:
        if isinstance(kid, Node):
            yield kid
            yield from walk(kid)


def find(node, tag, **attrs):
    for el in walk(node):
        if el.tag == tag and all(el.attrs.get(k) == v for k, v in attrs.items()):
            return el
    return None


def text_of(node):
    """유저가 읽는 글: 스크립트 · 스타일은 빼고, 공백은 하나로 모은다."""
    parts = []

    def collect(n):
        for kid in n.kids:
            if isinstance(kid, str):
                parts.append(kid)
            elif kid.tag not in _SKIP:
                collect(kid)

    collect(node)
    return ' '.join(' '.join(parts).split())


def links_of(node):
    """문서 순서대로 [글자, 주소] 목록."""
    return [[text_of(a), a.attrs['href']] for a in walk(node)
            if a.tag == 'a' and 'href' in a.attrs]


class Screen:
    """한 화면: 상태 코드, 탭 제목, 메뉴, 본문 글, 본문 링크."""

    def __init__(self, response):
        self.status = response.status_code
        # 링크를 눌렀을 때 거친 이동(주소, 상태 코드). 이동이 없으면 빈 목록.
        self.redirects = [[path_only(url), code] for url, code in getattr(response, 'redirect_chain', [])]
        self.html = response.content.decode('utf-8', 'replace')
        self.root = parse(self.html)
        title = find(self.root, 'title')
        self.title = text_of(title) if title else ''
        nav = find(self.root, 'nav')  # 문서에서 첫 nav = 위 메뉴
        self.menu = links_of(nav) if nav else []
        main = find(self.root, 'main') or self.root
        self.main = main
        self.text = text_of(main)
        self.links = links_of(main)


def get(client, path, **params):
    """유저가 링크를 누른 것처럼 이동(301 · 302)을 따라가서 마지막 화면을 읽는다."""
    return Screen(client.get(path, params, follow=True))


def path_only(url):
    """주소에서 서버 부분(http://host)을 뺀다."""
    return re.sub(r'^https?://[^/]+', '', url)


def strip_hosts(value):
    """JSON 값 안의 모든 문자열에서 서버 부분을 뺀다."""
    if isinstance(value, str):
        return re.sub(r'https?://[^/"\s]+', '', value)
    if isinstance(value, list):
        return [strip_hosts(v) for v in value]
    if isinstance(value, dict):
        return {k: strip_hosts(v) for k, v in value.items()}
    return value


# ---------------------------------------------------------------- 기록 · 비교

def _diffs(expected, observed, where='', limit=12):
    out = []
    if isinstance(expected, dict) and isinstance(observed, dict):
        for key in expected:
            if key not in observed:
                out.append(f'{where}/{key}: 원본에는 있고 지금은 없다')
        for key in observed:
            if key not in expected:
                out.append(f'{where}/{key}: 원본에는 없고 지금은 있다')
        for key in expected:
            if key in observed:
                out += _diffs(expected[key], observed[key], f'{where}/{key}', limit)
    elif isinstance(expected, list) and isinstance(observed, list):
        if len(expected) != len(observed):
            out.append(f'{where}: 개수가 다르다 — 원본 {len(expected)}개, 지금 {len(observed)}개')
        for i, (e, o) in enumerate(zip(expected, observed)):
            out += _diffs(e, o, f'{where}[{i}]', limit)
    elif expected != observed:
        out.append(f'{where}: 원본 {str(expected)[:90]!r} ≠ 지금 {str(observed)[:90]!r}')
    return out[:limit]


def judge(case, name, observed, original_bug=''):
    """기록 모드면 값을 파일로 쓰고, 아니면 기대값과 견준다.

    original_bug: 원본에서 버그로 보이지만 「지금 동작」이라 지키는 값의 설명(표시만 한다).
    """
    observed = json.loads(json.dumps(observed, ensure_ascii=False))
    if RECORD_DIR:
        out = Path(RECORD_DIR)
        out.mkdir(parents=True, exist_ok=True)
        (out / f'{name}.json').write_text(
            json.dumps(observed, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        return
    path = GOLDEN_DIR / f'{name}.json'
    if not path.exists():
        case.fail(f'기대값 파일이 없다: {path}\n'
                  '원본에서 받은 기대값을 tests/expected/ 에 두어야 한다(BAKERY_GOLDEN_DIR 로 폴더를 바꿀 수 있다).')
    expected = json.loads(path.read_text(encoding='utf-8'))
    diffs = _diffs(expected, observed)
    if diffs:
        note = f'\n[원본 버그를 지키는 값] {original_bug}' if original_bug else ''
        case.fail('원본이 낸 출력과 다르다:\n  ' + '\n  '.join(diffs) + note)


# ---------------------------------------------------------------- 테스트 바탕

class SiteTestCase(TestCase):
    """원본 서버와 같은 예제 데이터(load_initial_data)를 넣은 테스트 DB.

    이미지 파일은 임시 폴더에 복사해 쓰고, 실제 media 폴더와 실제 DB는 건드리지 않는다.
    시각은 NOON으로 고정한다(매장 영업 상태).
    """

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='bakery-media-')
        cls._media_override = override_settings(MEDIA_ROOT=cls._media)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            call_command('load_initial_data')

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    def setUp(self):
        patch = frozen(NOON)
        patch.start()
        self.addCleanup(patch.stop)
