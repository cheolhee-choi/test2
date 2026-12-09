"""[명령 3] 뮤테이션 — 일부러 넣은 버그를 내 테스트가 잡는지 확인한다. module/app/harness/mutate.py 와 같은 방식.

    .\\.venv\\Scripts\\python.exe harness\\mutate.py --list           # 목록과, 지금 코드에 적용할 수 있는지
    .\\.venv\\Scripts\\python.exe harness\\mutate.py all              # 모두 하나씩
    .\\.venv\\Scripts\\python.exe harness\\mutate.py <이름> [<이름> …]

테스트가 「통과한다」는 것만으로는 그 테스트가 쓸모 있는지 알 수 없다. 그래서 거꾸로 확인한다:
저장소의 임시 복사본에 작은 버그를 하나 넣고 회귀 테스트(tests.test_features)를 돌려, 테스트가 실패해야 정상이다.

    테스트가 실패한다      → 잡았다: 내 테스트가 그 버그를 막는다
    테스트가 통과한다      → 놓쳤다: 그 기능의 테스트 데이터나 기대값을 보강한다
    테스트가 돌지 않았다   → 판단할 수 없음: 테스트 파일 이름 · 불러오기 오류부터 고친다

원본 코드 · 실제 DB(bakerydemodb) · 가상환경은 건드리지 않는다. 복사본은 끝나면 지운다.
일부러 버그를 넣고 git restore로 되돌리는 일을 대신해, 작업 폴더를 한 번도 바꾸지 않고 같은 확인을 한다.
"""

import argparse
import fnmatch
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import TEST_FILES, require_venv, utf8_stdout  # noqa: E402
from harness.mutations import MUTATIONS  # noqa: E402

utf8_stdout()

# 복사본에 넣지 않는 것: 가상환경 · git 기록 · 캐시 · 측정 기록 · 실제 DB(테스트는 별도 테스트 DB를 만든다)
SKIP_DIRS = {".git", "__pycache__", "results", "node_modules", "collect_static"}
SKIP_FILES = {"bakerydemodb", "bakerydemodb-journal"}


def copy_repo(dest):
    def ignore(directory, names):
        return [n for n in names if n in SKIP_DIRS or n in SKIP_FILES or n.startswith(".venv")]

    shutil.copytree(ROOT, dest, ignore=ignore)


def apply(root, mutation):
    """복사본(root)에 뮤테이션을 적용하고 바꾼 파일 목록을 돌려준다. 찾을 글이 없으면 ValueError."""
    changed = []
    for step in mutation["edits"]:
        files = [p for p in root.rglob("*") if p.is_file() and fnmatch.fnmatch(p.relative_to(root).as_posix(), step["files"])]
        files = [p for p in files if not any(part in ("tests", "migrations") for part in p.relative_to(root).parts)]
        hit = False
        for file in sorted(files):
            text = file.read_text(encoding="utf-8")
            count = text.count(step["find"])
            if count:
                new = text.replace(step["find"], step["replace"]) if step.get("all", True) else text.replace(step["find"], step["replace"], 1)
                file.write_text(new, encoding="utf-8")
                changed.append(f"{file.relative_to(root).as_posix()} ({count}곳)")
                hit = True
        if not hit:
            raise ValueError(f"'{step['files']}'에서 바꿀 부분을 찾지 못함: {step['find'][:60]!r}")
    return changed


def applicable(mutation):
    """지금 작업 폴더의 코드에 적용할 수 있나(읽기만 한다)."""
    for step in mutation["edits"]:
        files = [p for p in ROOT.rglob(step["files"].split("/")[-1]) if fnmatch.fnmatch(p.relative_to(ROOT).as_posix(), step["files"])]
        if not any(step["find"] in p.read_text(encoding="utf-8") for p in files):
            return False
    return True


def not_run_reason(out):
    failed_import = re.findall(r"ERROR: (\w+) \(unittest\.loader\._FailedTest", out)
    if failed_import:
        return f"테스트 파일을 불러오지 못함: {', '.join(dict.fromkeys(failed_import))}"
    ran = re.search(r"^Ran (\d+) tests?", out, flags=re.M)
    if not ran or int(ran.group(1)) == 0:
        tail = next((x.strip() for x in reversed(out.splitlines()) if x.strip()), "")
        return f"실행된 테스트가 0개 — {tail[:120]}"
    return None


def failed_tests(out):
    return list(dict.fromkeys(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", out, flags=re.M)))


def run_one(mutation, labels):
    with tempfile.TemporaryDirectory(prefix="bakery-mutant-") as tmp:
        root = Path(tmp) / "repo"
        copy_repo(root)
        try:
            changed = apply(root, mutation)
        except ValueError as error:
            return "적용할 수 없음", str(error), 0.0
        started = time.perf_counter()
        r = subprocess.run([sys.executable, "manage.py", "test", *labels, "--noinput"], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        seconds = time.perf_counter() - started
        reason = not_run_reason(out)
        if reason:
            return "판단할 수 없음", reason, seconds
        if r.returncode == 0:
            return "놓쳤다", f"바꾼 곳: {' · '.join(changed)} — 테스트가 모두 통과했다", seconds
        return "잡았다", "실패한 테스트: " + " · ".join(failed_tests(out)[:4]), seconds


def main():
    parser = argparse.ArgumentParser(description="뮤테이션: 일부러 넣은 버그를 회귀 테스트가 잡는지 본다")
    parser.add_argument("names", nargs="*", help="뮤테이션 이름들, 또는 all")
    parser.add_argument("--list", action="store_true", help="목록과 적용 가능 여부만 보인다")
    parser.add_argument("--tests", nargs="*", default=[TEST_FILES["features"][0]], help="돌릴 테스트 라벨(기본 tests.test_features)")
    args = parser.parse_args()

    if args.list or not args.names:
        print(f"[뮤테이션 목록] {len(MUTATIONS)}개 — 지금 코드에 적용할 수 있나")
        for m in MUTATIONS:
            print(f"  {'적용 가능' if applicable(m) else '적용 불가'}  {m['name']:24s} {'·'.join(m['keeps']):8s} {m['what']}")
        return 0

    require_venv()
    if not TEST_FILES["features"][1].exists():
        print("[중단] tests/test_features.py 가 없습니다 — 「기능 고정」 단계에서 테스트를 먼저 만든다.")
        return 1
    chosen = MUTATIONS if args.names == ["all"] else [m for m in MUTATIONS if m["name"] in args.names]
    unknown = sorted(set(args.names) - {m["name"] for m in MUTATIONS} - {"all"})
    if unknown:
        parser.error(f"모르는 이름: {', '.join(unknown)} (--list로 본다)")

    caught = counted = 0
    for m in chosen:
        verdict, detail, seconds = run_one(m, args.tests)
        if verdict in ("잡았다", "놓쳤다"):
            counted += 1
            caught += verdict == "잡았다"
        print(f"  {verdict:8s} {m['name']:24s} {'·'.join(m['keeps']):8s} {m['what']} ({seconds:.0f}초)")
        print(f"           {detail}")
    print(f"=> {counted}개 중 {caught}개 잡았다" + (f" · 세지 않음 {len(chosen) - counted}개" if counted < len(chosen) else ""))
    return 0 if counted and caught == counted else 1


if __name__ == "__main__":
    sys.exit(main())
