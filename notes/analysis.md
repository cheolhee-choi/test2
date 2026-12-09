# 원인 분석 — 판 올리기 (analyze-cause)

- 범위: `notes/problems.md` PR1–PR13 전체를 판 올리기 한 문제로 본다.
- 코드는 고치지 않았다. 패키지도 설치하지 않았다.
- 근거는 세 갈래다.
  - 저장소 코드(파일:줄)
  - PyPI 메타데이터(2026-12-09에 `https://pypi.org/pypi/<이름>/json`을 읽음)
  - **Wagtail 8.1.1 설치 파일(wheel)을 내려받아 안을 직접 읽은 것**: 설치하지 않고 zip으로 열었다. 표에서는 「8.1.1 wheel」이라고 적는다
- 확인하지 못한 것은 「추측」이라 적고, 확인할 방법을 붙인다.

## 0. 목표 판과 의존성 (PR1 · PR2)

PyPI가 밝힌 요구 범위다. 이 표가 `requirements/base.txt`의 새 줄이 된다.

| 패키지 | 지금 | 목표(최신) | 요구 · 근거 |
|---|---|---|---|
| Python | 3.10.22 | 3.12.16(키트) | Wagtail 8.1.1 `requires_python >=3.11`, Django 6.x `>=3.12` |
| wagtail | 2.16.3 | **8.1.1** (2026-12-07) | `Django>=5.2`, `django-modelcluster>=6.5,<7`, `django-taggit>=5,<7`, `djangorestframework>=3.18,<4`, `Willow[heif]>=1.11,<2`, `Pillow>=9.1`, 그리고 새 의존성 `django-ninja` · `pydantic` · `django-tasks` · `modelsearch` · `swapper` · `laces` |
| Django | 4.0.10 | **6.0.11 또는 6.1.4** — 사람이 고른다(아래 「정할 것」 ①) | Wagtail 8.1 지원 표: 5.2 · 6.0 · 6.1 |
| django-debug-toolbar | 3.8.1 | 9.0.0 | `django>=5.2`, 분류 Django 5.2 · 6.0 · 6.1 |
| wagtail-modeladmin (새로) | — | 2.5.0 | `Wagtail>=7.0`, 분류 Wagtail 7 · 8, Django 6.0 · 6.1 (PR5 방법 A) |
| wagtailfontawesome | 1.1.4 | **쓸 수 있는 판이 없다** | 최신 1.2.1(2020-01)도 `from pkg_resources import parse_version` · `from wagtail.core import hooks`를 쓴다(1.2.1 wheel의 `wagtail_hooks.py:2,10-13`을 직접 읽음) → PR4 |
| django-dotenv | 1.4.1 | 1.4.2 (2017) | `manage.py:5,9`가 쓴다. Python 3.12에서 도는지는 **추측**이다. 설치 뒤 `manage.py check`로 확인한다 |
| Pillow · Willow · taggit · modelcluster · DRF | 9.5 · 1.4 · 2.1 · 5.3 · 3.15 | Wagtail이 끌어오는 판 | 직접 적지 않고 Wagtail의 요구 범위에 맡긴다. Pillow 최신 13.0.0은 `>=3.11` |

## 1. 문제마다 여섯 항목

### PR3 — 지워진 import 경로(`wagtail.core` · `edit_handlers` · 패널)

1. **원인**: 앱 코드와 마이그레이션이 Wagtail 3.0에서 옮겨지고 5.0에서 지워진 경로를 불러온다. 「0 → 1 → 2」 순서로 따라가면 다음과 같다.
   - 0: `bakerydemo/base/models.py:8-19`가 `wagtail.admin.edit_handlers`, `wagtail.core.fields`, `wagtail.core.models`, `wagtail.images.edit_handlers`를 불러온다.
   - 1: 8.1.1 wheel에는 `wagtail/core/` 폴더가 없다. 대신 `wagtail/models/`, `wagtail/fields.py`, `wagtail/blocks/`, `wagtail/admin/panels/`가 있다(직접 확인).
   - 2: 그래서 Django가 앱을 불러오는 첫 단계에서 `ModuleNotFoundError`가 나고, 모든 화면이 막힌다.
   - 같은 꼴의 파일: `blog/models.py:13-18`, `breads/models.py:7-14`, `locations/models.py:9-13`, `base/blocks.py:3`, `search/views.py:5`, `base/templatetags/navigation_tags.py:3`, `urls.py:9`, `base/management/commands/load_initial_data.py:8`, `settings/base.py:60`(`'wagtail.core'`), 마이그레이션 8개 파일
