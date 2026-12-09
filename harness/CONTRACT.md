# 검증 기준 — bakerydemo를 Wagtail 8.1 · Django 6 · Python 3.12로 올린다

- 검증 기준이란 두 목록이다.
  - 올리기 전후에 바뀌면 안 되는 기능: 회귀 테스트가 「지킬 기능」 표를 검사한다
  - 올리기가 끝났다고 볼 조건: 목표 판 테스트가 「목표 판」 표를 검사한다
- 평가 방식은 모듈 실습 앱(`..\..\module\app\harness\`, `CONTRACT-1.md`)을 인용해 이 저장소에 맞게 옮겼다. 달라진 곳은 `harness/README.md` 「모듈 앱과 다른 점」에 있다.
- 요청: `notes/request.md` · 체크리스트: `notes/keep.md`(K1–K42) · 차이 분석: `notes/gap.md` · 풀 문제: `notes/problems.md`(PR1–PR13)
- 테스트가 「맞다」고 볼 값은 **2022 원본(태그 `legacy-start` + `.venv`)이 실제로 낸 값**이다(특성 테스트). 업무 규칙으로 계산한 값이 아니다. 원본의 버그도 그대로 기대값이다(⚠ 표시).
- 표의 번호(K12 · V3 …)는 「기능 한 줄 → 테스트(`test_k12_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 목표 · 지킬 기능 · 목표 판 · 변경 범위 | 검증 기준을 세울 때(올리기 전) | 사람이 정하고 Claude가 받아 적는다 |
| 지킬 기능 표의 「테스트 데이터」 칸 확정, 영향 범위 표의 마지막 칸 | 「기능 고정」 단계 | Claude(사람이 쓰기 확인 창에서 확인) |
| 비교표 | 「기능 고정」 끝(원본 칸) · 「한 번에 올리기」 끝(올린 뒤 칸) | Claude가 검사 출력에서 옮긴다 |

## 목표

- Wagtail 8.1.x · Django 6.x · Python 3.12.x로 돈다. 새 가상환경은 `.venv312`이고, 원본 `.venv`는 그대로 둔다.
- 유저 화면과 외부 연동 API(`/api/v2/`)가 그대로다. 관리 화면(`/admin/`)은 범위 밖이다.
- 실제 DB(`bakerydemodb`)를 올린 뒤에도 데이터가 그대로다.

## 변경 범위

`check.py --label after`의 [범위]가 아래 두 줄을 기계로 읽는다. 백틱 안의 경로와 `*` 무늬만 쓴다.

- 바꿀 파일(올리기에서 고쳐도 되는 곳): `requirements/base.txt` `requirements.txt` `runtime.txt` `.gitignore` `bakerydemo/__init__.py` `bakerydemo/urls.py` `bakerydemo/api.py` `bakerydemo/wsgi.py` `bakerydemo/settings/__init__.py` `bakerydemo/settings/base.py` `bakerydemo/settings/dev.py` `bakerydemo/base/*` `bakerydemo/blog/*` `bakerydemo/breads/*` `bakerydemo/locations/*` `bakerydemo/search/*` `bakerydemo/templates/*` `bakerydemo/static/css/*` `bakerydemo/static/fonts/*`
- 건드리지 않을 파일(바뀌면 [범위] 실패): `bakerydemo/settings/production.py` `requirements/production.txt` `bakerydemo/static/js/*` `bakerydemo/base/fixtures/media/*` `manage.py` `Dockerfile` `docker-compose.yml` `Procfile` `app.json` `.travis.yml` `Vagrantfile` `vagrant/*`
- 언제나 그대로(베이스라인 태그 뒤 바뀌면 [범위] 실패): `tests/`(테스트 · 기대값 `tests/expected/`) · `harness/`(검증 도구 · 이 문서)
- 보지 않는 곳(언제든 바뀌어도 된다): `notes/` · `.claude/` · `CLAUDE.md` · `AGENTS.md`
- `bakerydemo/base/fixtures/bakerydemo.json`(예제 데이터)은 「바꿀 파일」에 든다. 다만 고치면 기대값의 근거가 바뀌므로 **고치기 전에 사람에게 묻는다**(PR13).

## 지킬 기능 (회귀 테스트: 올리기 전후 모두 통과)

- 테스트 데이터는 원본과 같은 예제 데이터다. `bakerydemo/base/fixtures/bakerydemo.json`을 테스트 DB에 넣는다. 데이터를 받아 오는 길은 `load_initial_data`와 같다.
- 시각에 따라 바뀌는 값(K20)은 시각을 고정한다.
- 「원본이 낸 값」은 2026-12-09에 원본 서버에서 직접 확인한 값이다. 근거는 `notes/keep.md`에 있다.
  - K28–K30(문의 보내기)은 실제 DB를 바꾸지 않으려고 원본 서버에는 보내지 않았다. 「기능 고정」 단계에서 원본(`.venv`)으로 테스트 DB에 보내 표의 값을 확정했다(2026-12-09, 테스트 통과).
  - K20만 구현 이름에 기댄다: 시각을 바꿀 다른 길이 없어 `bakerydemo.locations.models.datetime`을 바꿔 끼운다. 올리며 이 줄이 바뀌면 K20이 실패하고, 그때 사람이 정한다.
  - K15의 「한 쪽에 12개까지」는 예제 데이터가 11개라 확인하지 못한다. 순서와 쪽 넘김 글만 본다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 테스트 데이터 | 원본이 낸 값 (기대값) |
|---|---|---|---|
| K1 | 홈 화면이 열리고 제목이 보인다 | 예제 데이터 | `/` 200, 제목 「Welcome to the Wagtail Bakery!」, 탭 제목 「Wagtail demo bakery Home」 |
| K2 | 위 메뉴가 여섯 화면을 차례로 보인다 | 예제 데이터 | Breads `/breads/` · Locations `/locations/` · Blog `/blog/` · Gallery `/gallery/` · Contact Us `/contact-us/` · About `/about/`, 로고 → `/` |
| K3 | 메뉴의 여섯 화면이 모두 열린다 | 예제 데이터 | 여섯 주소 모두 200 |
| K4 | 좁은 화면의 ☰ 단추가 메뉴를 펼친다 | 예제 데이터 | 단추 `navbar-toggle`의 `data-toggle="collapse"` · `data-target="#main-navigation"`이 메뉴 `id="main-navigation"`을 가리키고, 펼치는 스크립트 둘을 불러온다(동작은 브라우저에서 사람이 본다) |
| K5 | 홈 가운데 버튼이 소개 화면으로 간다 | 예제 데이터 | 「Learn more about Wagtail」 → `/about/` |
| K6 | 홈 추천 구역에 빵 · 매장 · 블로그가 보인다 | 예제 데이터 | Breads: Anadama, Anpan, Appam, Arepa / Locations: Hof, Reykjavik, Vik / Blog: 글 6개(목록 순서 K9와 다름 — 트리 순서) |
| K7 | 아래쪽 저작권 글과 링크 셋이 보인다 | 예제 데이터 | 「Copyright The Wagtail Bakery, 2019. All rights reserved.」, github.com/wagtail/wagtail · twitter.com/wagtailcms · wagtail.org |
| K8 | 하위 화면 위쪽에 경로가 보인다 | `/blog/wild-yeast/` | Home › Blog › Tracking Wild Yeast |
| K9 | 블로그 글 목록이 게시일 최신순이다 | 예제 데이터 | Icelandic Baking Show(March 21, 2019) · Desserts with Benefits · Bread and Circuses · Joy of (Baking) Soda · Sliced Bread · Tracking Wild Yeast(Jan. 12, 2019) |
| K10 | 글 카드마다 날짜와 저자가 보인다 | 예제 데이터 | 예: 「Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson」 |
| K11 | 태그 단추 여덟 개가 가나다순이다 | 예제 데이터 | baking, dessert, fermentation, fire, grain, sandwich, soda, yeast — 링크 `/blog/tags/<태그>` |
| K12 | 태그를 누르면 그 태그의 글만 남는다 | 태그 여덟 개 모두 | yeast → Tracking Wild Yeast, Bread and Circuses, Joy of (Baking) Soda 외 `notes/keep.md` K12의 표. 「Viewing all blog posts by yeast」. ⚠ 순서는 트리 순서 |
| K13 | 없는 태그는 목록으로 돌려보내고 알린다 | `/blog/tags/no-such-tag/` | `/blog/`로 302, 알림 「There are no blog posts tagged with "no-such-tag"」 |
| K14 | 블로그 글에 저자 · 날짜 · 태그가 보인다 | `/blog/wild-yeast/` | Roberta Johnson · Jan. 12, 2019 · 「Tagged with:」 yeast, fermentation |
| K15 | 빵 목록이 처음 게시 최신순이고 한 쪽에 12개까지다 | 예제 데이터 | Bolani … Anadama 11개, 쪽 넘김 「previous 1 next」 |
| K16 | 빵 카드마다 원산지와 종류가 보인다 | 예제 데이터 | Bolani: Afghanistan · Flatbread, Bagel: Polish/Ashkenazi Jewish · Yeast bread, Appam: India (Kerala) Sri Lanka · Varies widely 외 11개 모두 |
| K17 | 빵 상세에 원산지와 종류가 보인다 | `/breads/anadama-bread/` | Anadama · Origin United States (New England) · Type Yeast bread |
| K18 | 매장 목록이 이름순이고 주소와 지도 링크가 있다 | 예제 데이터 | Akranes, Hof, Höfn, Reykjavik, Selfoss, Vik / Map → `https://google.com/maps/?q=<위경도>` |
| K19 | 매장 상세에 요일별 영업시간이 원본 꼴로 보인다 | 매장 여섯 곳 | 예: Reykjavik MON 9 a.m. - 6 p.m. … SAT 9 a.m. - 1 p.m. · SUN Closed, Vik SUN 9 a.m. - noon |
| K20 | 매장 상세에 영업 상태 문구가 보인다 | 시각 고정: 수요일 10:00(Reykjavik 영업 중) · 수요일 23:00 · ⚠ 화요일 10:00 | 「This location is currently open」 / 「Sorry, this location is currently closed」 / ⚠ 화요일은 영업시간 안이어도 closed(`TUE` ≠ `TUES`) |
| K21 | 매장 주소(slug)와 이름이 원본 그대로다 | 예제 데이터 | ⚠ `/locations/new-york/` = Hof, `/locations/london/` = Vik, `/locations/wellington/` = Selfoss |
| K22 | 매장 상세에 주소와 지도 자리가 있다 | 예제 데이터 | 「Address」 아래 주소, `id="map"` |
| K23 | 검색하면 맞는 글 · 빵이 나온다 | `q=bread` | 「You searched for “bread”」, Bread Bagel · Bread Black bread · Blog post: Bread and Circuses · Icelandic Baking Show · Joy of (Baking) Soda · Sliced Bread. `/search?q=` → `/search/?q=` 301 |
| K24 | 검색하면 매장도 나온다 | `q=Iceland` · `q=Akranes` | Location 6개 + Blog post: Icelandic Baking Show / Bread Bazin · Location: Akranes |
| K25 | 결과가 없거나 검색어가 없을 때의 문구 | `q=zzzz` · 빈 검색 | 「No results found」 / 「You didn’t search for anything!」 |
| K26 | 검색 결과 머리말이 종류마다 다르다 | `q=bread` | 「Blog post:」 · 「Location:」 · ⚠ 「Bread」(콜론 없음) |
| K27 | 문의 화면에 칸 다섯이 필수로 있다 | 예제 데이터 | Subject · Your Name · Your Email(email) · Purpose(Comment / Question / Feedback) · Body(여러 줄), 모두 `*` |
| K28 | 문의를 보내면 감사 화면이 뜬다 | 다섯 칸을 채운 POST | 「Thanks!」 · 「We've received your message and will get back to you shortly.」 |
| K29 | 보낸 문의가 기록되고 메일이 나간다 | K28과 같은 POST | 문의 기록 1건 증가, 받는 곳 us@example.com · 제목 「Contact message from Wagtail Demo site」 메일 1통 |
| K30 | 필수 칸이 비면 감사 화면이 뜨지 않는다 | Body를 비운 POST | 감사 화면 대신 문의 화면, 문의 기록 증가 0 |
| K31 | 갤러리에 그림 11장과 설명이 보인다 | 예제 데이터 | Breads 1 … Breads 6, Yeast, Bedouins, Ølandshvedebrød, Soda Bread, Sandwich Bread |
| K32 | 소개 화면이 열린다 | 예제 데이터 | `/about/` 200, 제목 「About」 |
| K33 | 없는 주소는 404 화면이다 | `/no-such-page/` | 404, 「Page not found」 · 「Sorry, this page could not be found.」, 사이트 꼴(아래쪽 글) 그대로. 테스트는 `DEBUG=False`로 돈다(「Page not found (404)」는 `DEBUG=True`의 Django 디버그 화면) |
| K34 | 사이트맵이 열린다 | 예제 데이터 | `/sitemap.xml` 200, 공개 페이지 주소 30개 |
| K35 | API 페이지 목록의 수와 꼴 | 예제 데이터 | `/api/v2/pages/` 200, 최상위 키 `meta` · `items`, `total_count` 30 |
| K36 | API 목록 항목의 키 | 예제 데이터 | 항목 키 `id` · `meta` · `title`, meta 키 `type` · `detail_url` · `html_url` · `slug` · `first_published_at` · `locale` |
| K37 | API 첫 항목의 값 | 예제 데이터 | id 60 · type base.HomePage · slug home · first_published_at 2019-02-10T16:24:31.388000Z · locale en · ⚠ html_url `http://127.0.0.1:8000/` |
| K38 | API 페이지 상세의 키 | `/api/v2/pages/62/` | 키 `id` · `meta` · `title`, meta에 `show_in_menus` · `seo_title` · `search_description` · `alias_of` · `parent` 추가 |
| K39 | API 거르기와 오류 응답 | `?type=blog.BlogPage` · `?fields=date_published` | 6건 / 400 「unknown fields: date_published」 |
| K40 | API 그림 · 문서 목록 | 예제 데이터 | `/api/v2/images/` total 37 · `/api/v2/documents/` total 0 |
| K41 | 예제 데이터를 넣은 DB의 수 | 예제 데이터 | 페이지 31 · 이미지 37 · 문의 기록 1 |
| K42 | 본문(StreamField)이 화면에 그대로 나온다 | `/blog/wild-yeast/` · `/about/` | 본문 첫 문단 글자가 원본과 같다(기대값 파일) |

## 목표 판 (목표 판 테스트: 올리기 전에는 실패가 정상, 올린 뒤 통과)

모듈 앱의 「재현 테스트」 자리다. 원본(`.venv`)에서는 실패하고, 올린 뒤(`.venv312`)에서는 통과해야 한다.

| 번호 | 목표 (한 줄) | 확인하는 것 | 통과 조건 |
|---|---|---|---|
| V1 | Python 3.12로 돈다 | `sys.version_info` | 3.12.x |
| V2 | Django 6으로 돈다 | `django.VERSION` | 6.x |
| V3 | Wagtail 8.1로 돈다 | `wagtail.__version__` | 8.1.x |
| V4 | 설치된 패키지끼리 충돌이 없다 | `python -m pip check` | 종료 코드 0 |
| V5 | Django 점검과 마이그레이션이 깨끗하다 | `manage.py check` · `makemigrations --check --dry-run` | 오류 0, 새 마이그레이션 없음 |
| V6 | 지원이 끝난 경로를 앱 코드가 쓰지 않는다 | `bakerydemo/` 아래 `.py`(마이그레이션 포함)에서 `wagtail.core` · `edit_handlers` · `StreamFieldPanel` · `ImageChooserPanel` · `SnippetChooserPanel` · `contrib.modeladmin` · `wagtail.search.models import Query` 찾기 | 0줄 |

## 실제 DB 측정 (`harness/measure.py` — 완료 조건 3)

- 올리기 전: `.\.venv\Scripts\python.exe harness\check.py --label before`
- 올린 뒤: `.\.venv312\Scripts\python.exe harness\check.py --label after`
- 같아야 하는 것:
  - 페이지 · 공개 페이지 · 이미지 · 문서 · 문의 기록 · 검색어 기록 · 스니펫 · 영업시간 줄 · 태그의 수
  - API total_count
  - API 응답 해시(목록 · 상세 · 그림)
- rendition 수는 참고만 한다.
- 해시가 다르면 어느 키나 값이 달라졌는지 사람이 원문을 보고 정한다. 받아들일지는 `notes/decisions.md`에 적는다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

`notes/gap.md`의 줄에서 옮겼다. 마지막 칸은 「기능 고정」 단계에 채운다.

| 바꿀 코드 (파일) | 영향을 받는 기능 | 근거 (gap 줄) | 실행하는 테스트 |
|---|---|---|---|
| `requirements/base.txt` | 전부 (설치) | P1 · P2 · P3 · P5 · P6 | V1–V4 (`test_v1`–`test_v4`), 설치가 깨지면 K 전부 |
| 앱 코드 · 마이그레이션의 `wagtail.core` · `edit_handlers` · 패널 | 전부 (불러오기) | C1 · C2 · C3 · S3 | V5 · V6, K1–K42 전부(모든 화면을 연다) |
| `settings/base.py` · `wagtailfontawesome` 처리 · `templates/includes/head.html` | 아래쪽 · 경로 아이콘 (K7 · K8) | P4 · T1 | K7(세 화면의 아래쪽 글 · 링크) · K8 · K4(같은 `head`의 스크립트). 아이콘 모양은 사람이 본다 |
| `base/wagtail_hooks.py` (modeladmin) | 전부 (불러오기) · 관리 화면 메뉴(범위 밖) | C4 | V5 · V6 · K1–K42(훅 파일을 못 불러오면 모든 화면이 깨진다) |
| `search/views.py` (`Query`) · `settings/base.py`의 `INDEX` | 검색 (K23–K26) | C5 · S2 · D5 | K23 · K24 · K25 · K26 |
| `settings/base.py`의 `USE_L10N` | 날짜 · 시간 표시 꼴 (K9 · K10 · K14 · K19) | S1 | K9 · K10 · K14 · K19 · K42(본문 화면의 날짜 · 시간) |
| `base/fixtures/bakerydemo.json`의 `wagtailsearch.query` · `wagtailcore.grouppagepermission`(`permission_type`) | 테스트 데이터 넣기 · `load_initial_data` (K1–K42 전부의 전제) | D6 · `notes/analysis.md` PR13 | K41(수) · 모든 K(테스트 DB를 못 만들면 전부 실패) |
| 실제 DB 마이그레이션 (검색어 기록 11행 · 일별 기록 12행은 옮겨지지 않고 지워진다 — `notes/analysis.md` PR6) | 데이터 (K41) · API (K35–K40) | D1 · D2 · D3 · D4 | measure 비교(실제 DB) · K35–K41(테스트 DB) |

## 비교표 — 원본이 낸 값과 올린 뒤의 값 (검사 출력에서 옮긴다)

| 번호 | 원본(`.venv`) | 올린 뒤(`.venv312`) | 같나 | 뜻 |
|---|---|---|---|---|
| K1–K42 | `[회귀 테스트] 42개 중 42개 통과` (2026-12-09) | (「한 번에 올리기」 끝에 채운다) | | 표의 기대값이 원본에서 모두 나온다 |
| 뮤테이션 | `=> 17개 중 17개 잡았다` | | | 일부러 넣은 버그 17개를 테스트가 모두 잡는다 |
| V1 | Python 3.10.22 | | | 실패가 정상 |
| V2 | Django 4.0.10 | | | 실패가 정상 |
| V3 | Wagtail 2.16.3 | | | 실패가 정상 |
| V4 | 종료 코드 1(`.venv`에 pip이 없다) | | | 실패가 정상 |
| V5 | `makemigrations --check` 종료 코드 1 — 원본에 이미 `blog` 앱의 빠진 마이그레이션이 있다 | | | 올릴 때 마이그레이션을 더해야 한다 |
| V6 | 84줄 | | | 실패가 정상 |
| 측정 | `harness/results/measure-before.json` | `harness/results/measure-after.json` | | |

## 테스트 작성 규칙

- 테스트 파일
  - `tests/test_features.py`: 회귀, K번호
  - `tests/test_target.py`: 목표 판, V번호
  - `tests/__init__.py`
  - 기대값 파일: `tests/expected/`
- 검사 도구는 이 이름만 찾는다.
- 테스트 이름은 이 문서의 번호로 시작한다(`test_k12_…` · `test_v3_…`). 한 번호에 테스트가 여럿이어도 된다.
- 확인은 유저가 보는 글 · 순서 · 링크로 한다. HTML의 세부(클래스 이름 등)에 기대지 않는다. K4만 예외로, 단추와 메뉴의 연결을 본다.
- 실패 메시지에는 원본 값과 지금 값을 함께 적는다. 예: 「원본 Bolani, Black bread, … ↔ 지금 Anadama, Anpan, …」.
- 테스트는 두 가상환경에서 모두 불러와져야 한다. 예를 들어 `wagtail.core`와 `wagtail`을 직접 불러오지 말고, 화면과 API의 응답만 본다.

## 하지 말 것

- 베이스라인 태그(`baseline`) 뒤에 테스트 · 기대값 · 검증 도구 · 이 문서를 고치는 것
- 원본 버그(⚠)를 고치는 것
- 원본 `.venv`와 태그 `legacy-start`를 바꾸는 것
- 백업(`..\bakerydemodb.before`) 없이 실제 DB를 migrate하는 것
