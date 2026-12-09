# 풀 문제 — 올리기를 막는 줄과 지킬 기능을 깨는 줄만

- 출처: `notes/gap.md`(줄 번호 P/C/S/T/F/D/A/X), `notes/keep.md`(K번호)
- 이 파일은 초안이다. 무엇을 풀지는 내가 고른다
- 목표: Wagtail 8.1 · Django 6 · Python 3.12, 새 가상환경 `.venv312`
- 함께 풀어야 하는 묶음
  - **[묶음 A] 판 올리기**: PR1–PR5. 하나만 풀면 설치나 불러오기가 안 된다. 그래서 한 번에 올린다
  - **[묶음 B] 검색**: PR6과 PR11
  - **[묶음 C] 아이콘**: PR4와 PR8

| # | 문제 | 근거 | 완료 상태 | 확인 방법 | 묶음 |
|---|---|---|---|---|---|
| PR1 | 의존성 파일이 Django 4.0 · Wagtail 2.16에 묶여 있어 목표 판을 설치할 수 없다 | gap P1, P2, P3 — `requirements/base.txt:1,3` | `requirements/base.txt`가 Django 6.x · Wagtail 8.1.x를 가리키고, `.venv312`(Python 3.12.16)에 설치된다. 충돌이 없다 | `.\.venv312\Scripts\python.exe --version` → 3.12.x, `.\.venv312\Scripts\python.exe -m pip show wagtail django` → 8.1.x / 6.x, `.\.venv312\Scripts\python.exe -m pip check` → 충돌 없음 | A |
| PR2 | 함께 올라가야 하는 패키지(django-debug-toolbar, taggit, modelcluster, DRF, Pillow, Willow)의 판이 Django 6 · Wagtail 8.1과 맞는지 모른다 | gap P5, P6(추측) — `requirements/base.txt:5` | 위 패키지가 Wagtail 8.1이 요구하는 범위로 설치되고, `pip check`가 깨끗하다. Pillow는 cp312용 설치 파일이 있는 판이다 | `pip check`, `pip list`로 판 목록 확인. `manage.py check`가 오류 0 | A |
| PR3 | 앱 코드와 마이그레이션이 Wagtail 5.0에서 지워진 경로(`wagtail.core`, `wagtail.admin.edit_handlers`, `*ChooserPanel`, `StreamFieldPanel`)를 불러와 import 단계에서 막힌다 | gap C1, C2, C3, S3 — `base/models.py:8-19`, `blog/models.py:13-18`, `breads/models.py:7-14`, `locations/models.py:9-13`, `urls.py:9`, `search/views.py:5`, `navigation_tags.py:3`, `settings/base.py:60`, 마이그레이션 8개 파일 | `grep -rn "wagtail.core\|edit_handlers\|StreamFieldPanel\|ImageChooserPanel\|SnippetChooserPanel" bakerydemo`가 0줄이다. `manage.py check`가 통과하고, `makemigrations --check --dry-run`이 새 마이그레이션 없음 또는 내가 받아들인 마이그레이션만 낸다 | `.\.venv312\Scripts\python.exe manage.py check`, `… makemigrations --check --dry-run`, 위 grep | A |
| PR4 | `wagtailfontawesome 1.1.4`가 Wagtail 8.1 · Python 3.12에서 불러와지지 않는다(`wagtail.core.hooks`, `pkg_resources`) → 사이트 전체가 막힌다 | gap P4, S3 — `.venv/…/wagtailfontawesome/wagtail_hooks.py:2,10-13`, `settings/base.py:65` | `.venv312`에서 서버가 뜬다. 앱 목록에서 빼거나 지원되는 대체로 바꿨고, 그 선택을 `notes/decisions.md`에 적었다 | `manage.py check`, 서버를 켜고 `/`이 200 | A, C |
| PR5 | `wagtail.contrib.modeladmin`이 Wagtail 6.0에서 지워져 `wagtail_hooks.py`를 불러올 때 막힌다(관리 화면 메뉴 전용) | gap C4 — `base/wagtail_hooks.py:1-2,71-72`, `settings/base.py:57` | `.venv312`에서 앱이 불러와진다. 관리 메뉴의 처리 방식(외부 `wagtail-modeladmin`, snippet ViewSet, 또는 제거)을 정해 `notes/decisions.md`에 적었다. 관리 화면은 범위 밖이므로 유저 화면에 차이가 없으면 된다 | `manage.py check`, 서버를 켜고 K1–K3 | A |
| PR6 | 검색 뷰가 `wagtail.search.models.Query`를 불러오는데, 6.0에서 옛 경로가 지워졌다 → `/search/`가 깨진다 | gap C5 — `search/views.py:6,39-42` | `/search/?q=bread`의 결과가 K23과 같은 6건, 같은 순서다. K24 · K25 · K26도 같다 | 기능 중심 테스트(K23–K26), 새 서버에서 `/search/?q=bread` · `?q=Iceland` · `?q=zzzz` · 빈 검색 | B |
| PR7 | 날짜 · 시간 표시 꼴이 Django 설정(`USE_L10N` 제거)이나 기본값 변경으로 바뀔 수 있다 | gap S1(추측) — `settings/base.py:152` | 블로그 날짜가 `Feb. 8, 2019` 꼴, 영업시간이 `9 a.m. - 6 p.m.` · `noon` · `Closed` 꼴 그대로다 | 기능 중심 테스트(K9, K10, K14, K19), 새 서버에서 `/blog/` · `/locations/london/` | — |
| PR8 | 아래쪽 아이콘(GitHub · Twitter · wagtail.org)과 경로 표시의 집 아이콘이 FontAwesome CSS(`{% fontawesome_css %}`)에 기댄다. PR4를 풀면서 이 CSS를 잃을 수 있다 | gap T1 — `includes/head.html:30-31`, `includes/footer.html:10-27`, `tags/breadcrumbs.html:11` | 아래쪽 링크 셋이 그대로 있고, 아이콘이 원본과 같은 모양으로 보인다 | 테스트로 링크 셋(K7) 확인, 브라우저에서 원본(8040)과 새 서버를 나란히 놓고 아이콘 비교 | C |
| PR9 | 실제 DB(`bakerydemodb`)를 2.16 → 8.1 마이그레이션으로 한 번에 올려야 한다. 데이터가 줄 수 있다 | gap D1, D3, D4 — `django_migrations` 185행 | 마이그레이션 뒤 페이지 31 · 이미지 37 · 문의 기록 1이 그대로다. `/api/v2/pages/`의 `total_count`가 30, `/api/v2/images/`가 37이다. 백업 `..\bakerydemodb.before`가 있다 | 올리기 전후에 같은 개수 확인 스크립트, `Test-Path ..\bakerydemodb.before`, 기능 중심 테스트(K35, K40, K41) | — |
| PR10 | API 응답의 키나 값이 새 판에서 늘거나 바뀔 수 있다 | gap A2(추측), P6 — `api.py` | `/api/v2/pages/` 목록 · 상세 · `?type=` · `?fields=` 오류 응답의 키와 값이 원본 기록(K35–K40)과 같다. 달라진 줄은 내가 받아들일지 정해 `notes/decisions.md`에 적었다 | 기능 중심 테스트(K35–K40)가 원본 JSON 기대값과 비교 | — |
| PR11 | 검색 색인과 검색어 기록이 앱 이동(search → search_promotions)과 설정 이름 변경(`INDEX` → `INDEX_PREFIX`)을 거치며 비거나 갈라질 수 있다 | gap S2, D2, D5 — `settings/base.py:179-184`, RN 5.0 `copy_daily_hits_from_wagtailsearch` | `update_index` 뒤 K23–K26 결과가 원본과 같다. `INDEX` 설정이 8.1의 이름으로 바뀌었다. 검색어 기록(`Query`)의 건수가 올리기 전과 같다 | 기능 중심 테스트(K23–K26), 올리기 전후 `Query` 건수 비교 | B |
| PR13 | 예제 데이터 fixture(`bakerydemo.json`)가 옛 모델 이름(`wagtailsearch.query` 등)을 써서, 새 판에서 테스트 DB에 예제 데이터를 넣지 못할 수 있다 | gap D6 — `base/fixtures/bakerydemo.json`, RN 5.0 | `.venv312`에서 테스트가 예제 데이터를 넣고 시작한다. fixture를 고쳤다면 페이지 31 · 이미지 37 · 문의 1이 그대로이고, 고친 까닭이 `notes/decisions.md`에 있다 | `.\.venv312\Scripts\python.exe harness\check.py`에서 `(테스트 시작 전)` 오류가 없다, K41 | A |
| PR12 | 테스트가 0개라 위 문제가 풀렸는지 판단할 근거가 없다 | gap X1 | `notes/keep.md`의 줄마다 테스트가 있고, 원본(`.venv`)에서 모두 통과한다. 일부러 넣은 버그마다 FAIL이 뜬다. 커밋과 태그(기준점)가 있다 | `.\.venv\Scripts\python.exe manage.py test`, 같은 명령을 `.venv312`로 | 기능 고정 단계에서 먼저 |

