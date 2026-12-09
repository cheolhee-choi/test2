"""[명령 2] 측정 — 실제 DB(bakerydemodb)의 데이터와 외부 연동 API 응답을, 올리기 전후에 같은 방법으로 잰다.

    .\\.venv\\Scripts\\python.exe harness\\measure.py --label before      # 올리기 전(원본 가상환경 · 원본 DB)
    .\\.venv312\\Scripts\\python.exe harness\\measure.py --label after    # 올린 뒤(새 가상환경 · migrate한 DB)
    .\\.venv312\\Scripts\\python.exe harness\\measure.py --compare before after

보통은 check.py --label before|after 가 이 명령을 부른다.

무엇을 재나 — 완료 조건 3 「외부 연동 API 응답과 DB 데이터가 그대로다」(notes/keep.md K35–K42, notes/problems.md PR9 · PR10)
    수         페이지 · 공개 페이지 · 이미지 · 문서 · 문의 기록 · 검색어 기록 · 스니펫 · 영업시간 줄 · 태그
    API 수     /api/v2/pages/ · /api/v2/images/ 의 total_count
    API 해시   응답 JSON을 줄여 계산한 값(sha256 앞 12자). 키나 값이 글자 하나라도 바뀌면 달라진다
               - 목록(순서 그대로) · 목록(순서 무시) · 페이지마다 상세 · 이미지 목록
    참고       rendition 수 — 새 판이 그림을 다시 만들 수 있어 비교에서 뺀다(차이가 나도 실패가 아니다)

읽기만 한다: DB에는 count와 API GET만 보낸다. 화면(HTML)은 열지 않는다 — 화면을 열면 그림 rendition이 새로 만들어지거나
검색어가 기록되어 실제 DB가 바뀐다(화면은 기능 중심 테스트가 테스트 DB에서 본다).
결과: harness/results/measure-<이름>.json (git에 올리지 않는다).
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import RESULTS, require_venv, utf8_stdout, versions_line  # noqa: E402

utf8_stdout()

REFERENCE = "참고: "  # 이 머리말이 붙은 지표는 비교표에 보이되 차이로 세지 않는다


def short_hash(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:12]


def api_all(client, path):
    """API 목록을 끝까지(offset으로 넘기며) 읽어 (total_count, 항목 목록)을 돌려준다. 한 번에 주는 수에 상한이 있다."""
    items, offset, total = [], 0, None
    while True:
        sep = "&" if "?" in path else "?"
        response = client.get(f"{path}{sep}limit=20&offset={offset}")
        if response.status_code != 200:
            raise SystemExit(f"[중단] {path} 응답이 {response.status_code}입니다: {response.content[:200]!r}")
        body = response.json()
        total = body["meta"]["total_count"]
        items += body["items"]
        offset += len(body["items"])
        if not body["items"] or offset >= total:
            return total, items


def count_or_none(model_path):
    """'앱.모델' 의 수. 그 모델이 이 판에 없으면 None(판마다 자리가 옮겨진 모델이 있다)."""
    from django.apps import apps

    try:
        return apps.get_model(model_path).objects.count()
    except LookupError:
        return None


def measure():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bakerydemo.settings.dev")
    import django

    django.setup()
    from django.test import Client

    metrics = {}

    # 1) DB의 수 — 판에 따라 모델 자리가 다른 것(검색어 기록)은 두 자리를 차례로 본다
    from django.apps import apps

    page = apps.get_model("wagtailcore.Page")
    metrics["페이지 수(루트 포함)"] = page.objects.count()
    metrics["공개 페이지 수"] = page.objects.live().count()
    metrics["이미지 수"] = count_or_none("wagtailimages.Image")
    metrics["문서 수"] = count_or_none("wagtaildocs.Document")
    metrics["문의 기록 수"] = count_or_none("wagtailforms.FormSubmission")
    query = count_or_none("wagtailsearchpromotions.Query")
    metrics["검색어 기록 수"] = query if query is not None else count_or_none("wagtailsearch.Query")
    for label, model in [("사람(People) 수", "base.People"), ("아래쪽 글(FooterText) 수", "base.FooterText"),
                         ("원산지(Country) 수", "breads.Country"), ("빵 종류(BreadType) 수", "breads.BreadType"),
                         ("재료(BreadIngredient) 수", "breads.BreadIngredient"),
                         ("영업시간 줄 수", "locations.LocationOperatingHours"), ("태그 수", "taggit.Tag")]:
        metrics[label] = count_or_none(model)
    metrics[REFERENCE + "rendition 수"] = count_or_none("wagtailimages.Rendition")

    # 2) 외부 연동 API — 실제 DB를 읽는 GET만 보낸다
    client = Client()
    total, pages = api_all(client, "/api/v2/pages/")
    metrics["API 페이지 total_count"] = total
    metrics["API 페이지 목록 해시(순서 그대로)"] = short_hash(pages)
    metrics["API 페이지 목록 해시(순서 무시)"] = short_hash(sorted(pages, key=lambda item: item["id"]))
    details = {}
    for item in pages:
        response = client.get(f"/api/v2/pages/{item['id']}/")
        details[item["id"]] = response.json() if response.status_code == 200 else {"status": response.status_code}
    metrics["API 페이지 상세 해시(전체)"] = short_hash(details)
    metrics["API 페이지 상세 키"] = " · ".join(sorted(details[pages[0]["id"]].get("meta", {}))) if pages else ""
    total, images = api_all(client, "/api/v2/images/")
    metrics["API 이미지 total_count"] = total
    metrics["API 이미지 목록 해시"] = short_hash(sorted(images, key=lambda item: item["id"]))
    return metrics


def save(label, metrics):
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"measure-{label}.json"
    path.write_text(json.dumps({"label": label, "env": versions_line(), "metrics": metrics},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def compare(before, after):
    """전후 비교표를 찍고, 다른 지표의 수(참고 지표는 빼고)를 돌려준다. 기록이 없으면 None."""
    paths = [RESULTS / f"measure-{name}.json" for name in (before, after)]
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(f"[비교 없음] 측정 기록이 없습니다: {' · '.join(p.relative_to(ROOT).as_posix() for p in missing)}")
        return None
    a, b = (json.loads(p.read_text(encoding="utf-8")) for p in paths)
    print(f"[비교] {before} → {after}")
    print(f"  {before:6s} {a['env']}")
    print(f"  {after:6s} {b['env']}")
    print(f"  {'지표':34s} | {before:>16s} | {after:>16s} | 같나")
    differ = 0
    for key in list(dict.fromkeys([*a["metrics"], *b["metrics"]])):
        x, y = a["metrics"].get(key), b["metrics"].get(key)
        same = x == y
        if not same and not key.startswith(REFERENCE):
            differ += 1
        mark = "같다" if same else ("다르다(참고)" if key.startswith(REFERENCE) else "다르다")
        print(f"  {key:34s} | {str(x):>16s} | {str(y):>16s} | {mark}")
    print(f"[데이터] {'통과' if differ == 0 else '실패'} — 비교한 지표 중 다른 것 {differ}개")
    return differ


def main():
    parser = argparse.ArgumentParser(description="측정: 실제 DB의 데이터 수와 API 응답 해시를 저장하거나 비교한다")
    parser.add_argument("--label", help="측정 이름(before · after 등)")
    parser.add_argument("--compare", nargs=2, metavar=("전", "후"), help="저장된 두 측정을 비교한다")
    args = parser.parse_args()
    if args.compare:
        differ = compare(*args.compare)
        return 0 if differ == 0 else 1
    if not args.label:
        parser.error("--label 또는 --compare 가 필요하다")
    require_venv()
    metrics = measure()
    for key, value in metrics.items():
        print(f"  {key:34s} {value}")
    print(f"[저장] {save(args.label, metrics).relative_to(ROOT).as_posix()}  ({versions_line()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
