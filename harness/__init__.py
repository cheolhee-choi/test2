"""검증 도구 묶음 — module/app/harness 의 평가 방식을 이 저장소(판 올리기 한 문제)에 맞게 옮긴 것.

    check.py · measure.py · mutate.py   사람과 Claude가 실행하는 명령 셋
    mutations.py                        일부러 넣는 버그 목록(mutate.py가 읽는다)
    CONTRACT.md                         검증 기준(사람과 Claude가 채우는 기록 — 도구가 아니다)

이 파일에는 세 명령이 함께 쓰는 것만 둔다.
    - 저장소 위치 · 출력 인코딩 · 가상환경 확인 · 지금 판 한 줄
    - 검증 기준 읽기(contract_*): 「지킬 기능」 표 · 「목표 판」 표 · 「바꿀 파일」 · 「건드리지 않을 파일」
    - 테스트 실행과 번호별 묶기(run_tests · find_tests · test_id)

모듈 앱과 달라진 점(이 저장소의 사정):
    - 문제가 하나(판 올리기)라 번호 N이 없다. CONTRACT.md 한 장, 테스트 파일 두 개다.
    - 「재현 테스트」 자리에 「목표 판 테스트」(V번호)가 있다. 올리기 전(.venv)에는 실패가 정상, 올린 뒤(.venv312)에는 통과한다.
    - 기대값은 업무 규칙으로 계산한 값이 아니라 2022 원본(태그 legacy-start + .venv)이 실제로 낸 값이다(특성 테스트).
    - 두 가상환경(.venv = Python 3.10, .venv312 = Python 3.12)에서 모두 돌아야 하므로 Python 3.10 문법만 쓴다.
"""

import fnmatch
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

# 저장소 맨 위(manage.py가 있는 곳). 모든 도구가 경로를 이 값 기준으로 만든다.
ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "harness" / "CONTRACT.md"
RESULTS = ROOT / "harness" / "results"

# 이름 규칙 — 체크리스트의 한 줄이 검사 출력의 한 줄이 되기까지 잇는 고리
#   notes/keep.md 의 K12  →  CONTRACT.md 「지킬 기능」 표의 K12  →  tests/test_features.py 의 test_k12_…  →  출력의 K12 줄
TEST_FILES = {
    "features": ("tests.test_features", ROOT / "tests" / "test_features.py"),  # 회귀(K): 올리기 전후 모두 통과
    "target": ("tests.test_target", ROOT / "tests" / "test_target.py"),        # 목표 판(V): 올리기 전 실패가 정상
}
TEST_ID = re.compile(r"test_([a-z]+\d+)_")
RESULT_LINE = re.compile(r"^(test_\w+) \(([\w.]+)\)")
FAILED_IMPORT = "unittest.loader._FailedTest"  # 파일을 불러오지 못하면 unittest가 이 가짜 테스트로 보고한다

VENV_PYTHON = {
    "원본(.venv)": r".\.venv\Scripts\python.exe",
    "올린 뒤(.venv312)": r".\.venv312\Scripts\python.exe",
}


