# 지킬 기능 체크리스트

- 기준: 2022 원본(태그 `legacy-start`, `.venv` = Python 3.10.22 · Django 4.0.10 · Wagtail 2.16.3)
- 확인한 때: 2026-12-09(수) 오후, 원본 서버 `runserver 8041`에 HTTP 요청을 보내 확인했다
- 꼴: 한 줄은 「유저가 하는 일 → 보이는 결과」이고, 줄 끝의 값은 원본이 실제로 낸 값이다. 기능 고정 단계에서 한 줄이 테스트 하나가 된다
- 「⚠ 원본 버그」는 고치지 않고 지킨다. 표시만 해 둔다
- 「브라우저 확인 필요」는 HTTP 응답만으로 확인할 수 없는 줄이다. 내가 브라우저에서 직접 본다

## 1. 메뉴 · 홈 (요청: 메뉴)

- K1 홈 `/`을 연다 → 제목 `Welcome to the Wagtail Bakery!`, 탭 제목 `Wagtail demo bakery Home`이 보인다
- K2 위 메뉴를 본다 → 순서대로 `Breads /breads/` · `Locations /locations/` · `Blog /blog/` · `Gallery /gallery/` · `Contact Us /contact-us/` · `About /about/`, 로고 `The Wagtail Bakery` → `/`
- K3 메뉴 항목을 누른다 → 여섯 화면이 모두 200으로 열린다
- K4 창을 좁히고 ☰를 누른다 → 메뉴가 펼쳐지고, 다시 누르면 접힌다(`button.navbar-toggle` → `#main-navigation`). 지금은 `jquery-1.12.4.min.js` + `bootstrap.min.js`가 이 동작을 한다 — **브라우저 확인 필요**
- K5 홈 가운데 버튼 `Learn more about Wagtail`을 누른다 → `/about/`
- K6 홈 추천 구역 → 제목 `Breads` · `Locations` · `Blog` 아래에 `Anadama, Anpan, Appam, Arepa` / `Hof, Reykjavik, Vik` / `Tracking Wild Yeast, Bread and Circuses, The Great Icelandic Baking Show, The Joy of (Baking) Soda, The Greatest Thing Since Sliced Bread, Desserts with Benefits`가 보인다
- K7 어느 화면이든 아래쪽 → `Copyright The Wagtail Bakery, 2019. All rights reserved.`와 GitHub · Twitter · wagtail.org 아이콘 링크 셋이 보인다. 아이콘은 FontAwesome 글꼴로 그린다 — 아이콘 모양은 **브라우저 확인 필요**
- K8 하위 화면(예: 블로그 글)에서 위쪽 경로 표시 → `Home › Blog › Tracking Wild Yeast`

## 2. 블로그 (요청: 블로그)

- K9 `/blog/`을 연다 → 글 6개가 게시일 최신순으로: `The Great Icelandic Baking Show`(March 21, 2019) · `Desserts with Benefits`(Feb. 24, 2019) · `Bread and Circuses`(Feb. 14, 2019) · `The Joy of (Baking) Soda`(Feb. 8, 2019) · `The Greatest Thing Since Sliced Bread`(Feb. 2, 2019) · `Tracking Wild Yeast`(Jan. 12, 2019)
- K10 글 카드마다 `날짜 by 저자` → 예: `Feb. 8, 2019 by Lightnin' Hopkins, Roberta Johnson`
- K11 태그 단추 8개가 가나다순: `baking, dessert, fermentation, fire, grain, sandwich, soda, yeast`, 링크는 `/blog/tags/<태그>`
- K12 태그 `yeast`를 누른다 → `Viewing all blog posts by yeast`, 글 `Tracking Wild Yeast, Bread and Circuses, The Joy of (Baking) Soda`만 남는다
  - 태그별 결과: baking → Sliced Bread / dessert → Desserts with Benefits / fermentation → Tracking Wild Yeast, Icelandic Baking Show / fire → Bread and Circuses / grain → Icelandic Baking Show, Joy of (Baking) Soda / sandwich → Sliced Bread / soda → Joy of (Baking) Soda
  - ⚠ 원본 버그: 태그 화면의 순서는 게시일순이 아니라 페이지 트리 순서다(`blog/models.py:206-210`의 `get_posts`에 `order_by`가 없다)