2. **추천 방법과 이유** — 방법 A를 추천한다.

   | 견줄 것 | A. 공식 변환 명령 + 패널 손질 | B. 전부 손으로 고치기 |
   |---|---|---|
   | 하는 일 | `.venv312`에서 `wagtail updatemodulepaths`를 실행한다. 이 명령은 8.1.1 wheel의 `wagtail/bin/wagtail.py`에 아직 있다. `wagtail.core.*` → `wagtail.*`, `edit_handlers` → `panels`로 바꾼다(그 안의 REPLACEMENTS 표를 직접 읽음). 이어서 `StreamFieldPanel` · `ImageChooserPanel` · `SnippetChooserPanel` → `FieldPanel`은 손으로 바꾼다 | 같은 내용을 손으로 바꾼다 |
   | 파일 · 줄 | 앱 9개 + 마이그레이션 8개. 패널 바꿈은 `models.py` 4개에서 약 25곳(`grep -c Panel(` 기준 — 고칠 때 다시 센다) | 같음 |
   | 화면 값 | 그대로(이름만 바뀐다) | 같음 |
   | 위험 | 낮다: 공식 변환표라 빠뜨림이 적다 | 빠뜨리기 쉽다 |

   검사 V6은 `grep`으로 남은 줄이 0인지 본다.
3. **바꿀 파일**: `bakerydemo/base/*` `bakerydemo/blog/*` `bakerydemo/breads/*` `bakerydemo/locations/*` `bakerydemo/search/views.py` `bakerydemo/urls.py` `bakerydemo/settings/base.py`
4. **건드리지 않을 파일**: `bakerydemo/settings/production.py` · 테스트 · `harness/`
5. **함께 영향받는 화면**: 모든 화면과 API(불러오기 실패). 관리 화면의 편집 패널(범위 밖)
6. **영향 요약**: 파일 약 17개를 바꾸면 모든 유저 화면과 API가 다시 불러와진다. 화면 값은 바뀌지 않아야 한다(K1–K42).

### PR4 · PR8 — `wagtailfontawesome`(쓸 수 있는 판이 없음)와 아래쪽 아이콘

1. **원인**
   - 0: `settings/base.py:65`가 앱 `'wagtailfontawesome'`을 켠다.
   - 1: 이 앱의 `wagtail_hooks.py`가 `pkg_resources`와 `wagtail.core`를 불러온다. 최신 1.2.1도 같다(wheel을 직접 읽음).
   - 2: Wagtail 8.1에서는 불러오기가 실패해 사이트 전체가 막힌다.
   - 유저 화면이 이 앱에서 쓰는 것은 하나뿐이다. `includes/head.html:30-31`의 `{% fontawesome_css %}`가 넣는 CSS 링크 `wagtailfontawesome/css/fontawesome.css`(글꼴 `fonts/fontawesome-webfont.*` 포함)다. 이 CSS가 아래쪽 아이콘 셋(`includes/footer.html:10-27`)과 경로 표시의 집 아이콘(`tags/breadcrumbs.html:11`)을 그린다.
2. **추천 방법과 이유** — 방법 A를 추천한다.

   | 견줄 것 | A. CSS와 글꼴을 저장소로 옮기고 앱을 뺀다 | B. CDN의 Font Awesome 링크로 바꾼다 |
   |---|---|---|
   | 하는 일 | 원본 `.venv`의 `wagtailfontawesome/static/wagtailfontawesome/css/fontawesome.css`와 `fonts/*`를 `bakerydemo/static/css/`와 `static/fonts/`로 복사한다. `head.html`은 `{% static 'css/fontawesome.css' %}` 링크로 바꾼다. 앱과 의존성은 뺀다 | `head.html`에 외부 CDN 링크를 넣고 앱을 뺀다 |
   | 파일 · 줄 | 설정 1줄, 의존성 1줄, `head.html` 2줄, 정적 파일 복사(새 파일) | 설정 1줄, 의존성 1줄, `head.html` 2줄 |
   | 화면 값 | 같은 CSS · 글꼴이라 모양이 같다(**추측** — K7 · K8을 브라우저로 사람이 본다) | CDN 판에 따라 모양이 달라질 수 있다 |
   | 위험 | CSS 안의 글꼴 상대 경로(`../fonts/`)가 맞아야 한다. 복사 뒤 확인한다 | 외부 서비스에 기대고, 화면을 열 때마다 외부로 요청이 나간다 |

   관리 화면의 `fa-*` 아이콘(`base/blocks.py:48,59,66`, `wagtail_hooks.py:43,51,64`)은 범위 밖이라 그대로 둔다. 관리 화면에서 아이콘이 비어 보일 수 있다(**추측**).
