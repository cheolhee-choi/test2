# AGENTS.md — bakerydemo 레거시 현대화

이 저장소에서 일하는 에이전트(Claude 등)와 사람이 함께 보는 한 장이다. 내용은 세 가지다.
1. **현재 앱이 어떤 상태인지**
2. **무엇이 문제인지**
3. **어디까지 가면 끝인지**

자세한 근거는 `notes/`에 있다.

| 파일 | 내용 |
|---|---|
| `notes/request.md` | 요청과 유지할 기능 8줄 |
| `notes/keep.md` | 지킬 기능 체크리스트 K1–K42. 원본이 실제로 낸 값이다 |
| `notes/gap.md` | 차이 분석. 근거는 파일:줄과 Wagtail 릴리스 노트다 |
| `notes/problems.md` | 풀 문제 PR1–PR12, 완료 상태, 확인 방법 |

---

## 1. 현재 앱의 현황

### 무엇인가
- Wagtail(Django 기반 CMS) 공식 예제 빵집 사이트 **bakerydemo**다. 원본 커밋은 `64a1021`(2022-04-11)이다
- 이 저장소의 시작점은 커밋 하나와 태그 `legacy-start`다. 원본 그대로이고, 테스트 · CLAUDE.md · 권한 파일이 없다

### 누가 무엇을 쓰나 (범위)
| 누가 | 어디서 | 하는 일 |
|---|---|---|
| 유저 | 화면 `/` | 빵 · 매장 · 블로그 · 갤러리를 보고, 검색하고, 문의를 보낸다 |
| 외부 시스템 | `/api/v2/pages/` (+ `/images/`, `/documents/`) | 페이지 · 그림 데이터를 JSON으로 읽는다 |
| 범위 밖 | `/admin/`, `/django-admin/` | 관리 화면은 다루지 않는다. 다만 불러오기 실패로 사이트 전체가 막히는 것은 범위 안이다 |

### 구성과 판
| 구성 | 지금 판 | 목표 판 |
|---|---|---|
| Python | 3.10.22 (`.venv`) | **3.12** (`.venv312`, 키트 `..\.tools\python\cpython-3.12.16-*`) |
| Django | 4.0.10 | **6.x** |
| Wagtail | 2.16.3 | **8.1.x** |
| Pillow / Willow | 9.5.0 / 1.4.1 | Wagtail 8.1이 요구하는 판 |
| 화면 JS | jQuery 1.12.4 · bootstrap.js 3.3.7 · IE8용 html5shiv · respond | 그대로 둔다(아래 「하지 않는 것」) |
| 아이콘 | FontAwesome 글꼴(`wagtailfontawesome` 1.1.4) | 유저 화면의 모양은 그대로 |
| DB | SQLite `bakerydemodb`. 페이지 31 · 이미지 37 · 문의 기록 1 · 마이그레이션 185 | 같은 데이터 |

### 코드 지도
```
bakerydemo/            ← 저장소 맨 위 (manage.py, requirements/)
└── bakerydemo/        ← Django 프로젝트
    ├── settings/      base.py · dev.py(기본) · production.py(범위 밖)
    ├── urls.py · api.py
    ├── base/          홈 · 일반 페이지 · 갤러리 · 문의 폼 · 스니펫 · 메뉴 태그 · wagtail_hooks(modeladmin)
    ├── blog/          블로그 목록 · 글 · 태그 라우트(RoutablePageMixin)
    ├── breads/        빵 목록(12개씩 쪽 넘김) · 빵 · 원산지/종류/재료 스니펫
    ├── locations/     매장 목록 · 매장 · 영업시간 · 영업 상태(is_open)
    ├── search/        검색 뷰(DB 검색 백엔드)
    ├── templates/     화면 템플릿
    └── static/        CSS · JS · 글꼴
```