- K13 없는 태그 `/blog/tags/no-such-tag/`를 연다 → `/blog/`로 이동하고 `There are no blog posts tagged with "no-such-tag"` 알림이 뜬다
- K14 글 하나 `/blog/wild-yeast/`를 연다 → 제목 `Tracking Wild Yeast`, 저자 `Roberta Johnson`, 날짜 `Jan. 12, 2019`, `Tagged with:` 아래 `yeast` · `fermentation` 링크

## 3. 빵 (요청: 빵)

- K15 `/breads/`를 연다 → 빵 11개가 처음 게시 최신순으로: Bolani, Black bread, Bhakri, Bazin, Bammy, Baguette, Bagel, Arepa, Appam, Anpan, Anadama. 쪽 넘김 `previous 1 next`(한 쪽 12개)
- K16 빵 카드마다 `Origin`과 `Type`이 보인다 → 예: `Bolani` Origin `Afghanistan` · Type `Flatbread`, `Bagel` Origin `Polish/Ashkenazi Jewish` · Type `Yeast bread`, `Appam` Origin `India (Kerala) Sri Lanka` · Type `Varies widely`
- K17 빵 하나 `/breads/anadama-bread/`를 연다 → 제목 `Anadama`, `Origin United States (New England)`, `Type Yeast bread`

## 4. 매장 (요청: 매장)

- K18 `/locations/`를 연다 → 매장 6개가 이름순으로: `Akranes, Hof, Höfn, Reykjavik, Selfoss, Vik`. 매장마다 주소와 `Map` 링크(`https://google.com/maps/?q=<위경도>`)
- K19 매장 하나를 연다 → 요일 7줄의 영업시간. 예: `/locations/reykjavik/` = `MON: 9 a.m. - 6 p.m.` … `SAT: 9 a.m. - 1 p.m.`, `SUN: Closed`. 표시 꼴(`9 a.m.`, `noon`, `Closed`)이 그대로다
- K20 매장 화면 위쪽 영업 상태 문구 → 영업 중이면 `This location is currently open`, 아니면 `Sorry, this location is currently closed`. 기준은 서버의 현재 시각(시간대 없음, `locations/models.py:185-197`)이다. 테스트는 시각을 고정해야 한다
  - ⚠ 원본 버그: `strftime('%a').upper()`는 `TUE`/`THU`를 내지만 DB의 요일은 `TUES`/`THUR`다(`locations/choices.py`). 그래서 **화요일과 목요일에는 늘 closed**로 나온다
- K21 ⚠ 원본 데이터 그대로: 주소(slug)와 매장 이름이 어긋난다 → `/locations/new-york/` = Hof, `/locations/london/` = Vik, `/locations/wellington/` = Selfoss. URL과 이름 모두 그대로 지킨다
- K22 매장 화면의 `Address`와 구글 지도 자리(`#map`). 지도 자체는 외부 키에 기대므로 범위 밖이다

## 5. 검색 (요청: 검색)

- K23 위쪽 검색창에 `bread`를 넣고 Enter를 누른다(`/search` → `/search/?q=bread`로 301) → `You searched for “bread”`, 결과 6개: `Bread Bagel`, `Bread Black bread`, `Blog post: Bread and Circuses`, `Blog post: The Great Icelandic Baking Show`, `Blog post: The Joy of (Baking) Soda`, `Blog post: The Greatest Thing Since Sliced Bread`
- K24 매장도 나온다 → `Iceland` 검색 = Location 6개(Hof, Reykjavik, Vik, Selfoss, Höfn, Akranes) + `Blog post: The Great Icelandic Baking Show`, `Akranes` = `Bread Bazin`, `Location: Akranes`
- K25 결과가 없을 때 → `zzzz` = `No results found`, 빈 검색 = `You didn’t search for anything!`
- K26 결과 머리말 → 블로그 `Blog post:`, 매장 `Location:`, 빵 `Bread`(⚠ 원본: 빵만 콜론이 없다)
- 참고: 검색할 때마다 검색어가 DB(`wagtailsearch_query`)에 쌓인다(`search/views.py:39-42`). 화면에는 보이지 않는다