3. **바꿀 파일**: `bakerydemo/settings/base.py` · `requirements/base.txt` · `bakerydemo/templates/includes/head.html` · `bakerydemo/static/css/fontawesome.css`(새) · `bakerydemo/static/fonts/*`(새)
4. **건드리지 않을 파일**: `bakerydemo/static/js/*`
5. **함께 영향받는 화면**: 모든 화면의 아래쪽(K7), 하위 화면의 경로 표시(K8)
6. **영향 요약**: 파일 3개와 정적 파일을 바꾸면, 모든 화면 아래쪽 아이콘과 경로 표시 집 아이콘의 CSS 출처가 바뀐다.

### PR5 — `wagtail.contrib.modeladmin`(6.0에서 제거)

1. **원인**: `base/wagtail_hooks.py:1-2,71-72`와 `settings/base.py:57`이 쓴다. 8.1.1 wheel에는 `wagtail/contrib/modeladmin/`이 없다. 그래서 훅 파일을 불러올 때 실패한다.
2. **추천 방법과 이유** — 방법 A를 추천한다.

   | 견줄 것 | A. 외부 패키지 `wagtail-modeladmin` 2.5.0 | B. Wagtail 내장 `SnippetViewSet`으로 다시 쓰기 |
   |---|---|---|
   | 파일 · 줄 | import 1줄(`wagtail_modeladmin.options`), 설정 1줄, 의존성 1줄 | `wagtail_hooks.py` 전체(72줄) 다시 쓰기 |
   | 유저 화면 | 영향 없음(관리 화면 전용) | 같음 |
   | 위험 | 외부 패키지에 기댄다. 2.5.0이 Wagtail 8과 Django 6.1을 분류에 적었다 | 관리 메뉴 모양이 바뀔 수 있다(범위 밖이지만 변경량이 크다) |
3. **바꿀 파일**: `bakerydemo/base/wagtail_hooks.py` · `bakerydemo/settings/base.py` · `requirements/base.txt`
4. **건드리지 않을 파일**: 모델(`base/models.py` · `breads/models.py`의 스니펫 정의)
5. **함께 영향받는 화면**: 관리 화면 메뉴(범위 밖). 유저 화면은 불러오기만 영향을 받는다(K1)
6. **영향 요약**: 파일 3개를 바꾸면 관리 메뉴가 외부 패키지로 옮겨지고, 유저 화면은 그대로다.

### PR6 · PR11 — 검색어 기록(`Query`)과 검색 설정

1. **원인**
   - 0: `search/views.py:6`이 `wagtail.search.models.Query`를 불러오고, `:39-42`에서 검색할 때마다 기록한다.
   - 1: 8.1.1 wheel의 `wagtail/contrib/search_promotions/models.py`에 `Query` · `get` · `add_hit`가 있다(직접 확인). 즉 import 경로만 바꾸면 된다.
   - 2: **실제 DB의 검색어 기록이 지워진다(새로 확인한 위험).**
     - 8.1.1 wheel의 `search_promotions/migrations/0004_copy_queries.py`는 「6.0부터 아무것도 하지 않음」이다. 파일 주석이 그렇게 말한다.
     - `wagtail/search/migrations/0008_remove_query_and_querydailyhits_models.py`는 옛 표를 지운다.
     - 2.16 DB를 8.1로 한 번에 migrate하면 옛 표의 내용이 옮겨지지 않은 채 지워진다.
     - 지금 실제 DB에는 `wagtailsearch_query` 11행, `wagtailsearch_querydailyhits` 12행이 있다(읽기 전용으로 셈).
     - RN 5.0이 안내한 `copy_daily_hits_from_wagtailsearch` 명령도 8.1.1 wheel에는 없다.
   - 3: `settings/base.py:182`의 `'INDEX'`는 RN 8.0에서 `INDEX_PREFIX`로 바뀌었다. 검색 엔진이 별도 패키지 `modelsearch`로 옮겨졌고(`wagtail/search/index.py` = `from modelsearch.index import *`), 데이터베이스 백엔드 경로 `wagtail.search.backends.database`는 아직 있다.