### 실행 명령 (Windows PowerShell, `modernize\bakerydemo`에서. 가상환경은 활성화하지 않는다)
| 하는 일 | 원본 | 올린 뒤 |
|---|---|---|
| 서버 | `.\.venv\Scripts\python.exe manage.py runserver 8040` | `.\.venv312\Scripts\python.exe manage.py runserver 8040` |
| 테스트 | `.\.venv\Scripts\python.exe manage.py test` | `.\.venv312\Scripts\python.exe manage.py test` |
| 점검 | `… manage.py check`, `… manage.py makemigrations --check --dry-run` | 같음 |
| 판 확인 | `..\.tools\python\cpython-3.12.16-*\python.exe ..\setup\kituv.py pip list -p .venv` (`.venv`에는 pip이 없다) | `.\.venv312\Scripts\python.exe -m pip show wagtail django` |
| DB 백업 · 되돌리기 | `Copy-Item bakerydemodb ..\bakerydemodb.before` · `Copy-Item ..\bakerydemodb.before bakerydemodb -Force` | |

---

## 2. 겪는 문제

### 근본 문제 넷 (서로 이어져 있다)
| 문제 | 왜 문제인가 | 이 사이트의 예 |
|---|---|---|
| **보안** | 알려진 취약점이 있는 판을 쓴다. 새 판으로 올려야만 막힌다 | 알려진 취약점 100건 이상. 절반은 Pillow 몫(2026-12-05 기준) |
| **묶인 의존성** | 하나만 올리면 다른 것이 깨진다 | Wagtail 2.16 → Pillow<10. Pillow 9.5에는 Python 3.12용 설치 파일이 없다 |
| **지원 끝난 프런트** | 화면 동작이 고친 판이 더 나오지 않는 JS에 기댄다 | ☰ 메뉴 접기 = jQuery 1.12.4 + bootstrap.js 3.3.7 |
| **테스트 0개** | 깨져도 무엇이 깨졌는지 모른다 | 유저 화면도 API도 테스트로 지켜지지 않는다 |

### 하나씩 올릴 수 없는 이유 (Wagtail 지원 표)
- Wagtail 8.1은 Python 3.11–3.15, Django 5.2/6.0/6.1만 지원한다
- Python 3.12를 지원하는 Wagtail은 5.2부터다. Django 6을 지원하는 Wagtail은 7.2부터다
- Django 4.0을 지원하는 Wagtail은 4.x까지다
- 그래서 **셋을 한 번에** 올린다

### 올리기를 막는 것 · 깨질 수 있는 것 (요약, 근거는 `notes/gap.md`)
| 갈래 | 내용 | 문제 번호 |
|---|---|---|
| 패키지 | `requirements/base.txt`가 `Django<4.1`, `wagtail<2.17`로 묶는다. 함께 올라갈 패키지(debug-toolbar, taggit, modelcluster, DRF, Pillow, Willow)도 있다 | PR1, PR2 |
| 코드 | `wagtail.core`, `wagtail.admin.edit_handlers`, `StreamFieldPanel` · `ImageChooserPanel` · `SnippetChooserPanel`(5.0에서 제거)을 앱 코드와 **마이그레이션 8개**가 불러온다 | PR3 |
| 패키지 | `wagtailfontawesome 1.1.4`가 `wagtail.core`와 `pkg_resources`에 기댄다 → 불러오기 실패 | PR4 |
| 코드 | `wagtail.contrib.modeladmin`(6.0에서 제거)을 `base/wagtail_hooks.py`가 쓴다 | PR5 |
| 코드 | `wagtail.search.models.Query`(6.0에서 옛 경로 제거)를 `search/views.py`가 쓴다 | PR6 |
| 설정 | `USE_L10N`(Django 5.0에서 제거), `WAGTAILSEARCH_BACKENDS.INDEX`(8.0에서 `INDEX_PREFIX`로 바뀜) | PR7, PR11 |
| 템플릿 | 아래쪽 · 경로 표시 아이콘이 `{% fontawesome_css %}`에 기댄다 | PR8 |
| 데이터 | 실제 DB를 2.16 → 8.1 마이그레이션으로 한 번에 올린다. 검색 색인과 검색어 기록이 옮겨진다 | PR9, PR11 |
| API | 새 판에서 응답 키나 값이 늘거나 바뀔 수 있다. v2 API는 8.2부터 지원 중단 경고가 난다 | PR10 |
| 테스트 | 0개 | PR12 |

