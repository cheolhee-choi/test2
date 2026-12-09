# bakerydemo — 레거시 현대화

2022-04-11에 멈춘 Wagtail 예제 사이트를 현행 판으로 올린다. 풀 문제와 완료 상태는 `notes/problems.md`에 있다.

- 현황 · 겪는 문제 · 완료 조건 · 출력과 설명 규칙의 자세한 내용: `AGENTS.md` — 계획을 세우거나 보고를 쓰기 전에 읽는다.
- 검증 기준(지킬 기능 K · 목표 판 V · 변경 범위): `harness/CONTRACT.md` · 검증 도구 설명: `harness/README.md`

## 목표

- Wagtail 8.1 · Django 6 · Python 3.12로 올린다.
- 지킬 것은 `notes/request.md`의 「유지할 기능」대로다. 올린 뒤에도 그대로여야 한다.

## 폴더

폴더마다 Claude가 해도 되는 일이다.

| 폴더 | 역할 | Claude 권한 |
|---|---|---|
| `notes/` | 기록: 요청 · 체크리스트 · 차이 분석 · 문제 | 묻지 않고 쓴다 |
| `tests/expected/` | 기능 중심 테스트의 기대값 | 고치지 않는다 |
| `requirements/` | 의존성 파일 | 고칠 때마다 묻는다 |
| `.claude/` | 스킬 · 권한 설정 | 고칠 때마다 묻는다 |
| `harness/` | 검증 도구(`.py`) · 검증 기준(`CONTRACT.md`) | `.py`는 고치지 않는다. `CONTRACT.md`는 고칠 때마다 묻고, 베이스라인 태그 뒤로는 고치지 않는다 |

## 실행 환경

가상환경을 활성화하지 않고 앱 Python을 경로로 부른다. 명령은 이 폴더에서 Windows PowerShell 표기로 실행한다.

| 하는 일 | 명령 |
|---|---|
| 앱 Python | `.\.venv\Scripts\python.exe` |
| 서버 | `.\.venv\Scripts\python.exe manage.py runserver 8040` |
| 테스트 | `.\.venv\Scripts\python.exe manage.py test` |

## 검사 명령

검증 기준의 번호마다 한 줄로 결과를 보는 명령이다(`harness/README.md`). 올린 뒤에는 `.venv`를 `.venv312`로 바꿔 친다.

| 하는 일 | 명령 |
|---|---|
| 검사(회귀 K + 목표 판 V) | `.\.venv\Scripts\python.exe harness\check.py` |
| 검사 + 측정(올리기 전) | `.\.venv\Scripts\python.exe harness\check.py --label before` |
| 검사 + 측정 + 비교 + 범위(올린 뒤) | `.\.venv312\Scripts\python.exe harness\check.py --label after` |
| 뮤테이션 목록 | `.\.venv\Scripts\python.exe harness\mutate.py --list` |
| 뮤테이션 모두 | `.\.venv\Scripts\python.exe harness\mutate.py all` |

- 명령은 한 줄에 하나씩 친다. 앞에 `cd … &&`를 붙이지 않는다.
- 테스트 결과는 검사 출력에서만 옮긴다. 출력의 요약 줄(`[회귀 테스트] …` · `[범위] …`)을 그대로 붙인다.

## 공통 규칙

1. 목표 판으로 한 번에 올린다.
2. 테스트가 실패하면 테스트와 기대값은 그대로 두고 멈춘다.
3. 커밋은 사람이 요청할 때만 Claude가 한다. 태그와 push는 사람이 한다.

## 보고 형식

1. 결론 한 줄
2. 근거가 있는 표: 항목 | 결과 | 근거(파일:줄 또는 명령 출력)
3. 사람이 판단할 것

- 확인하지 못한 것은 「추측」이라고 적는다.