2. **추천 방법과 이유**
   - import는 한 줄만 바꾼다.
   - 검색어 기록은 방법 A를 추천한다. 마이그레이션이 옮겨 주지 않고 지우는 데이터는 미리 빼 두었다가 다시 넣는다.

   | 견줄 것 | A. 빼 두었다가 다시 넣기 | B. 잃는 것을 받아들이기 |
   |---|---|---|
   | 하는 일 | 올리기 전에 원본 `.venv`로 `dumpdata wagtailsearch.query wagtailsearch.querydailyhits`를 파일로 뺀다. migrate한 뒤 모델 이름을 `wagtailsearchpromotions.*`로 바꿔 `loaddata`로 넣는다 | 그대로 migrate하고 `notes/decisions.md`에 적는다 |
   | 유저 화면 | 영향 없음(기록은 화면에 안 보인다) | 영향 없음 |
   | 데이터 | 측정의 「검색어 기록 수」가 11로 같다 | 11 → 0, `[데이터] 실패` |

   `'INDEX'`는 데이터베이스 백엔드가 쓰지 않는 값이라 지운다(**추측**: 백엔드 코드에서 쓰는지 고칠 때 확인한다).
3. **바꿀 파일**: `bakerydemo/search/views.py` · `bakerydemo/settings/base.py` (데이터는 파일 밖 작업)
4. **건드리지 않을 파일**: `search/views.py`의 검색 방식(DB 백엔드에서 모델 셋을 따로 찾는 부분 `:25-36`) — 결과 순서가 바뀌지 않게 둔다
5. **함께 영향받는 화면**: 검색(K23–K26), 위쪽 검색창(모든 화면)
6. **영향 요약**: 파일 2개를 바꾸고 데이터를 옮기면 검색 결과와 검색어 기록 수가 그대로다.

### PR13 — 예제 데이터 fixture가 8.1에서 들어가지 않는다 (근거가 「추측」에서 「코드 확인」으로 바뀜)

1. **원인**: `bakerydemo/base/fixtures/bakerydemo.json`(252개 객체) 가운데 두 갈래가 8.1에서 맞지 않는다. 8.1.1 wheel의 모델 정의와 필드 이름을 하나씩 대조했다.
   - `wagtailsearch.query` 3건, `wagtailsearch.querydailyhits` 3건: 이 모델은 8.1에 없다(위 PR6) → `loaddata`가 「Invalid model identifier」로 멈춘다(**추측**: 오류 문구는 실행해 보지 않았다).
   - `wagtailcore.grouppagepermission` 6건: 필드 `permission_type`(`add` · `edit` · `publish` · `lock`)이 8.1에서 없어지고 `permission`(auth.Permission FK)으로 바뀌었다(`wagtail/models/pages.py`의 `GroupPagePermission`). 실제 DB는 마이그레이션 `0086_populate_grouppagepermission_permission`이 옮겨 주지만, fixture는 옮겨 주지 않는다.
   - 나머지(page 20개 필드, site · collection · image · formsubmission)는 8.1에 모두 있다. `depth` · `numchild`는 treebeard에서 온다.
   - 영향: 테스트 DB에 예제 데이터를 넣는 길(K1–K42 전부의 전제)과 `load_initial_data`가 8.1에서 실패한다.
2. **추천 방법과 이유** — 방법 A를 추천한다.

   | 견줄 것 | A. 올리기 단계에서 fixture를 8.1 꼴로 고친다 | B. 테스트가 넣을 때 두 갈래를 걸러 낸다 |
   |---|---|---|
   | 하는 일 | 모델 이름 `wagtailsearch.*` → `wagtailsearchpromotions.*`. `permission_type: "add"` → `permission: ["add_page", "wagtailcore", "page"]`(자연 키) 꼴로 바꾼다 | 테스트 코드가 fixture를 읽어 두 갈래를 빼고 넣는다 |
   | 유저 화면 | 영향 없음(권한 · 검색 기록은 화면에 안 보인다) | 같음 |
   | 장점 | `load_initial_data`도 8.1에서 돈다. 테스트 코드가 단순하다 | 앱 데이터를 바꾸지 않는다 |
   | 위험 | 베이스라인 뒤 테스트 데이터의 출처 파일이 바뀐다 → K41(페이지 31 · 이미지 37 · 문의 1)이 지킨다. fixture를 고칠 때 사람에게 묻는다(권한 ask) | 테스트가 판 차이를 알아야 해서 복잡해진다 |
3. **바꿀 파일**: `bakerydemo/base/fixtures/bakerydemo.json`
4. **건드리지 않을 파일**: `bakerydemo/base/fixtures/media/*`
5. **함께 영향받는 화면**: 없음(데이터 넣는 길만). 다만 모든 테스트의 전제다
6. **영향 요약**: 파일 1개를 바꾸면 새 판에서 테스트와 `load_initial_data`가 예제 데이터를 넣을 수 있다.

