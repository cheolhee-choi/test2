"""일부러 넣는 버그(뮤테이션) 목록 — mutate.py가 읽는다. module/app/harness/problems/pN_*.py 의 MUTATIONS와 같은 꼴.

한 뮤테이션 = 지킬 기능 하나(K번호)를 깨는 작은 변경이다. 저장소의 임시 복사본에만 넣는다.
    name     이름(명령에서 고를 때 쓴다)
    keeps    이 버그가 깨는 지킬 기능 번호(notes/keep.md · CONTRACT.md 「지킬 기능」 표)
    what     사람이 읽는 한 줄
    edits    [{"files": 무늬, "find": 찾을 글, "replace": 바꿀 글, "all": 모두 바꾸나(기본 True)}]

찾을 글은 2022 원본(legacy-start)의 글자 그대로다. 판을 올리며 그 줄이 바뀌면 「적용할 수 없음」으로 나오고 세지 않는다 —
그때는 이 파일이 아니라 결과 표를 보고, 바뀐 줄에 맞는 뮤테이션이 필요한지 사람이 정한다.
테스트(tests/)와 마이그레이션에는 버그를 넣지 않는다(테스트를 속이는 것이 된다).
"""

MUTATIONS = [
    {"name": "menu-drop-last", "keeps": ["K2", "K3"], "what": "위 메뉴에서 마지막 항목(About)이 빠진다",
     "edits": [{"files": "bakerydemo/base/templatetags/navigation_tags.py",
                "find": "    menuitems = parent.get_children().live().in_menu()\n",
                "replace": "    menuitems = list(parent.get_children().live().in_menu())[:-1]\n"}]},
    {"name": "mobile-toggle-target", "keeps": ["K4"], "what": "☰ 단추가 엉뚱한 곳을 펼친다(data-target이 메뉴를 가리키지 않음)",
     "edits": [{"files": "bakerydemo/templates/includes/header.html",
                "find": 'data-target="#main-navigation"', "replace": 'data-target="#main-nav"'}]},
    {"name": "footer-text-gone", "keeps": ["K7"], "what": "아래쪽 저작권 글이 사라진다",
     "edits": [{"files": "bakerydemo/base/templatetags/navigation_tags.py",
                "find": "        footer_text = FooterText.objects.first().body", "replace": "        footer_text = ''"}]},
    {"name": "blog-order-reversed", "keeps": ["K9"], "what": "블로그 목록이 오래된 글부터 나온다",
     "edits": [{"files": "bakerydemo/blog/models.py", "find": "'-date_published')", "replace": "'date_published')"}]},
    {"name": "blog-tag-filter-off", "keeps": ["K12"], "what": "태그를 눌러도 모든 글이 남는다",
     "edits": [{"files": "bakerydemo/blog/models.py", "find": "            posts = posts.filter(tags=tag)",
                "replace": "            posts = posts"}]},
    {"name": "blog-badtag-silent", "keeps": ["K13"], "what": "없는 태그에서 알림이 뜨지 않는다",
     "edits": [{"files": "bakerydemo/blog/models.py",
                "find": "                messages.add_message(request, messages.INFO, msg)", "replace": "                pass"}]},
    {"name": "bread-order-reversed", "keeps": ["K15"], "what": "빵 목록이 처음 게시 오래된 순으로 나온다",
     "edits": [{"files": "bakerydemo/breads/models.py", "find": "order_by('-first_published_at')",
                "replace": "order_by('first_published_at')"}]},
    {"name": "bread-origin-hidden", "keeps": ["K16", "K17"], "what": "빵 목록 · 상세에서 원산지가 사라진다",
     "edits": [{"files": "bakerydemo/templates/breads/breads_index_page.html",
                "find": "<li><span>Origin</span> {{ bread.origin }}</li>", "replace": "<li><span>Origin</span></li>"},
               {"files": "bakerydemo/templates/breads/bread_page.html",
                "find": "<p>{{ page.origin }}</p>", "replace": "<p></p>"}]},
    {"name": "location-order-reversed", "keeps": ["K18"], "what": "매장 목록이 이름 역순으로 나온다",
     "edits": [{"files": "bakerydemo/locations/models.py", "find": "            'title')", "replace": "            '-title')"}]},
    {"name": "hours-format-24h", "keeps": ["K19"], "what": "영업시간이 9 a.m. 대신 09:00 꼴로 나온다",
     "edits": [{"files": "bakerydemo/templates/locations/location_page.html",
                "find": "{{ hours.opening_time }}", "replace": "{{ hours.opening_time|time:'H:i' }}"}]},
    {"name": "open-always-closed", "keeps": ["K20"], "what": "영업 중인 시각에도 closed로 나온다",
     "edits": [{"files": "bakerydemo/locations/models.py", "find": "            return True\n",
                "replace": "            return False\n"}]},
    {"name": "weekday-bug-fixed", "keeps": ["K20"], "what": "원본 버그(화 · 목 늘 closed)를 「고친다」 — 원본 동작을 지키는 테스트라면 잡아야 한다",
     "edits": [{"files": "bakerydemo/locations/models.py", "find": "        current_day = now.strftime('%a').upper()",
                "replace": "        current_day = {'TUE': 'TUES', 'THU': 'THUR'}.get(now.strftime('%a').upper(), now.strftime('%a').upper())"}]},
    {"name": "search-no-locations", "keeps": ["K24"], "what": "검색 결과에서 매장이 빠진다",
     "edits": [{"files": "bakerydemo/search/views.py",
                "find": "page_ids = blog_page_ids + bread_page_ids + location_result_ids",
                "replace": "page_ids = blog_page_ids + bread_page_ids"}]},
    {"name": "search-empty-message", "keeps": ["K25"], "what": "결과가 없을 때 문구가 바뀐다",
     "edits": [{"files": "bakerydemo/templates/search/search_results.html",
                "find": "                No results found", "replace": "                Nothing here"}]},
    {"name": "contact-thanks-gone", "keeps": ["K28"], "what": "문의를 보낸 뒤 감사 글이 보이지 않는다",
     "edits": [{"files": "bakerydemo/templates/base/form_page_landing.html",
                "find": "{{ page.thank_you_text|richtext }}", "replace": ""}]},
    {"name": "gallery-empty", "keeps": ["K31"], "what": "갤러리에 그림이 하나도 안 나온다",
     "edits": [{"files": "bakerydemo/base/templatetags/gallery_tags.py",
                "find": "    images = Image.objects.filter(collection=gallery)",
                "replace": "    images = Image.objects.none()"}]},
    {"name": "api-images-off", "keeps": ["K40"], "what": "외부 연동 API에서 /api/v2/images/ 가 사라진다",
     "edits": [{"files": "bakerydemo/api.py", "find": "api_router.register_endpoint('images', ImagesAPIViewSet)",
                "replace": "pass"}]},
]
