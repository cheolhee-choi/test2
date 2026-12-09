# 차이 분석 — 2022 원본 → Wagtail 8.1 · Django 6 · Python 3.12

- 아직 아무것도 고치거나 설치하지 않았다. 찾기만 했다
- 근거 표기
  - `파일:줄`: 이 저장소의 코드
  - 「지원 표」: Wagtail 공식 문서 Upgrading Wagtail(https://docs.wagtail.org/en/stable/releases/upgrading.html)
  - 「RN x.y」: Wagtail x.y 릴리스 노트(https://docs.wagtail.org/en/stable/releases/x.y.html). 2026-12-09에 읽은 판: 3.0, 4.0, 5.0, 5.1, 6.0, 7.0, 8.0, 8.1
  - 「추측」: 직접 확인하지 못한 줄
- 설치된 판: `kituv.py pip list -p .venv`로 확인했다. Python 3.10.22 · django 4.0.10 · wagtail 2.16.3 · pillow 9.5.0 · willow 1.4.1 · django-debug-toolbar 3.8.1 · wagtailfontawesome 1.1.4 · django-taggit 2.1.0 · django-modelcluster 5.3 · djangorestframework 3.15.1 · setuptools 81.0.0
- 위험 칸의 K번호는 `notes/keep.md`의 줄이다

## 판 사이의 길 (지원 표)

| Wagtail | Django | Python | 비고 |
|---|---|---|---|
| 2.16 (지금) | 3.2, 4.0 | 3.7–3.10 | |
| 5.2 LTS | 3.2, 4.1, 4.2, 5.0 | 3.8–3.12 | Python 3.12를 처음 지원한다 |
| 7.4 LTS | 5.2, 6.0 | 3.10–3.14 | |
| 8.1 (목표) | 5.2, 6.0, 6.1 | 3.11–3.15 | Python 3.10 지원을 뺐다(RN 8.1) |

Django 4.0과 Python 3.10을 모두 지원하는 Wagtail은 4.0까지다. Django 6과 Python 3.12를 모두 지원하는 Wagtail은 7.2부터다. 그래서 하나만 먼저 올리는 길은 없다.

## 표

| # | 갈래 | 막는 것 · 깨질 수 있는 것 | 근거 | 위험한 기능 | 막음/깨짐 |
|---|---|---|---|---|---|
| P1 | 패키지 | `requirements/base.txt`가 판을 묶는다: `Django>=4.0,<4.1`, `wagtail>=2.16,<2.17` | `requirements/base.txt:1,3` | 전부 | 막음 |
| P2 | 패키지 | Python 3.12 + Wagtail 2.16 조합은 설치할 수 없다. Wagtail 2.16은 Python ≤3.10만 지원하고, Pillow를 10 아래로 묶는다. Pillow 9.5에는 cp312용 설치 파일이 없다 | 지원 표, PyPI `pillow` 9.5.0 파일 목록, `.venv` pillow 9.5.0 | 전부, K31 그림 | 막음 |
| P3 | 패키지 | Wagtail 8.1은 Python ≥3.11, Django 5.2/6.0/6.1을 요구한다 | 지원 표, RN 8.1 「Removed support for Python 3.10」 | 전부 | 막음 |
| P4 | 패키지 | `wagtailfontawesome 1.1.4`는 `from pkg_resources import parse_version`과 `from wagtail.core import hooks`를 쓴다. 실패하면 `wagtail.wagtailcore`로 돌아가는데, 이것도 없다. Wagtail ≥5.0에서는 `wagtail.core`가 없고, Python 3.12 새 가상환경에는 setuptools(pkg_resources)가 기본으로 들어 있지 않다 → 앱을 불러올 때 ImportError | `.venv/Lib/site-packages/wagtailfontawesome/wagtail_hooks.py:2,10-13`, RN 5.0 「wagtail.core … removed」, `settings/base.py:65` | K7 아래쪽 아이콘(`{% fontawesome_css %}` `includes/head.html:30-31`), K8 경로의 집 아이콘 | 막음 |
| P5 | 패키지 | `django-debug-toolbar 3.8.1`(`>=3.2,<4`)가 Django 6을 지원하는지 확인하지 못했다 — **추측**: 새 판으로 올려야 한다. `urls.py:5,24`와 `MIDDLEWARE` 첫 줄(`settings/base.py:78`)이 늘 불러온다 | `requirements/base.txt:5`, `urls.py:5` | 모든 화면(불러오기 실패 시) | 막음(추측) |
| P6 | 패키지 | `django-taggit 2.1` · `django-modelcluster 5.3` · `djangorestframework 3.15.1` · `willow 1.4.1`은 Wagtail 8.1이 요구하는 판으로 따라 올라가야 한다 — **추측**: 판 범위는 Wagtail 8.1의 설치 메타데이터로 확인한다. Willow 상한은 RN 6.0에서 2.x로 올랐다 | `.venv` pip list, RN 6.0 「Update Willow upper bound to 2.x」 | K12 태그, K31 그림, K35 API | 막음(추측) |
| P7 | 패키지 | `requirements/production.txt`(elasticsearch 5.5.3, boto3 1.9, psycopg2<3, whitenoise<5.1, django-storages<1.9 …)는 2019년 판이다. 개발 서버에는 쓰지 않는다 | `requirements/production.txt:2-16`, `requirements.txt:1` | 없음(배포 전용) | — |
| C1 | 코드 | `wagtail.core.*` 경로를 앱 코드 9개 파일에서 쓴다. Wagtail 3.0에서 `wagtail.*`로 옮겨졌고 5.0에서 지워졌다. `wagtail updatemodulepaths`로 기계적으로 바꿀 수 있다 | `base/models.py:16-17`, `base/blocks.py:3`, `blog/models.py:14-15`, `breads/models.py:10-11`, `locations/models.py:9,11`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `urls.py:9`, `base/management/commands/load_initial_data.py:8`, `settings/base.py:60`(`'wagtail.core'` 앱 이름), RN 3.0, RN 5.0 | 전부 | 막음 |
| C2 | 코드 | 마이그레이션 8개 파일도 `wagtail.core.fields`/`wagtail.core.blocks`를 불러온다 → `migrate`가 import 단계에서 실패한다 | `base/migrations/0001,0002`, `blog/migrations/0001,0003`, `breads/migrations/0001,0003`, `locations/migrations/0001,0003` | K41 데이터, 테스트 DB 만들기 | 막음 |
| C3 | 코드 | `wagtail.admin.edit_handlers`, `StreamFieldPanel`, `ImageChooserPanel`, `SnippetChooserPanel`이 RN 5.0에서 지워졌다 → `FieldPanel`과 `wagtail.admin.panels`로 바꿔야 한다 | `base/models.py:8-15,19`, `blog/models.py:13,16,18`, `breads/models.py:7-9,14`, `locations/models.py:10,13`, RN 3.0, RN 5.0 | 모델을 불러오는 모든 화면 | 막음 |
| C4 | 코드 | `wagtail.contrib.modeladmin`은 RN 5.1에서 지원 중단되었고 RN 6.0에서 지워졌다 → `wagtail_hooks.py`를 불러올 때 실패한다. 관리 화면 메뉴 전용이라 유저 화면에는 영향이 없다. 하지만 불러오기 실패는 사이트 전체를 막는다 | `base/wagtail_hooks.py:1-2,71-72`, `settings/base.py:57`, RN 5.1, RN 6.0 | 전부(불러오기 실패) | 막음 |
| C5 | 코드 | `wagtail.search.models.Query`가 RN 5.0에서 `wagtail.contrib.search_promotions.models`로 옮겨졌고, RN 6.0에서 옛 경로가 지워졌다 | `search/views.py:6,39-42`, RN 5.0, RN 6.0 | K23–K26 검색 | 막음 |
| C6 | 코드 | StreamField `use_json_field`: RN 3.0에서 생겼고 5.0에서 필수, 6.0부터는 효과가 없다. 5.0을 건너뛰어 8.1로 바로 가면 모델 정의에 추가하지 않아도 된다. 다만 마이그레이션 상태는 `makemigrations`가 새 마이그레이션을 만들 것이다 — **추측** | `base/models.py:124,174,306,350`, `blog/models.py:70`, `breads/models.py:101`, `locations/models.py:142`, RN 3.0/5.0/6.0 | K42 본문 | 깨짐(마이그레이션 필요) |
| C7 | 코드 | 블록 아이콘 `fa-quote-left`, `fa-paragraph`, `fa-s15`와 메뉴 아이콘 `fa-suitcase`, `fa-users`, `fa-cutlery`는 wagtailfontawesome에 기댄다. 관리 화면 전용이다 | `base/blocks.py:48,59,66`, `base/wagtail_hooks.py:43,51,64` | 없음(관리 화면) | — |
| C8 | 코드 | `RoutablePageMixin`의 `@route`는 RN 4.0부터 `re_path`로 넘겨지고, 지울 계획은 없다. `serve_preview`는 RN 4.0에서 `serve()`와 분리되었다 — 우리 코드의 `serve_preview(self, request, mode_name)`은 그대로 돌아갈 것으로 본다(**추측**, 미리보기는 관리 화면 전용) | `blog/models.py:12,181-202`, RN 4.0 | K12 · K13 태그 화면 | 깨질 수 있음(낮음) |
| C9 | 코드 | 태그 URL을 손으로 이어 붙인다(`'/' + '/'.join(...)`). 끝 `/` 없이 `/blog/tags/yeast`를 만들고, 301로 `/blog/tags/yeast/`로 넘어간다(원본 서버에서 확인) | `blog/models.py:118-122` | K11 · K12 | 그대로 둘 것(원본 동작) |
| C10 | 코드 | `is_open()`이 `datetime.now()`(시간대 없음)와 `strftime('%a').upper()`를 쓴다. `USE_TZ=True`인데 비교가 naive다. 요일 이름 `TUE`/`THU`가 DB의 `TUES`/`THUR`와 어긋난다(원본 버그) | `locations/models.py:185-197`, `locations/choices.py` | K20 영업 상태 | 원본 버그 — 그대로 지킬 것 |
| S1 | 설정 | `USE_L10N = True`: Django 5.0에서 설정이 지워졌다. 남겨 두면 무시되는지 경고가 나는지 확인하지 못했다 — **추측**. 영업시간 표시 꼴(`9 a.m.`)이 Django의 지역화 기본값에 달려 있다 | `settings/base.py:152` | K19 영업시간, K9 날짜 `Feb. 8, 2019` | 깨질 수 있음 |
| S2 | 설정 | `WAGTAILSEARCH_BACKENDS`의 `'INDEX'`는 RN 8.0에서 `INDEX_PREFIX`로 바뀌었다(6.4–7.3의 지원 중단분 제거) | `settings/base.py:182`, RN 8.0 | K23–K26 검색 | 깨질 수 있음 |
| S3 | 설정 | `INSTALLED_APPS`의 `'wagtail.core'` → `'wagtail'`(C1), `'wagtail.contrib.modeladmin'` 제거 또는 외부 패키지(C4), `'wagtailfontawesome'`(P4). `'wagtail.contrib.search_promotions'`는 이미 있다(C5에 필요) | `settings/base.py:37-75` | 전부 | 막음 |
| S4 | 설정 | 배포 설정의 `STATICFILES_STORAGE` · `DEFAULT_FILE_STORAGE`는 Django 5.1에서 지워졌다(`STORAGES`로 대체) — **추측**(Django 릴리스 노트는 읽지 않았다). 개발 설정(`dev.py`)에는 영향이 없다 | `settings/production.py:92,101,110` | 없음(배포 전용) | — |
| T1 | 템플릿 | `{% load wagtailfontawesome %}{% fontawesome_css %}` → P4를 바꾸면 이 태그도 함께 바꿔야 한다. 아래쪽 아이콘이 이 CSS에 기댄다 | `templates/includes/head.html:30-31`, `includes/footer.html:10-27`, `tags/breadcrumbs.html:11` | K7 · K8 | 깨짐 |
| T2 | 템플릿 | `{% wagtailuserbar %}`, `{% pageurl %}`, `{% image %}`, `|richtext` 태그는 판을 올려도 이름이 그대로다 — **추측**: 각 RN에서 지워졌다는 말을 찾지 못했다 | `templates/base.html:1,8` 외 | 모든 화면 | 깨질 수 있음(낮음) |
| T3 | 템플릿 | 검색 화면의 탭 제목이 `Search`가 아니라 `Wagtail demo bakery`다. `head.html`을 include로 불러와서 자식 템플릿의 `{% block title %}`이 먹지 않는다(원본 동작) | `templates/search/search_results.html:4`, `templates/base.html:3-5` | K23 | 원본 동작 — 그대로 지킬 것 |
| F1 | 프런트 | ☰ 메뉴 접기가 `jquery-1.12.4.min.js` + `bootstrap.min.js`(3.3.7)의 `data-toggle="collapse"`에 기댄다. 판 올리기(Python 패키지)와는 무관하게 그대로 돈다. 다만 지원이 끝났다 | `templates/base.html:42-43`, `includes/header.html:8`, `bakerydemo/static/js/` | K4 | 막지 않음 · 바꾸면 깨질 수 있음 |
| F2 | 프런트 | IE8용 `html5shiv.min.js` · `respond.min.js`는 조건부 주석 안에 있어 지금 브라우저에서는 불러오지 않는다 | `templates/includes/head.html:45-48` | 없음 | — |
| F3 | 프런트 | 매장 지도가 저장소에 박힌 Google Maps 키(`GOOGLE_MAP_API_KEY`)에 기댄다. 판 올리기와는 무관하다 | `settings/base.py:176`, `locations/location_page.html:109` | K22 | 범위 밖 |
| D1 | 데이터 | 실제 DB `bakerydemodb`에 Django 4.0 / Wagtail 2.16 마이그레이션 185개가 적용되어 있다. 2.16 → 8.1의 Wagtail 마이그레이션을 한 번에 적용하는 것이 되는지 확인하지 못했다 — **추측**: Wagtail은 squash 없이 이어지므로 될 것으로 본다. 그래서 DB 백업(`Copy-Item bakerydemodb ..\bakerydemodb.before`)이 필수다 | `django_migrations` 185행 | K41 | 깨질 수 있음 |
| D2 | 데이터 | 검색어 기록 `wagtailsearch_query`가 RN 5.0에서 `search_promotions` 앱으로 옮겨졌다. 일별 기록은 `./manage.py copy_daily_hits_from_wagtailsearch`로 옮기라고 RN 5.0에 적혀 있다 → 마이그레이션만 돌리면 기록이 남는지 따로 확인한다 | RN 5.0, DB `wagtailsearch_query` 11행(확인 중 검색으로 늘었다) | 화면에는 없음 · 데이터 | 깨질 수 있음 |
| D3 | 데이터 | StreamField 본문은 DB에 이미 JSON 목록(`[{"type": "paragraph_block", ...}]`)으로 들어 있다 → `use_json_field`로 바꿔도 데이터를 변환할 필요는 없을 것으로 본다 — **추측**(SQLite라 열 형식은 text 그대로) | DB `base_homepage.body`, `blog_blogpage.body` 앞부분 | K42 | 깨질 수 있음(낮음) |
| D4 | 데이터 | 이미지 rendition 61개가 DB에 있다. 새 판에서 rendition 이름 · 파일이 다시 만들어질 수 있다. 화면의 그림 URL(`/media/images/...`)이 바뀔 수 있다 — **추측** | DB `wagtailimages_rendition` 61행 | K31, 모든 그림 | 깨질 수 있음 |
| D5 | 데이터 | 검색 색인(`wagtailsearch_indexentry`, SQLite FTS). 새 판의 마이그레이션 후 `update_index`를 다시 돌려야 결과가 같다 — **추측** | `settings/base.py:179-184`, `load_initial_data.py:42`(`update_index`) | K23–K26 | 깨질 수 있음 |
| D6 | 데이터 | 예제 데이터 fixture가 2.16의 모델 이름을 쓴다: `wagtailsearch.query` 3건 · `wagtailsearch.querydailyhits` 3건(RN 5.0에서 `search_promotions`로 옮겨짐). 새 판에서 `loaddata`(= `load_initial_data`, 그리고 테스트 DB에 예제 데이터를 넣는 길)가 「Invalid model identifier」로 실패할 수 있다. `wagtailcore.page` 필드가 판마다 바뀌었는지도 확인하지 못했다 — **추측** | `bakerydemo/base/fixtures/bakerydemo.json`(모델 이름 집계), `base/management/commands/load_initial_data.py:41`, RN 5.0 | K1–K42 전부(테스트 데이터의 전제) | 막을 수 있음 |
| A1 | API | v2 API는 8.1에서 그대로 돈다. RN 8.1에 「Upcoming deprecation of the v2 API」가 있다(8.2부터 경고, 9.0에서 제거). 이번 목표에서는 막지 않는다 | `api.py:1-16`, RN 8.1 | K35–K40 | 막지 않음 · 다음 판의 위험 |
| A2 | API | 응답의 키와 값이 판에 따라 늘거나 바뀌는지 확인하지 못했다(예: `meta`에 새 키) — **추측**. 원본 응답을 기대값으로 고정해 비교한다 | `/api/v2/pages/` 원본 응답(K36–K38) | K35–K40 | 깨질 수 있음 |
| A3 | 사이트맵 | RN 8.1: `WAGTAIL_I18N_ENABLED=True`이면 사이트맵에 모든 locale의 페이지가 들어간다. 지금 DB의 페이지는 모두 `en`이라 결과는 같을 것으로 본다 | `settings/base.py:189`, RN 8.1, DB locale 확인 | K34 | 깨질 수 있음(낮음) |
| X1 | 테스트 | 저장소에 테스트가 0개다. 위 줄들이 깨져도 알 방법이 없다 | `git ls-files`에 tests 없음 | 전부 | 막음(안전하게 올리기를) |

## 기능별 위험 요약 (`notes/keep.md` 기준)

| 기능 | 위험 줄 | 위험 |
|---|---|---|
| 메뉴 K1–K8 | C1, C3, C4, P4, T1, F1 | 높음: 불러오기 실패로 모든 화면이 막힌다. 아이콘(K7 · K8)은 P4/T1을 어떻게 푸느냐에 달렸다 |
| 블로그 K9–K14 | C1, C3, C8, C9, S1 | 중간: 날짜 꼴(S1), 태그 라우트(C8) |
| 빵 K15–K17 | C1, C3 | 낮음(불러오기만 풀리면 됨) |
| 매장 K18–K22 | C10, S1 | 중간: 시간 표시 꼴(S1), 시각에 따라 바뀌는 문구(C10 — 테스트는 시각 고정) |
| 검색 K23–K26 | C5, S2, D5 | 높음: Query 경로가 바뀌고, 색인을 다시 만들어야 한다 |
| 문의 K27–K30 | C3, P6 | 낮음 — **추측**: AbstractEmailForm 쪽 RN은 읽지 않았다 |
| 그 밖 K31–K34 | D4, P6, A3 | 중간: 그림 rendition |
| API K35–K40 | A1, A2, P6 | 중간: 응답 키가 늘어나는지 |
| 데이터 K41–K42 | C2, D1–D5 | 높음: 실제 DB 마이그레이션 |
