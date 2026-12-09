"""회귀 테스트 — 지킬 기능 K1–K42 (harness/CONTRACT.md 「지킬 기능」 표).

- 기대값은 2022 원본(태그 legacy-start + .venv)이 실제로 낸 값이다. 원본 버그(⚠)도 기대값이다.
- 테스트 데이터는 load_initial_data와 같은 길(예제 fixture + 그림 파일 + 검색 색인)로 테스트 DB에 넣는다.
  그림 파일은 임시 MEDIA_ROOT에 복사하고, 실제 DB · 실제 media 폴더는 건드리지 않는다.
- 확인은 유저가 보는 글 · 순서 · 링크 · API JSON으로 한다. Wagtail 모듈은 불러오지 않는다(두 가상환경에서 모두 불러와져야 한다).
- 기대값 파일은 tests/expected/ 에서 읽기만 한다.
"""
import contextlib
import datetime
import io
import json
import re
import shutil
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.contrib.staticfiles import finders
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings

EXPECTED = Path(__file__).resolve().parent / "expected"
FOOTER = "Copyright The Wagtail Bakery, 2019. All rights reserved."

BLOG_TITLES = [
    "Tracking Wild Yeast", "Bread and Circuses", "The Great Icelandic Baking Show",
    "The Joy of (Baking) Soda", "The Greatest Thing Since Sliced Bread", "Desserts with Benefits",
]  # 페이지 트리 순서(홈 추천 구역 · 태그 화면의 순서)
BREAD_TITLES = ["Bolani", "Black bread", "Bhakri", "Bazin", "Bammy", "Baguette", "Bagel",
                "Arepa", "Appam", "Anpan", "Anadama"]  # 처음 게시 최신순
LOCATION_TITLES = ["Akranes", "Hof", "Höfn", "Reykjavik", "Selfoss", "Vik"]  # 이름순


# ---------------------------------------------------------------- 화면에서 글자 · 링크를 뽑는 도구
class _PageReader(HTMLParser):
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "br", "tr", "td", "th", "option",
             "label", "title", "span", "a", "button", "section", "header", "footer", "nav"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self._skip, self._a = [], [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "a":
            self._a = [dict(attrs).get("href"), ""]
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1
        if tag == "a" and self._a is not None:
            self.links.append((self._a[0], " ".join(self._a[1].split())))
            self._a = None

    def handle_data(self, data):
        if self._skip:
            return
        self.parts.append(data)
        if self._a is not None:
            self._a[1] += data


def read_page(html):
    """화면 HTML → (줄 목록, 링크 목록[(href, 글)]). 줄은 태그 경계에서 나누고 공백을 하나로 줄인다."""
    reader = _PageReader()
    reader.feed(html)
    text = "".join(reader.parts)
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()], reader.links


def flat(lines):
    return " ".join(lines)


def fixed_now(year, month, day, hour, minute=0):
    """K20 · K42용 시각 고정. 매장 영업 상태는 서버의 현재 시각(시간대 없음)으로 정해진다(locations/models.py의 is_open).
    시각을 바꿀 다른 길이 없어 이 한 곳만 모듈 이름(bakerydemo.locations.models.datetime)에 기댄다."""
    class FixedDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(year, month, day, hour, minute)
    return mock.patch("bakerydemo.locations.models.datetime", FixedDatetime)


# 2026-12-07 월 · 12-08 화 · 12-09 수 · 12-10 목
MON_10, TUE_10, WED_10, WED_23, THU_10 = (2026, 12, 7, 10), (2026, 12, 8, 10), (2026, 12, 9, 10), (2026, 12, 9, 23), (2026, 12, 10, 10)


