"""목표 판 테스트 — V1–V6 (harness/CONTRACT.md 「목표 판」 표).

원본(.venv = Python 3.10 · Django 4.0 · Wagtail 2.16)에서는 실패가 정상이고, 올린 뒤(.venv312)에서 모두 통과해야 한다.
"""
import io
import re
import subprocess
import sys
from pathlib import Path

import django
import wagtail
from django.core.management import call_command
from django.test import SimpleTestCase

APP = Path(__file__).resolve().parent.parent / "bakerydemo"

# V6에서 찾는 지원이 끝난 경로(Wagtail 3.0에서 옮겨지고 5.0 · 6.0에서 지워짐)
RETIRED = [
    r"\bwagtail\.core\b", r"\bedit_handlers\b", r"\bStreamFieldPanel\b", r"\bImageChooserPanel\b",
    r"\bSnippetChooserPanel\b", r"\bcontrib\.modeladmin\b", r"wagtail\.search\.models import Query\b",
]


class TargetVersionTests(SimpleTestCase):
    databases = {"default"}  # V5의 makemigrations가 DB 연결을 연다

    # V1 Python 3.12로 돈다
    def test_v1_python_312(self):
        now = ".".join(map(str, sys.version_info[:3]))
        self.assertEqual(sys.version_info[:2], (3, 12), f"Python: 목표 3.12.x ↔ 지금 {now}")

    # V2 Django 6으로 돈다
    def test_v2_django_6(self):
        self.assertEqual(django.VERSION[0], 6, f"Django: 목표 6.x ↔ 지금 {django.get_version()}")

    # V3 Wagtail 8.1로 돈다
    def test_v3_wagtail_81(self):
        self.assertTrue(wagtail.__version__.startswith("8.1"), f"Wagtail: 목표 8.1.x ↔ 지금 {wagtail.__version__}")

    # V4 설치된 패키지끼리 충돌이 없다
    def test_v4_pip_check(self):
        result = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True)
        output = " / ".join((result.stdout + result.stderr).strip().splitlines()[:3])
        self.assertEqual(result.returncode, 0, f"pip check: 목표 종료 코드 0 ↔ 지금 {result.returncode} ({output})")

    # V5 Django 점검과 마이그레이션이 깨끗하다
    def test_v5_django_check_and_migrations(self):
        call_command("check", stdout=io.StringIO())  # 오류가 있으면 SystemCheckError
        out = io.StringIO()
        try:
            call_command("makemigrations", "--check", "--dry-run", stdout=out)
        except SystemExit as exit_:
            self.fail(f"makemigrations --check: 목표 새 마이그레이션 없음 ↔ 지금 종료 코드 {exit_.code} ({' / '.join(out.getvalue().split()[:12])})")

    # V6 지원이 끝난 경로를 앱 코드가 쓰지 않는다
    def test_v6_no_retired_paths(self):
        hits = []
        for path in sorted(APP.rglob("*.py")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if any(re.search(pattern, line) for pattern in RETIRED):
                    hits.append(f"{path.relative_to(APP.parent).as_posix()}:{number}")
        self.assertEqual(len(hits), 0, f"지원이 끝난 경로: 목표 0줄 ↔ 지금 {len(hits)}줄 (예: {', '.join(hits[:3])})")