## 6. 문의 (요청: 문의)

- K27 `/contact-us/`를 연다 → 제목 `Contact Us`, 칸 다섯: `Subject`, `Your Name`, `Your Email`(email), `Purpose`(선택지 `Comment / Question / Feedback`), `Body`(여러 줄). 모두 필수(`*`)
- K28 칸을 채워 보낸다 → 감사 화면 `Thanks!` / `We've received your message and will get back to you shortly.` — 문구는 DB의 `thank_you_text`에서 읽었다. 실제 DB를 바꾸지 않으려고 보내 보지는 않았다 — **브라우저 확인 필요**
- K29 보낸 문의는 화면 밖에도 남는다 → 문의 기록(FormSubmission)이 1건 늘고, `us@example.com`으로 제목 `Contact message from Wagtail Demo site`의 메일이 나간다(개발 설정에서는 콘솔 출력). 근거는 `AbstractEmailForm`(`base/models.py:342`)과 DB의 FormPage 값이고, 직접 보내 보지는 않았다
- K30 필수 칸을 비우고 보낸다 → 같은 화면에 머물고 감사 화면이 뜨지 않는다 — **브라우저 확인 필요**

## 7. 그 밖의 화면 (요청에 없음 — 분석 단계에서 더함)

- K31 `/gallery/` → 제목 `Gallery`, 그림 11장과 설명: `Breads 1 … Breads 6, Yeast, Bedouins, Ølandshvedebrød, Soda Bread, Sandwich Bread`
- K32 `/about/` → 제목 `About`
- K33 없는 주소 `/no-such-page/` → 404와 `Page not found (404)` 화면
- K34 `/sitemap.xml` → 200, 페이지 목록 XML

## 8. 외부 연동 API (요청: 외부 연동 API)

- K35 `/api/v2/pages/` → 200, 최상위 키 `meta`, `items`, `meta.total_count` = **30**
- K36 목록 항목의 키 → `id`, `meta`, `title`. `meta`의 키 → `type`, `detail_url`, `html_url`, `slug`, `first_published_at`, `locale`
- K37 첫 항목 값 → `id 60`, `type base.HomePage`, `slug home`, `title Welcome to the Wagtail Bakery!`, `first_published_at 2019-02-10T16:24:31.388000Z`, `locale en`, `html_url http://127.0.0.1:8000/`(⚠ 원본: 포트는 Site 설정의 8000을 쓴다)
- K38 상세 `/api/v2/pages/62/` → 키 `id, meta, title`. `meta`에 `show_in_menus, seo_title, search_description, alias_of, parent`가 더 붙는다
- K39 형 거르기 `/api/v2/pages/?type=blog.BlogPage` → 6건. 모델에 `api_fields`가 없어 `?fields=date_published`는 400 `unknown fields: date_published`
- K40 `/api/v2/images/` → 200, `total_count` **37**. `/api/v2/documents/` → 200, 0건

## 9. 데이터 (요청: 데이터)

- K41 DB의 페이지 **31**(루트 포함, 모두 live) · 이미지 **37** · 문의 기록 **1**이 그대로다
- K42 StreamField 본문(홈 · 블로그 · 빵 · 매장 · 소개)이 화면에 그대로 나온다. DB에는 이미 JSON 목록으로 저장되어 있다

## 요청 여덟 줄과의 대응

| 요청 줄 | 체크리스트 |
|---|---|
| 메뉴 | K1–K8 |
| 블로그 | K9–K14 |
| 빵 | K15–K17 |
| 매장 | K18–K22 |
| 검색 | K23–K26 |
| 문의 | K27–K30 |
| 외부 연동 API | K35–K40 |
| 데이터 | K41–K42 |
