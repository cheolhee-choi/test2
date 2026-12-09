"""[명령 1] 검사 — 테스트를 돌려 검증 기준(CONTRACT.md)의 번호마다 한 줄로 보여 준다.

    .\\.venv\\Scripts\\python.exe harness\\check.py                    # 회귀 테스트(K) + 목표 판 테스트(V)
    .\\.venv\\Scripts\\python.exe harness\\check.py --label before     # + 측정(올리기 전 데이터 · API를 저장)
    .\\.venv312\\Scripts\\python.exe harness\\check.py --label after   # + 측정 + before와 비교 + [범위] 확인

module/app/harness/check.py 의 순서를 그대로 따른다: 환경 → 회귀 → 목표 판(모듈의 「재현」 자리) → 측정 · 비교 → 범위.

종료 코드: 0 = 지킬 기능이 모두 통과하고(측정 · 비교 · 범위를 했다면 그것도) 문제없음, 1 = 그 밖.
목표 판 테스트의 실패는 올리기 전(--label after가 아닐 때)에는 종료 코드에 넣지 않는다 — 원본 판에서는 실패하는 것이 정상이다.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import (  # noqa: E402
    contract_items, contract_patterns, find_tests, git, matches, require_venv, run_tests, test_id, tests_by_id,
    utf8_stdout, versions_line,
)

utf8_stdout()

MAKE_TESTS = "「기능 고정」 단계에서 만든다"
# 베이스라인 태그 뒤 바뀌면 안 되는 곳(테스트 · 기대값 · 검증 도구 · 검증 기준). 측정 기록(harness/results)은 git이 무시한다.
LOCKED = ("tests/", "harness/")
# 사람의 기록 · 하네스 설정. 언제든 바뀌어도 된다(보지 않는다).
OWN = ("notes/", ".claude/", "CLAUDE.md", "AGENTS.md")
DEFAULT_BASE = "baseline"


def print_section(title, items, result, strict):
    """[제목] N개 중 M개 통과 + 번호마다 한 줄. 표에 없는 번호의 테스트 · 테스트가 없는 번호도 알린다."""
    grouped = tests_by_id(result)
    passed = 0
    lines = []
    for key, text in items.items():
        found = grouped.get(key, [])
        if not found:
            lines.append(f"  없음  {key} {text} — 이 번호의 테스트(test_{key.lower()}_…)가 없다")
            continue
        bad = [(name, message) for name, ok, message in found if not ok]
        if bad:
            lines.append(f"  실패  {key} {text} — {bad[0][1] or bad[0][0]}")
        else:
            passed += 1
            lines.append(f"  통과  {key} {text}")
    print(f"[{title}] {len(items)}개 중 {passed}개 통과")
    for line in lines:
        print(line)
    stray = sorted(key for key in grouped if key not in items)
    if stray:
        print(f"  [주의] 검증 기준 표에 없는 번호의 테스트: {' · '.join(stray)} — 표에 줄을 더하거나 테스트 이름을 고친다")
    for name, error in (result or {}).get("broken", []):
        print(f"  [불러오지 못함] {name} — {error}")
    unnamed = [name for name, _, _ in (result or {}).get("tests", []) if test_id(name) is None]
    if unnamed:
        print(f"  [주의] 번호로 시작하지 않는 테스트 {len(unnamed)}개: {' · '.join(unnamed[:5])}")
    ok = passed == len(items) and not (result or {}).get("broken")
    return ok if strict else True


def run_measure(label):
    """measure.py 를 하위 프로세스로 돌린다(측정은 Django를 띄우고, 실패해도 검사 도구는 살아 있어야 한다)."""
    print(f"[측정] harness\\measure.py --label {label}")
    r = subprocess.run([sys.executable, str(ROOT / "harness" / "measure.py"), "--label", label],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or "").rstrip())
    if r.returncode != 0:
        print((r.stderr or "").rstrip()[-1500:])
    return r.returncode == 0


def run_compare(before, after):
    r = subprocess.run([sys.executable, str(ROOT / "harness" / "measure.py"), "--compare", before, after],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout or "").rstrip())
    return r.returncode == 0


def check_scope(base):
    """[범위] — 베이스라인 태그 뒤 바뀐 파일이 「바꿀 파일」 안에만 있고, 테스트 · 검증 도구는 그대로인가.

    테스트가 통과했다는 사실만으로는 「약속한 대로 고쳤다」를 알 수 없어서 따로 본다(module/app/harness/core/scope.py와 같은 생각).
    """
    code, _ = git("rev-parse", "--verify", "--quiet", base)
    if code != 0:
        print(f"[범위] {base} 태그가 없어 확인하지 않았습니다. 「기능 고정」 끝에 테스트와 검증 기준을 커밋한 그 커밋에 "
              f"명령 창에서 git tag {base} 로 태그를 단 뒤 다시 실행합니다(다른 이름이면 --base <태그>).")
        return True  # 태그를 아직 달지 않은 것은 실패가 아니다(안내만 한다)
    code, _ = git("merge-base", "--is-ancestor", base, "HEAD")
    if code != 0:
        print(f"[범위] 확인 못 함 — {base} 태그가 지금 브랜치의 조상이 아니다. 이 브랜치의 베이스라인 태그를 --base <태그>로 준다.")
        return False

    allowed = contract_patterns("바꿀 파일")
    forbidden = contract_patterns("건드리지 않을 파일")
    _, changed = git("diff", "--name-only", base, "--", ".")
    _, added = git("ls-files", "--others", "--exclude-standard")  # 아직 커밋하지 않은 새 파일
    files = sorted(set(changed) | set(added))
    locked = [f for f in files if f.startswith(LOCKED)]
    others = [f for f in files if not f.startswith(LOCKED + OWN)]
    blocked = [f for f in others if matches(f, forbidden)]
    outside = [f for f in others if f not in blocked and not matches(f, allowed)]
    inside = [f for f in others if f not in blocked and f not in outside]

    if not allowed:
        print("[범위] 확인 못 함 — harness/CONTRACT.md 의 「- 바꿀 파일」 줄이 비어 있다.")
        return False
    parts = [f"바꿀 파일 무늬 안에서 {len(inside)}개 바뀜",
             f"건드리지 않을 파일 {len(blocked)}개" + (f"({' · '.join(blocked)})" if blocked else ""),
             f"범위 밖 {len(outside)}개" + (f"({' · '.join(outside)})" if outside else ""),
             "테스트 · 기대값 · 검증 도구 그대로" if not locked else f"테스트 · 검증 도구 바뀜 {len(locked)}개({' · '.join(locked)})"]
    ok = not blocked and not outside and not locked
    print(f"[범위] {'통과' if ok else '실패'} — {base} 뒤 " + " · ".join(parts))
    return ok


def main():
    parser = argparse.ArgumentParser(description="검사: 회귀 테스트(K) · 목표 판 테스트(V), --label이면 측정 · 비교 · 범위까지")
    parser.add_argument("--label", help="측정 이름(before · after). 주면 측정하고, before가 아니면 before와 비교하고 [범위]를 본다")
    parser.add_argument("--base", default=DEFAULT_BASE, help=f"[범위]가 비교할 베이스라인 태그(기본 {DEFAULT_BASE})")
    args = parser.parse_args()
    require_venv()

    print(versions_line())
    features, targets = contract_items()
    found = find_tests()
    exit_ok = True

    # 1) 회귀 테스트: 지킬 기능이 모두 살아 있는가(올리기 전후 모두 통과해야 한다)
    if found["features"]:
        exit_ok &= print_section("회귀 테스트", features, run_tests([found["features"]]), strict=True)
    else:
        print(f"[회귀 테스트] 테스트 파일 없음: tests/test_features.py — {MAKE_TESTS}")
        exit_ok = False

    # 2) 목표 판 테스트: 목표 판에 닿았는가(올리기 전 실패가 정상, 올린 뒤 통과)
    after = bool(args.label) and args.label != "before"
    if found["target"]:
        result = run_tests([found["target"]])
        ok = print_section("목표 판 테스트", targets, result, strict=after)
        if not after:
            print("  (올리기 전에는 실패가 정상이다 — 종료 코드에 넣지 않는다)")
        exit_ok &= ok
    else:
        print(f"[목표 판 테스트] 테스트 파일 없음: tests/test_target.py — {MAKE_TESTS}")
        exit_ok &= not after

    # 3) 측정 → before와 비교 → [범위]
    if args.label:
        exit_ok &= run_measure(args.label)
        if after:
            exit_ok &= run_compare("before", args.label)
            exit_ok &= check_scope(args.base)
    return 0 if exit_ok else 1


if __name__ == "__main__":
    sys.exit(main())