### PR7 — `USE_L10N`

1. **원인**: `settings/base.py:152`. Django 5.0에서 설정이 없어졌다. 지역화는 늘 켜진 것으로 동작한다(**추측**: Django 릴리스 노트는 읽지 않았다). 지금도 `True`이므로 날짜 · 시간 꼴(`Feb. 8, 2019` · `9 a.m.`)은 같을 것으로 본다.
2. **추천**: 줄을 지운다. 표시 꼴은 K9 · K10 · K14 · K19가 지킨다.
3. **바꿀 파일**: `bakerydemo/settings/base.py` · 4. **건드리지 않을 파일**: 템플릿의 날짜 표시 · 5. **함께 영향받는 화면**: 블로그 날짜, 매장 영업시간 · 6. **영향 요약**: 1줄을 지워도 표시 꼴은 그대로여야 한다.

### PR9 · PR10 — 실제 DB와 API

- 실제 DB(`django_migrations` 185행, wagtailcore는 `0066`까지 적용)를 8.1의 마이그레이션으로 올린다. `GroupPagePermission`은 `0086`이 옮긴다(8.1.1 wheel에서 확인). 검색어 기록만 옮겨지지 않는다(PR6).
- API는 `api.py`의 import 경로(`wagtail.api.v2.views` · `router` · `images.api.v2.views` · `documents.api.v2.views`)가 8.1.1 wheel에 모두 있다. 응답의 키와 값이 그대로인지는 measure 해시와 K35–K40이 본다. 새 키가 붙는지는 **추측**이다.

### V5 — 원본에 이미 빠진 마이그레이션이 있다 (기능 고정 단계에서 찾음)

- 원본(`.venv`)에서 `makemigrations --check --dry-run`이 종료 코드 1을 낸다. 출력은 `Migrations for 'blog': bakerydemo\blog\migrations\0…`다(`check.py`의 V5 줄).
- 즉 올리기 전부터 `blog` 앱의 모델과 마이그레이션이 어긋나 있다. 판 올리기에서 V5를 통과하려면, 새 판에서 `makemigrations`로 마이그레이션을 더하고 그 내용(필드 변경만인지)을 읽어 확인해야 한다.
- 무엇이 어긋났는지는 아직 읽지 않았다 — **추측**: StreamField 쪽 정의 차이로 본다. 고칠 때 `makemigrations --dry-run -v 3`으로 확인한다.

## 2. 순서 제안 (fix-issue가 계획으로 받는다)

1. 설치: `.venv312` → `requirements/base.txt` 새 판 → `pip check`(V4)
2. 기계적 변환: `.\.venv312\Scripts\wagtail.exe updatemodulepaths bakerydemo`(PR3) → 패널 손질
3. 패키지 대체: wagtailfontawesome(PR4 · PR8), modeladmin(PR5), Query import(PR6), 설정(PR7 · PR11)
4. fixture(PR13) → `.venv312`에서 `check.py`
5. 실제 DB: 검색어 기록 빼 두기(원본 `.venv`로 dumpdata) → 백업 확인 → migrate → 검색어 기록 다시 넣기 → `update_index` → `check.py --label after`

## 3. 영향 범위 표와 다른 점 (`harness/CONTRACT.md`는 고치지 않았다)

- 「`base/fixtures/bakerydemo.json`」 줄의 근거에 `wagtailcore.grouppagepermission`(permission_type)을 더해야 한다. 지금은 `wagtailsearch.query`와 page 필드만 적혀 있다.
- 실제 DB 마이그레이션 줄에 「검색어 기록 11행 · 일별 기록 12행이 지워진다(0004가 아무것도 하지 않음)」를 더해야 한다.

## 4. 사람이 정할 것

| # | 정할 것 | 선택지와 결과 | 추천 |
|---|---|---|---|
| ① | Django 6.0과 6.1 | 6.0.11: 「Django 6」이라는 글자와 가장 가깝다 / 6.1.4: 최신이고 지원 기간이 더 길다(**추측**: Django 지원 일정은 확인하지 않음). 둘 다 Wagtail 8.1이 지원한다 | 6.1 |
| ② | PR4 아이콘 | A 저장소로 복사 / B CDN | A |
| ③ | PR5 관리 메뉴 | A wagtail-modeladmin / B SnippetViewSet | A |
| ④ | PR6 검색어 기록 | A 빼 두었다 다시 넣기 / B 잃기 | A |
| ⑤ | PR13 fixture | A fixture를 고침 / B 테스트가 거름 | A |