## 원본 버그 — 고치지 않고 지킨다 (문제로 올리지 않음)

| 줄 | 내용 | 지키는 방법 |
|---|---|---|
| gap C10 / K20 | 화 · 목요일에는 늘 `currently closed`(`TUE`≠`TUES`, `THU`≠`THUR`), naive `datetime.now()` | 테스트에서 시각을 고정하고 화요일도 넣는다. 기대값 = closed |
| gap C9 / K12 | 태그 링크에 끝 `/`가 없어 301을 거친다. 태그 화면은 게시일순이 아니다 | 기대값에 원본 순서를 그대로 쓴다 |
| gap T3 / K23 | 검색 화면 탭 제목이 `Wagtail demo bakery` | 기대값에 그대로 쓴다 |
| K21 | `/locations/new-york/`이 Hof 매장 등 slug와 이름이 어긋난다(데이터) | 기대값에 그대로 쓴다 |
| K26 | 빵 검색 결과의 머리말만 콜론 없이 `Bread` | 기대값에 그대로 쓴다 |

## 올리지 않은 줄

| 줄 | 이유 |
|---|---|
| gap P7 · S4 | 배포(Heroku/AWS/GCP) 전용 설정과 의존성이다. 개발 서버와 유저 기능에 쓰이지 않는다. 완료 조건 밖이다 |
| gap C6 | 8.1에서는 `use_json_field`가 효과가 없다. 남는 일은 PR3의 `makemigrations`로 함께 다룬다 |
| gap C7 | 관리 화면의 아이콘 이름이다. 관리 화면은 범위 밖이다 |
| gap C8 | `@route`는 지울 계획이 없다고 RN 4.0에 있다. 태그 화면은 PR12의 테스트(K12 · K13)가 지킨다 |
| gap T2 | 템플릿 태그가 지워졌다는 근거를 찾지 못했다. 테스트가 지킨다 |
| gap F1 | ☰ 메뉴의 jQuery/bootstrap.js는 판 올리기를 막지 않고, 지금 그대로 돈다. 바꾸는 것 자체가 K4를 깨뜨릴 위험이라 이번 목표에서는 그대로 둔다. 지원 끝난 JS 교체는 별도 과제다 — **내가 정할 것** |
| gap F2 | IE8 조건부 주석 안이라 지금 브라우저에서는 불러오지 않는다 |
| gap F3 | Google Maps 키는 판과 무관하고, 외부 서비스라 범위 밖이다 |
| gap A1 | v2 API 지원 중단은 8.2부터다. 8.1 목표에서는 막지 않는다. 다음 판의 위험으로 남긴다 |
| gap A3 | 페이지가 모두 `en`이라 사이트맵 결과가 같을 것으로 본다. K34(200)만 테스트로 지킨다 |