class BakeryFeatureTests(TestCase):
    """예제 데이터를 한 번 넣고 K1–K42를 확인한다(각 테스트는 트랜잭션으로 되돌려진다)."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix="bakery-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media)
        cls._media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls._media_override.disable()
            shutil.rmtree(cls._media, ignore_errors=True)
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._media_override.disable()
            shutil.rmtree(cls._media, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        # load_initial_data와 같은 길: 그림 파일 복사 → 설치 때 생긴 기본 Site · Page 지우기 → fixture → 검색 색인
        with contextlib.redirect_stdout(io.StringIO()):
            call_command("load_initial_data")

    # ------------------------------------------------------------ 도구
    def page(self, url, status=200, **kwargs):
        response = self.client.get(url, **kwargs)
        self.assertEqual(response.status_code, status, f"{url} 상태 코드: 원본 {status} ↔ 지금 {response.status_code}")
        lines, links = read_page(response.content.decode("utf-8"))
        return response, lines, links

    def api(self, url, status=200):
        response = self.client.get(url)
        self.assertEqual(response.status_code, status, f"{url} 상태 코드: 원본 {status} ↔ 지금 {response.status_code}")
        return json.loads(response.content.decode("utf-8"))

    def assertListSame(self, what, expected, actual):
        self.assertEqual(list(actual), list(expected), f"{what}: 원본 {', '.join(map(str, expected))} ↔ 지금 {', '.join(map(str, actual))}")

    def between(self, lines, start, end=FOOTER):
        """start 줄 다음부터 end 줄 앞까지(화면의 한 구역)."""
        self.assertIn(start, lines, f"화면에 「{start}」 줄이 없다")
        i = lines.index(start) + 1
        j = lines.index(end, i) if end in lines[i:] else len(lines)
        return lines[i:j]

    def after_menu(self, lines):
        """위 메뉴(… Contact Us · About) 다음부터 아래쪽 글 앞까지 — 탭 제목에 든 같은 낱말과 헷갈리지 않게 ☰ 단추 뒤에서 찾는다."""
        self.assertIn("Toggle navigation", lines, "위 메뉴(☰ 단추)가 없다")
        start = lines.index("Toggle navigation")
        self.assertIn("About", lines[start:], "위 메뉴에 About이 없다")
        i = lines.index("About", start) + 1
        j = lines.index(FOOTER, i) if FOOTER in lines[i:] else len(lines)
        return lines[i:j]

    def only(self, lines, names):
        """줄 가운데 names에 든 것만 화면 순서대로."""
        return [line for line in lines if line in names]

    # ============================================================ 1. 메뉴 · 홈
    # K1 홈 화면이 열리고 제목이 보인다
    def test_k1_home_title(self):
        _, lines, _ = self.page("/")
        self.assertIn("Welcome to the Wagtail Bakery!", lines, "홈 제목: 원본 Welcome to the Wagtail Bakery!")
        self.assertListSame("탭 제목", ["Wagtail demo bakery", "Home"], lines[:2])

    # K2 위 메뉴가 여섯 화면을 차례로 보인다
    def test_k2_main_menu_order(self):
        _, _, links = self.page("/")
        expected = [("/", "The Wagtail Bakery"), ("/breads/", "Breads"), ("/locations/", "Locations"), ("/blog/", "Blog"),
                    ("/gallery/", "Gallery"), ("/contact-us/", "Contact Us"), ("/about/", "About")]
        menu = [link for link in links if link[1]][:7]
        self.assertListSame("위 메뉴(로고 + 여섯 항목)", expected, menu)

    # K3 메뉴의 여섯 화면이 모두 열린다
    def test_k3_menu_pages_open(self):
        _, _, links = self.page("/")
        menu = [href for href, text in links if text in ("Breads", "Locations", "Blog", "Gallery", "Contact Us", "About")][:6]
        self.assertListSame("메뉴 주소", ["/breads/", "/locations/", "/blog/", "/gallery/", "/contact-us/", "/about/"], menu)
        for url in menu:
            self.page(url)

    # K4 좁은 화면의 ☰ 단추가 메뉴를 펼친다
    def test_k4_mobile_menu_toggle(self):
        response, _, _ = self.page("/")
        html = response.content.decode("utf-8")
        button = re.search(r"<button[^>]*navbar-toggle[^>]*>", html)
        self.assertIsNotNone(button, "☰ 단추(navbar-toggle)가 없다")
        self.assertIn('data-toggle="collapse"', button.group(0), "☰ 단추: 원본 data-toggle=\"collapse\"")
        target = re.search(r'data-target="#([\w-]+)"', button.group(0))
        self.assertIsNotNone(target, "☰ 단추에 data-target이 없다")
        self.assertEqual(target.group(1), "main-navigation", f"☰ 단추가 펼칠 곳: 원본 #main-navigation ↔ 지금 #{target.group(1)}")
        self.assertIn('id="main-navigation"', html, "메뉴 id=\"main-navigation\"이 없다")
        scripts = re.findall(r'<script[^>]*src="/static/([^"]+)"', html)
        for script in ("js/jquery-1.12.4.min.js", "js/bootstrap.min.js"):
            self.assertIn(script, scripts, f"펼치는 스크립트: 원본 {script} ↔ 지금 {', '.join(scripts)}")
            self.assertIsNotNone(finders.find(script), f"정적 파일 {script}을 찾을 수 없다")

    # K5 홈 가운데 버튼이 소개 화면으로 간다
    def test_k5_home_button_to_about(self):
        _, _, links = self.page("/")
        self.assertIn(("/about/", "Learn more about Wagtail"), links, "홈 버튼: 원본 Learn more about Wagtail → /about/")

    # K6 홈 추천 구역에 빵 · 매장 · 블로그가 보인다
    def test_k6_home_featured_sections(self):
        _, lines, _ = self.page("/")
        section = self.between(lines, "Learn more about Wagtail")
        self.assertListSame("홈 추천 구역 빵", ["Anadama", "Anpan", "Appam", "Arepa"], self.only(section, BREAD_TITLES))
        self.assertListSame("홈 추천 구역 매장", ["Hof", "Reykjavik", "Vik"], self.only(section, LOCATION_TITLES))
        self.assertListSame("홈 추천 구역 블로그(트리 순서)", BLOG_TITLES, self.only(section, BLOG_TITLES))
        headings = self.only(section, ["Breads", "Locations", "Blog"])
        self.assertListSame("홈 추천 구역 제목", ["Breads", "Locations", "Blog"], headings)

    # K7 아래쪽 저작권 글과 링크 셋이 보인다
    def test_k7_footer(self):
        for url in ("/", "/blog/", "/breads/anadama-bread/"):
            _, lines, links = self.page(url)
            self.assertIn(FOOTER, lines, f"{url} 아래쪽 글: 원본 {FOOTER}")
            hrefs = [href for href, _ in links]
            for href in ("https://github.com/wagtail/wagtail", "https://twitter.com/wagtailcms", "https://wagtail.org/"):
                self.assertIn(href, hrefs, f"{url} 아래쪽 링크: 원본 {href}")

    # K8 하위 화면 위쪽에 경로가 보인다
    def test_k8_breadcrumb(self):
        _, lines, links = self.page("/blog/wild-yeast/")
        after_menu = self.after_menu(lines)
        self.assertListSame("경로 표시", ["Home", "Blog", "Tracking Wild Yeast"], after_menu[:3])
        self.assertIn(("/", "Home"), links, "경로 표시 Home → /")
        self.assertIn(("/blog/", "Blog"), links, "경로 표시 Blog → /blog/")

    # ============================================================ 2. 블로그
    # K9 블로그 글 목록이 게시일 최신순이다
    def test_k9_blog_index_newest_first(self):
        _, lines, _ = self.page("/blog/")
        expected = ["The Great Icelandic Baking Show", "Desserts with Benefits", "Bread and Circuses",
                    "The Joy of (Baking) Soda", "The Greatest Thing Since Sliced Bread", "Tracking Wild Yeast"]
        self.assertListSame("블로그 목록 순서", expected, self.only(lines, BLOG_TITLES))
        dates = [line for line in lines if line.endswith(" by")]
        self.assertListSame("블로그 목록 날짜", ["March 21, 2019 by", "Feb. 24, 2019 by", "Feb. 14, 2019 by",
                                         "Feb. 8, 2019 by", "Feb. 2, 2019 by", "Jan. 12, 2019 by"], dates)

    # K10 글 카드마다 날짜와 저자가 보인다
    def test_k10_blog_card_date_and_authors(self):
        _, lines, _ = self.page("/blog/")
        text = flat(lines)
        for card in ("The Great Icelandic Baking Show", "March 21, 2019 by Lightnin' Hopkins"), \
                    ("Desserts with Benefits", "Feb. 24, 2019 by Olivia Ava"), \
                    ("Bread and Circuses", "Feb. 14, 2019 by Olivia Ava"), \
                    ("The Joy of (Baking) Soda", "Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson"), \
                    ("The Greatest Thing Since Sliced Bread", "Feb. 2, 2019 by Roberta Johnson, Lightnin' Hopkins"), \
                    ("Tracking Wild Yeast", "Jan. 12, 2019 by Roberta Johnson"):
            self.assertRegex(text, re.escape(card[0]) + r" .*?" + re.escape(card[1]), f"{card[0]} 카드: 원본 「{card[1]}」")

    # K11 태그 단추 여덟 개가 가나다순이다
    def test_k11_blog_tag_buttons(self):
        _, _, links = self.page("/blog/")
        tags = ["baking", "dessert", "fermentation", "fire", "grain", "sandwich", "soda", "yeast"]
        found = [(href, text) for href, text in links if href and href.startswith("/blog/tags/")]
        self.assertListSame("태그 단추", [(f"/blog/tags/{t}", t) for t in tags], found)

    # K12 태그를 누르면 그 태그의 글만 남는다 (⚠ 순서는 트리 순서)
    def test_k12_blog_tag_filter(self):
        by_tag = {
            "baking": ["The Greatest Thing Since Sliced Bread"],
            "dessert": ["Desserts with Benefits"],
            "fermentation": ["Tracking Wild Yeast", "The Great Icelandic Baking Show"],
            "fire": ["Bread and Circuses"],
            "grain": ["The Great Icelandic Baking Show", "The Joy of (Baking) Soda"],
            "sandwich": ["The Greatest Thing Since Sliced Bread"],
            "soda": ["The Joy of (Baking) Soda"],
            "yeast": ["Tracking Wild Yeast", "Bread and Circuses", "The Joy of (Baking) Soda"],
        }
        for tag, titles in by_tag.items():
            _, lines, _ = self.page(f"/blog/tags/{tag}/")
            self.assertIn(f"Viewing all blog posts by {tag}", flat(lines), f"태그 {tag} 머리말: 원본 Viewing all blog posts by {tag}")
            self.assertListSame(f"태그 {tag}의 글", titles, self.only(lines, BLOG_TITLES))

    # K13 없는 태그는 목록으로 돌려보내고 알린다
    def test_k13_unknown_tag_redirects_with_message(self):
        response = self.client.get("/blog/tags/no-such-tag/")
        self.assertEqual(response.status_code, 302, f"없는 태그: 원본 302 ↔ 지금 {response.status_code}")
        self.assertEqual(response["Location"], "/blog/", f"없는 태그 이동: 원본 /blog/ ↔ 지금 {response['Location']}")
        _, lines, _ = self.page("/blog/")
        self.assertIn('There are no blog posts tagged with "no-such-tag"', lines, "알림: 원본 There are no blog posts tagged with \"no-such-tag\"")

    # K14 블로그 글에 저자 · 날짜 · 태그가 보인다
    def test_k14_blog_post_meta(self):
        _, lines, links = self.page("/blog/wild-yeast/")
        for value in ("Tracking Wild Yeast", "Roberta Johnson", "Jan. 12, 2019", "Tagged with:"):
            self.assertIn(value, lines, f"블로그 글: 원본 「{value}」")
        tags = [(href, text) for href, text in links if href and href.startswith("/blog/tags/")]
        self.assertListSame("글의 태그", [("/blog/tags/yeast", "yeast"), ("/blog/tags/fermentation", "fermentation")], tags)

    # ============================================================ 3. 빵
    # K15 빵 목록이 처음 게시 최신순이고 한 쪽에 12개까지다
    def test_k15_bread_index_order_and_pager(self):
        _, lines, _ = self.page("/breads/")
        self.assertListSame("빵 목록 순서", BREAD_TITLES, self.only(lines, BREAD_TITLES))
        self.assertIn("previous 1 (current) next", flat(lines), "쪽 넘김: 원본 previous 1 (current) next")

    # K16 빵 카드마다 원산지와 종류가 보인다
    def test_k16_bread_cards_origin_and_type(self):
        _, lines, _ = self.page("/breads/")
        text = flat(lines)
        cards = [
            "Bolani Origin Afghanistan Type Flatbread", "Black bread Origin Scandinavia Type Rye bread",
            "Bhakri Origin India Pakistan Type Unleavened Flatbread", "Bazin Origin Libya Type Unleavened bread",
            "Bammy Origin Jamaica Type Flatbread", "Baguette Origin France Type Yeast bread",
            "Bagel Origin Polish/Ashkenazi Jewish Type Yeast bread", "Arepa Origin South America (Northern) Type Cornbread",
            "Appam Origin India (Kerala) Sri Lanka Type Varies widely", "Anpan Origin Japan Type Sweet bun",
            "Anadama Origin United States (New England) Type Yeast bread",
        ]
        for card in cards:
            self.assertIn(card, text, f"빵 카드: 원본 「{card}」")

    # K17 빵 상세에 원산지와 종류가 보인다
    def test_k17_bread_detail(self):
        _, lines, _ = self.page("/breads/anadama-bread/")
        self.assertIn("Anadama", lines, "빵 상세 제목: 원본 Anadama")
        self.assertIn("Origin United States (New England) Type Yeast bread", flat(lines),
                      "빵 상세: 원본 Origin United States (New England) · Type Yeast bread")

    # ============================================================ 4. 매장
    # K18 매장 목록이 이름순이고 주소와 지도 링크가 있다
    def test_k18_location_index(self):
        _, lines, links = self.page("/locations/")
        self.assertListSame("매장 목록 순서", LOCATION_TITLES, self.only(lines, LOCATION_TITLES))
        text = flat(lines)
        for address in ("Akranes Skagabraut 43, 300 Akranes, Iceland Map", "Hof Hof 2, Lækjarhús, 785 Öræfi, Iceland Map",
                        "Höfn Hafnarbraut, 780 Höfn í Hornafirði, Iceland Map", "Reykjavik Laugavegur 36, 101 Reykjavík, Iceland Map",
                        "Selfoss Eyravegur, 800 Selfoss, Iceland Map", "Vik Klettsvegi 1, 870 Vík, Iceland Map"):
            self.assertIn(address, text, f"매장 주소: 원본 「{address}」")
        maps = [href for href, text in links if text == "Map"]
        expected = ["https://google.com/maps/?q=64.3214253,-22.0674947", "https://google.com/maps/?q=63.9095213,-16.7093877",
                    "https://google.com/maps/?q=64.2518583,-15.2037097", "https://google.com/maps/?q=64.144018, -21.950953",
                    "https://google.com/maps/?q=63.9375899, -21.0419085", "https://google.com/maps/?q=63.419061,-19.0064982"]
        self.assertListSame("지도 링크", expected, maps)

    # K19 매장 상세에 요일별 영업시간이 원본 꼴로 보인다
    def test_k19_location_opening_hours(self):
        hours = {
            "/locations/reykjavik/": "MON: 9 a.m. - 6 p.m. TUES: 9 a.m. - 8 p.m. WED: 6 a.m. - 6 p.m. THUR: 9 a.m. - 10 p.m. FRI: 9 a.m. - 6 p.m. SAT: 9 a.m. - 1 p.m. SUN: Closed",
            "/locations/new-york/": "MON: 8 a.m. - 6 p.m. TUES: 8 a.m. - 8 p.m. WED: 8 a.m. - 8 p.m. THUR: 8 a.m. - 5 p.m. FRI: 8 a.m. - 5 p.m. SAT: Closed SUN: Closed",
            "/locations/london/": "MON: 6 a.m. - 8 p.m. TUES: 5 a.m. - 9 p.m. WED: 8 a.m. - 6 p.m. THUR: 7 a.m. - 7 p.m. FRI: Closed SAT: 7 a.m. - 7 p.m. SUN: 9 a.m. - noon",
            "/locations/wellington/": "MON: 8 a.m. - 6 p.m. TUES: Closed WED: 9 a.m. - 6 p.m. THUR: 9 a.m. - 6 p.m. FRI: 9 a.m. - 6 p.m. SAT: 7 a.m. - 1 p.m. SUN: Closed",
            "/locations/akranes/": "MON: 9 a.m. - 6 p.m. TUES: 9 a.m. - 8 p.m. WED: 6 a.m. - 6 p.m. THUR: 9 a.m. - 10 p.m. FRI: 9 a.m. - 6 p.m. SAT: 9 a.m. - 1 p.m. SUN: Closed",
            "/locations/hofn/": "MON: 9 a.m. - 6 p.m. TUES: 9 a.m. - 8 p.m. WED: 6 a.m. - 6 p.m. THUR: 9 a.m. - 10 p.m. FRI: 9 a.m. - 6 p.m. SAT: 9 a.m. - 1 p.m. SUN: Closed",
        }
        for url, expected in hours.items():
            _, lines, _ = self.page(url)
            shown = flat(self.between(lines, "Opening hours", "Address"))
            self.assertEqual(shown, expected, f"{url} 영업시간: 원본 「{expected}」 ↔ 지금 「{shown}」")

    # K20 매장 상세에 영업 상태 문구가 보인다 (⚠ 화 · 목은 영업시간 안이어도 closed)
    def test_k20_location_open_status(self):
        open_text, closed_text = "This location is currently open", "Sorry, this location is currently closed"
        cases = [
            (MON_10, open_text, "월 10:00 (MON 9 a.m. - 6 p.m.)"),
            (WED_10, open_text, "수 10:00 (WED 6 a.m. - 6 p.m.)"),
            (WED_23, closed_text, "수 23:00 (영업시간 밖)"),
            (TUE_10, closed_text, "⚠ 화 10:00 (TUES 9 a.m. - 8 p.m. 안이지만 원본은 closed)"),
            (THU_10, closed_text, "⚠ 목 10:00 (THUR 9 a.m. - 10 p.m. 안이지만 원본은 closed)"),
        ]
        for when, expected, label in cases:
            with fixed_now(*when):
                _, lines, _ = self.page("/locations/reykjavik/")
            shown = [line for line in lines if line in (open_text, closed_text)]
            self.assertListSame(f"Reykjavik 영업 상태, {label}", [expected], shown)

    # K21 매장 주소(slug)와 이름이 원본 그대로다 (⚠ 어긋난 채로)
    def test_k21_location_slugs(self):
        for url, title in (("/locations/new-york/", "Hof"), ("/locations/london/", "Vik"), ("/locations/wellington/", "Selfoss"),
                           ("/locations/reykjavik/", "Reykjavik"), ("/locations/akranes/", "Akranes"), ("/locations/hofn/", "Höfn")):
            _, lines, _ = self.page(url)
            self.assertEqual(self.after_menu(lines)[2], title, f"{url} 매장 이름: 원본 {title}")

    # K22 매장 상세에 주소와 지도 자리가 있다
    def test_k22_location_address_and_map(self):
        response, lines, _ = self.page("/locations/reykjavik/")
        self.assertListSame("Reykjavik 주소", ["Laugavegur 36,", "101 Reykjavík,", "Iceland"], self.between(lines, "Address")[:3])
        self.assertIn('id="map"', response.content.decode("utf-8"), "지도 자리 id=\"map\"이 없다")

    # ============================================================ 5. 검색
    def search(self, query):
        _, lines, _ = self.page(f"/search/?q={query}")
        return self.between(lines, "Search results")

    # K23 검색하면 맞는 글 · 빵이 나온다
    def test_k23_search_bread(self):
        expected = ["You searched for “bread”", "Bread", "Bagel", "Bread", "Black bread",
                    "Blog post:", "Bread and Circuses", "Blog post:", "The Great Icelandic Baking Show",
                    "Blog post:", "The Joy of (Baking) Soda", "Blog post:", "The Greatest Thing Since Sliced Bread"]
        self.assertListSame("bread 검색 결과", expected, self.search("bread"))

    # K23 검색하면 맞는 글 · 빵이 나온다 — 위쪽 검색창의 주소(/search)는 /search/로 옮겨 간다
    def test_k23_search_slash_redirect(self):
        response = self.client.get("/search?q=bread")
        self.assertEqual(response.status_code, 301, f"/search?q=bread: 원본 301 ↔ 지금 {response.status_code}")
        self.assertEqual(response["Location"], "/search/?q=bread", f"이동할 곳: 원본 /search/?q=bread ↔ 지금 {response['Location']}")

    # K24 검색하면 매장도 나온다
    def test_k24_search_locations(self):
        expected = ["You searched for “Iceland”"] + [x for name in ("Hof", "Reykjavik", "Vik", "Selfoss", "Höfn", "Akranes")
                                                     for x in ("Location:", name)] + ["Blog post:", "The Great Icelandic Baking Show"]
        self.assertListSame("Iceland 검색 결과", expected, self.search("Iceland"))
        self.assertListSame("Akranes 검색 결과", ["You searched for “Akranes”", "Bread", "Bazin", "Location:", "Akranes"],
                            self.search("Akranes"))

    # K25 결과가 없거나 검색어가 없을 때의 문구
    def test_k25_search_empty(self):
        self.assertListSame("zzzz 검색 결과", ["No results found"], self.search("zzzz"))
        _, lines, _ = self.page("/search/")
        self.assertListSame("빈 검색", ["You didn’t search for anything!"], self.between(lines, "Search results"))

    # K26 검색 결과 머리말이 종류마다 다르다 (⚠ 빵만 콜론이 없다)
    def test_k26_search_result_labels(self):
        labels = sorted({line for line in self.search("bread") + self.search("Iceland") if line in ("Blog post:", "Location:", "Bread", "Bread:")})
        self.assertListSame("검색 결과 머리말", ["Blog post:", "Bread", "Location:"], labels)

    # ============================================================ 6. 문의
    # K27 문의 화면에 칸 다섯이 필수로 있다
    def test_k27_contact_form_fields(self):
        response, lines, _ = self.page("/contact-us/")
        self.assertIn("Contact Us", self.after_menu(lines), "문의 화면 제목: 원본 Contact Us")
        self.assertIn("Subject * Your Name * Your Email * Purpose * Comment Question Feedback Body *", flat(lines),
                      "문의 칸: 원본 Subject · Your Name · Your Email · Purpose(Comment / Question / Feedback) · Body, 모두 *")
        html = response.content.decode("utf-8")
        self.assertRegex(html, r'<input[^>]*type="email"[^>]*name="your_email"', "Your Email 칸이 email 꼴이 아니다")
        self.assertRegex(html, r'<textarea[^>]*name="body"', "Body 칸이 여러 줄이 아니다")
        required = re.findall(r'<(?:input|textarea)[^>]*name="(subject|your_name|your_email|body)"[^>]*\brequired\b', html)
        self.assertListSame("필수 칸", ["subject", "your_name", "your_email", "body"], required)

    CONTACT = {"subject": "Hello", "your_name": "Tester", "your_email": "tester@example.com",
               "purpose": "Question", "body": "Is the bakery open on Sunday?"}

    def submissions(self):
        return apps.get_model("wagtailforms", "FormSubmission").objects.count()

    # K28 문의를 보내면 감사 화면이 뜬다
    def test_k28_contact_thanks(self):
        response = self.client.post("/contact-us/", self.CONTACT)
        self.assertEqual(response.status_code, 200, f"문의 보내기: 원본 200 ↔ 지금 {response.status_code}")
        lines, _ = read_page(response.content.decode("utf-8"))
        self.assertIn("Thanks!", lines, "감사 화면: 원본 Thanks!")
        self.assertIn("We've received your message and will get back to you shortly.", lines,
                      "감사 글: 원본 We've received your message and will get back to you shortly.")

    # K29 보낸 문의가 기록되고 메일이 나간다
    def test_k29_contact_saved_and_mailed(self):
        before = self.submissions()
        self.client.post("/contact-us/", self.CONTACT)
        self.assertEqual(self.submissions() - before, 1, f"문의 기록 증가: 원본 1건 ↔ 지금 {self.submissions() - before}건")
        self.assertEqual(len(mail.outbox), 1, f"보낸 메일: 원본 1통 ↔ 지금 {len(mail.outbox)}통")
        self.assertEqual(mail.outbox[0].to, ["us@example.com"], f"받는 곳: 원본 us@example.com ↔ 지금 {mail.outbox[0].to}")
        self.assertEqual(mail.outbox[0].subject, "Contact message from Wagtail Demo site",
                         f"메일 제목: 원본 Contact message from Wagtail Demo site ↔ 지금 {mail.outbox[0].subject}")

    # K30 필수 칸이 비면 감사 화면이 뜨지 않는다
    def test_k30_contact_required_field_missing(self):
        before = self.submissions()
        response = self.client.post("/contact-us/", dict(self.CONTACT, body=""))
        self.assertEqual(response.status_code, 200, f"빈 칸으로 보내기: 원본 200 ↔ 지금 {response.status_code}")
        lines, _ = read_page(response.content.decode("utf-8"))
        self.assertNotIn("Thanks!", lines, "필수 칸이 비었는데 감사 화면이 떴다")
        self.assertIn("Subject * Your Name * Your Email * Purpose *", flat(lines), "문의 화면이 다시 나오지 않았다")
        self.assertEqual(self.submissions() - before, 0, f"문의 기록 증가: 원본 0건 ↔ 지금 {self.submissions() - before}건")
        self.assertEqual(len(mail.outbox), 0, f"보낸 메일: 원본 0통 ↔ 지금 {len(mail.outbox)}통")

    # ============================================================ 7. 그 밖의 화면
    # K31 갤러리에 그림 11장과 설명이 보인다
    def test_k31_gallery(self):
        response, lines, _ = self.page("/gallery/")
        expected = ["Breads 1", "Breads 2", "Breads 3", "Breads 4", "Breads 5", "Breads 6",
                    "Yeast", "Bedouins", "Ølandshvedebrød", "Soda Bread", "Sandwich Bread"]
        shown = self.between(lines, "Some of our best-baked images, from around the world.")
        self.assertListSame("갤러리 그림 설명", expected, shown)
        images = re.findall(r"<img[^>]*src=\"/media/images/", response.content.decode("utf-8"))
        self.assertEqual(len(images), 11, f"갤러리 그림: 원본 11장 ↔ 지금 {len(images)}장")

    # K32 소개 화면이 열린다
    def test_k32_about(self):
        _, lines, _ = self.page("/about/")
        self.assertListSame("소개 화면 경로와 제목", ["Home", "About", "About"], self.after_menu(lines)[:3])

    # K33 없는 주소는 404 화면이다
    def test_k33_not_found(self):
        _, lines, _ = self.page("/no-such-page/", status=404)
        self.assertIn("Page not found", lines, "404 화면: 원본 Page not found")
        self.assertIn(FOOTER, lines, "404 화면도 사이트 꼴(아래쪽 글)로 나온다")

    # K34 사이트맵이 열린다
    def test_k34_sitemap(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200, f"/sitemap.xml: 원본 200 ↔ 지금 {response.status_code}")
        locs = re.findall(r"<loc>([^<]+)</loc>", response.content.decode("utf-8"))
        self.assertEqual(len(locs), 30, f"사이트맵 주소: 원본 30개 ↔ 지금 {len(locs)}개")

    # ============================================================ 8. 외부 연동 API
    LIST_META = ["type", "detail_url", "html_url", "slug", "first_published_at", "locale"]

    # K35 API 페이지 목록의 수와 꼴
    def test_k35_api_pages_list(self):
        data = self.api("/api/v2/pages/")
        self.assertListSame("API 최상위 키", ["meta", "items"], list(data))
        self.assertEqual(data["meta"]["total_count"], 30, f"API total_count: 원본 30 ↔ 지금 {data['meta']['total_count']}")

    # K36 API 목록 항목의 키
    def test_k36_api_list_item_keys(self):
        data = self.api("/api/v2/pages/")
        for item in data["items"]:
            self.assertListSame(f"API 항목 {item['id']}의 키", ["id", "meta", "title"], list(item))
            self.assertListSame(f"API 항목 {item['id']}의 meta 키", self.LIST_META, list(item["meta"]))

    # K37 API 첫 항목의 값 (⚠ html_url은 Site 설정의 127.0.0.1:8000)
    def test_k37_api_first_item(self):
        first = self.api("/api/v2/pages/")["items"][0]
        expected = {"id": 60, "title": "Welcome to the Wagtail Bakery!", "type": "base.HomePage", "slug": "home",
                    "first_published_at": "2019-02-10T16:24:31.388000Z", "locale": "en",
                    "html_url": "http://127.0.0.1:8000/", "detail_url": "http://127.0.0.1:8000/api/v2/pages/60/"}
        shown = {"id": first["id"], "title": first["title"], **first["meta"]}
        for key, value in expected.items():
            self.assertEqual(shown.get(key), value, f"API 첫 항목 {key}: 원본 {value} ↔ 지금 {shown.get(key)}")

    # K38 API 페이지 상세의 키
    def test_k38_api_page_detail_keys(self):
        data = self.api("/api/v2/pages/62/")
        self.assertListSame("API 상세 키", ["id", "meta", "title"], list(data))
        expected = ["type", "detail_url", "html_url", "slug", "show_in_menus", "seo_title", "search_description",
                    "first_published_at", "alias_of", "parent", "locale"]
        self.assertListSame("API 상세 meta 키", expected, list(data["meta"]))
        self.assertEqual(data["meta"]["parent"]["id"], 61, f"API 상세 parent: 원본 61 ↔ 지금 {data['meta']['parent']['id']}")

    # K39 API 거르기와 오류 응답
    def test_k39_api_filter_and_error(self):
        data = self.api("/api/v2/pages/?type=blog.BlogPage")
        self.assertEqual(data["meta"]["total_count"], 6, f"type=blog.BlogPage: 원본 6건 ↔ 지금 {data['meta']['total_count']}건")
        error = self.api("/api/v2/pages/?fields=date_published", status=400)
        self.assertEqual(error, {"message": "unknown fields: date_published"}, f"오류 응답: 원본 unknown fields: date_published ↔ 지금 {error}")

    # K40 API 그림 · 문서 목록
    def test_k40_api_images_documents(self):
        images = self.api("/api/v2/images/")
        self.assertEqual(images["meta"]["total_count"], 37, f"/api/v2/images/: 원본 37장 ↔ 지금 {images['meta']['total_count']}장")
        documents = self.api("/api/v2/documents/")
        self.assertEqual(documents["meta"]["total_count"], 0, f"/api/v2/documents/: 원본 0건 ↔ 지금 {documents['meta']['total_count']}건")

    # ============================================================ 9. 데이터
    # K41 예제 데이터를 넣은 DB의 수
    def test_k41_data_counts(self):
        for label, model, expected in (("페이지", ("wagtailcore", "Page"), 31), ("이미지", ("wagtailimages", "Image"), 37),
                                       ("문의 기록", ("wagtailforms", "FormSubmission"), 1)):
            count = apps.get_model(*model).objects.count()
            self.assertEqual(count, expected, f"{label} 수: 원본 {expected}개 ↔ 지금 {count}개")

    # K42 본문(StreamField)이 화면에 그대로 나온다
    def test_k42_body_text_matches_original(self):
        expected = json.loads((EXPECTED / "k42_page_text.json").read_text(encoding="utf-8"))
        for url, original in expected["pages"].items():
            with fixed_now(*WED_10):
                _, lines, _ = self.page(url)
            now = flat(self.after_menu(lines))
            if now != original:
                at = next((i for i, (a, b) in enumerate(zip(original, now)) if a != b), min(len(original), len(now)))
                self.fail(f"{url} 화면 글자: {at}번째 글자부터 다르다 — 원본 「…{original[max(0, at - 40):at + 60]}…」 ↔ 지금 「…{now[max(0, at - 40):at + 60]}…」")