def utf8_stdout():
    """한글 출력이 깨져도 멈추지 않게 한다(Windows 콘솔의 cp949 대비). 줄 단위로 바로 내보낸다."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass


def require_venv():
    """Django가 없는 Python(가상환경 밖)으로 실행했으면 맞는 명령을 알려 주고 멈춘다."""
    if importlib.util.find_spec("django") is not None:
        return
    script = Path(sys.argv[0]).name
    args = " ".join(sys.argv[1:])
    print(f"[중단] 이 Python에는 Django가 없습니다(가상환경 밖): {sys.executable}")
    print("  저장소 맨 위(manage.py가 있는 폴더)에서 가상환경의 Python으로 다시 실행하세요.")
    for name, python in VENV_PYTHON.items():
        print(f"  {name:16s} {python} harness\\{script} {args}".rstrip())
    sys.exit(2)


def versions_line():
    """[환경] 한 줄: 지금 어느 가상환경의 어떤 판으로 검사하는지. 원본과 올린 뒤를 섞어 읽지 않게 맨 위에 찍는다."""
    import django

    try:
        import wagtail

        wagtail_version = wagtail.__version__
    except Exception as error:  # noqa: BLE001 — 불러오기 실패도 그대로 보여 준다
        wagtail_version = f"불러오지 못함({type(error).__name__})"
    python = ".".join(map(str, sys.version_info[:3]))
    try:
        where = Path(sys.executable).resolve().relative_to(ROOT).parts[0]
    except ValueError:
        where = sys.executable
    return f"[환경] {where} — Python {python} · Django {django.get_version()} · Wagtail {wagtail_version}"


# ---------------------------------------------------------------- 검증 기준(CONTRACT.md) 읽기
# 도구가 기계로 읽는 곳은 넷이다. 이 제목의 첫머리와 표의 번호는 문서를 고쳐 쓸 때도 그대로 둔다.
#   1. 「## 지킬 기능 …」 표       회귀 테스트의 번호(K)와 한 줄 문구
#   2. 「## 목표 판 …」 표         목표 판 테스트의 번호(V)와 한 줄 문구
#   3. 「- 바꿀 파일 …:」 줄        [범위]가 허용하는 파일(백틱 안의 경로나 * 무늬)
#   4. 「- 건드리지 않을 파일 …:」 줄  [범위]가 바뀌면 실패로 보는 파일(바꿀 파일보다 먼저 본다)
ROW = re.compile(r"\|\s*([A-Z]+\d+)\s*\|\s*([^|]+?)\s*\|")
BACKTICK = re.compile(r"`([^`]+)`")


def contract_text():
    return CONTRACT.read_text(encoding="utf-8")


def contract_items():
    """({K번호: 문구}, {V번호: 문구}) — 표에 적힌 순서 그대로."""
    sections = {"지킬 기능": {}, "목표 판": {}}
    current = None
    for line in contract_text().splitlines():
        if line.startswith("## "):
            current = next((name for name in sections if line[3:].startswith(name)), None)
            continue
        row = ROW.match(line)
        if row and current:
            sections[current][row.group(1)] = row.group(2).replace("`", "")
    return sections["지킬 기능"], sections["목표 판"]


def contract_patterns(label):
    """「- <label> …:」 줄의 백틱 안 경로 · 무늬 목록. 줄이 없으면 빈 목록."""
    for line in contract_text().splitlines():
        if line.startswith(f"- {label}"):
            return [p.strip().replace("\\", "/") for p in BACKTICK.findall(line.split(":", 1)[-1])]
    return []


def matches(path, patterns):
    return any(fnmatch.fnmatch(path, p) for p in patterns)


# ---------------------------------------------------------------- 테스트 실행
def find_tests():
    """{"features": 라벨 또는 None, "target": 라벨 또는 None} — 이름 규칙에 맞는 파일이 있을 때만."""
    return {kind: (label if file.exists() else None) for kind, (label, file) in TEST_FILES.items()}


def test_id(name):
    """test_k12_tag_filter → "K12". 번호로 시작하지 않으면 None."""
    match = TEST_ID.match(name)
    return match.group(1).upper() if match else None


def short_message(text):
    """실패 한 줄을 화면용으로 줄인다: 테스트가 붙인 설명(' : ' 뒤)이 있으면 그것만."""
    text = re.sub(r"^\w*(Error|Exception):\s*", "", text.strip())
    if " : " in text:
        text = text.split(" : ", 1)[1]
    return text[:110]


def run_tests(labels, cwd=ROOT):
    """manage.py test 를 하위 프로세스로 돌린다(불러오기 오류로 깨져도 검사 도구는 살아서 보고한다).

    돌려주는 값: {"tests": [(이름, 통과?, 실패 한 줄)], "broken": [(이름, 오류 한 줄)], "ran": 실행 수, "ok": 종료 코드 0?, "out": 원문}
    """
    r = subprocess.run(
        [sys.executable, "manage.py", "test", *labels, "--noinput", "-v", "2"],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    lines = out.splitlines()

    names, broken = [], {}
    for line in lines:
        match = RESULT_LINE.match(line)
        if not match:
            continue
        if match.group(2).startswith(FAILED_IMPORT):
            broken.setdefault(match.group(1), "")
        elif match.group(1) not in names:
            names.append(match.group(1))

    failed = {}
    for i, line in enumerate(lines):
        match = re.match(r"(FAIL|ERROR): (test_\w+) \(([\w.]+)\)", line)
        if not match:
            continue
        block = []
        for following in lines[i + 2:i + 60]:
            if following.startswith(("=====", "-----")):
                break
            block.append(following)
        if match.group(3).startswith(FAILED_IMPORT):
            broken[match.group(2)] = next((x.strip() for x in reversed(block) if x.strip()), "")
            continue
        message = next((x for x in block if re.match(r"\w*(Error|Exception)\b", x.strip())), match.group(1))
        failed.setdefault(match.group(2), short_message(message))

    # 테스트 DB를 만드는 단계(마이그레이션)에서 깨지면 테스트 이름이 하나도 안 나온다 — 그 오류 한 줄을 남긴다
    if not names and not broken and r.returncode != 0:
        last = next((x.strip() for x in reversed(lines) if x.strip()), "알 수 없는 오류")
        broken["(테스트 시작 전)"] = last[:160]

    tests = [(name, name not in failed, failed.get(name, "")) for name in names]
    ran = next((int(m.group(1)) for line in lines for m in [re.match(r"Ran (\d+) tests?", line)] if m), 0)
    return {"tests": tests, "broken": list(broken.items()), "ran": ran, "ok": r.returncode == 0, "out": out}


def tests_by_id(result):
    """{번호: [(이름, 통과?, 메시지)]} — 한 번호에 테스트가 여럿일 수 있다."""
    grouped = {}
    for name, ok, message in (result or {}).get("tests", []):
        key = test_id(name)
        if key:
            grouped.setdefault(key, []).append((name, ok, message))
    return grouped


def git(*args):
    """git 명령의 (종료 코드, 비어 있지 않은 출력 줄 목록)."""
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, [line.strip() for line in r.stdout.splitlines() if line.strip()]