### 원본 버그 — 고치지 않고 그대로 지킨다
- 화 · 목요일에는 매장이 늘 `currently closed`로 나온다. 코드의 요일은 `TUE`/`THU`, DB의 요일은 `TUES`/`THUR`이고, 비교가 naive `datetime.now()`다(`locations/models.py:185-197`)
- 태그 화면의 글 순서는 게시일순이 아니다. 태그 링크에 끝 `/`가 없어 301을 거친다(`blog/models.py:118-122,206-210`)
- 검색 화면의 탭 제목이 `Wagtail demo bakery`다
- 빵 검색 결과의 머리말만 콜론 없이 `Bread`다
- 매장 slug와 이름이 어긋난다(`/locations/new-york/` = Hof)

---

## 3. 완료 조건

아래 넷이 **모두 참**이면 끝이다.

| # | 완료 조건 | 확인 방법 | 확인 기준 |
|---|---|---|---|
| 1 | Wagtail 8.1 · Django 6 · Python 3.12로 돈다 | `.\.venv312\Scripts\python.exe --version`, `… -m pip show wagtail django`, `… -m pip check`, `… manage.py check` | 3.12.x / 8.1.x / 6.x. 충돌 · 오류 0 |
| 2 | 유저가 쓰는 기능이 그대로다 | 기능 중심 테스트(`notes/keep.md` K1–K34). 새 서버에서 원본 서버로 보았던 화면을 다시 본다 | 테스트가 모두 통과한다. 테스트 수가 고정할 때보다 줄지 않았다. 화면이 원본과 같다(☰ 메뉴 · 아이콘은 브라우저로 확인) |
| 3 | 외부 연동 API 응답과 DB 데이터가 그대로다 | 같은 테스트(K35–K42). 올리기 전후의 페이지 · 이미지 수 | `/api/v2/pages/` total 30, images 37. DB 페이지 31 · 이미지 37 · 문의 기록 1 |
| 4 | 기준점과 올린 결과가 커밋되어 있다 | `git log --oneline` · `git tag` · `git status` | 하네스 태그, 테스트 기준점 태그, 올린 커밋이 있다. 남은 변경이 없다 |

### 문제별 완료 상태
`notes/problems.md`의 PR1–PR12 표에 문제마다 「완료 상태」와 「확인 방법」이 있다. 완료 조건 넷은 PR1–PR12가 모두 풀리면 참이 된다.

---

## 4. 일하는 규칙

### 진행 순서
1. **기능 고정**: `notes/keep.md`의 한 줄이 테스트 하나다. 기대값은 **원본(`legacy-start` + `.venv`)이 실제로 낸 출력**이다. 테스트가 원본에서 모두 통과하는지 보고, 일부러 버그를 넣어 FAIL이 뜨는지 본다
2. **기준점**: 테스트를 커밋하고 태그를 단다. DB를 `..\bakerydemodb.before`로 복사한다
3. **한 번에 올리기**: `.venv312`를 만들어 목표 판을 설치한다. 테스트가 모두 통과할 때까지 앱 코드 · 설정 · 템플릿 · 의존성 파일을 고친다
4. **실제 DB 올리기**: 백업한 뒤 `migrate`를 돌리고 `update_index`로 색인을 다시 만든다. 전후 개수를 비교한다
5. **전후 비교 보고**: `notes/report.md`에 쓴다

### 지킬 것
- 테스트와 기대값(`tests/expected/` 등)은 **고치지 않는다**. 테스트가 실패하면 고치지 말고 멈춘 뒤 원인부터 보고한다
- 원본 가상환경 `.venv`와 태그 `legacy-start`는 건드리지 않는다
- 실제 DB `bakerydemodb`는 백업 없이 바꾸지 않는다. git은 DB와 가상환경을 되돌리지 못한다
- 커밋은 사람이 요청할 때만 한다. 태그 · push는 사람이 한다
- 판단(원본 버그 처리, 대체 패키지 선택, 달라진 출력의 수용 등)은 사람이 정한다. 까닭과 함께 `notes/decisions.md`에 한 줄씩 적는다
- 실패가 많아 원인을 가릴 수 없으면 기준점으로 돌아간다. 그다음 지원 표의 LTS(5.2 → 7.4 → 8.1) 순으로 나눠 올린다

### 하지 않는 것 (이번 목표 밖)
- 관리 화면(`/admin/`)의 모양과 동작
- 배포 설정과 의존성(`settings/production.py`, `requirements/production.txt`)
- ☰ 메뉴의 jQuery/bootstrap.js 교체. 지금 그대로 돌고, 바꾸면 K4가 깨질 위험이 있다 — 별도 과제
- 원본 버그 고치기

### 출력과 설명 규칙 — 단계를 건너뛰지 않고 자세히

모든 출력(답, 보고, 계획, 오류 설명, `notes/`에 쓰는 글)은 읽는 사람이 앞 단계를 몰라도 따라올 수 있게 쓴다. 결론으로 바로 뛰지 않는다.

1. **무엇을 하려는지 먼저 말한다.** 이번 단계의 목적과, 그것이 완료 조건이나 PR 번호 중 어디에 걸리는지 적는다.
2. **출발점을 적는다.** 지금 상태를 무엇으로 확인했는지 적는다. 예: 판 번호, 파일:줄, 명령 출력.
3. **한 단계에 한 가지만 한다.** 단계마다 다음 넷을 차례로 적는다.
   - 무엇을 했나: 실행한 명령이나 고친 파일:줄
   - 무엇이 나왔나: 출력 원문. 길면 핵심 줄을 원문 그대로 인용한다
   - 그것이 무슨 뜻인가: 해석
   - 그래서 다음에 무엇을 하나
4. **까닭을 잇는다.** 「A이므로 B」에서 A와 B 사이에 빠진 사실이 있으면 그 사실을 적는다.
   - 나쁜 예: 「Wagtail 8.1로 올리면 검색이 깨진다」
   - 좋은 예: 「`search/views.py:6`이 `wagtail.search.models.Query`를 불러온다 → 이 경로는 Wagtail 5.0에서 `wagtail.contrib.search_promotions`로 옮겨졌고 6.0에서 지워졌다(RN 5.0, RN 6.0) → 그래서 8.1에서는 이 줄에서 ImportError가 나고 `/search/`가 열리지 않는다」
5. **낯선 말은 처음 나올 때 풀어 쓴다.** 예: 마이그레이션, rendition, codemod, LTS. 한 문장으로 무엇이고 여기서 왜 나오는지 적는다.
6. **바꾼 것은 전후를 나란히 보인다.** 코드는 바꾸기 전과 뒤를, 출력은 원본과 지금을 나란히 놓는다.
7. **확인한 것과 짐작을 가른다.**
   - 직접 실행하거나 읽어서 확인한 것은 근거를 붙인다.
   - 확인하지 못한 것은 「추측」이라고 적고, 확인할 방법을 함께 적는다.
8. **끝에는 세 가지를 둔다.**
   - 결론: 한두 줄
   - 근거 표: 파일:줄, 명령, 출력
   - 내가 판단할 것: 선택지와 각 선택지의 결과

짧게 줄이기보다 빠짐없이 쓰는 쪽을 고른다. 다만 같은 내용을 되풀이하지는 않는다.
