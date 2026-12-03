"""The Manuals page (previewer/manual, /manual): a library of three books. Every screen is in the
User manual, ids and links resolve across books, diagrams have titles, the wiki copies match, and
the Help link on each page finds its section."""
import re
from collections import Counter

from fastapi.routing import APIRoute

from previewer import alerts
from previewer.web import manual, system_view
from previewer.web.main import app
from previewer.web.routes.admin import SYSTEM_TABS

from test_web_app import client, login, make_user, user_client  # noqa: F401  (fixture)

# GET routes that are not screens: HTMX fragments, redirects, downloads, sign-in hops, health
NOT_SCREENS = {
    "/health", "/static/app.css", "/admin/credentials",
    "/auth/forward", "/auth/preview-pass", "/auth/github", "/auth/github/callback",
    "/auth/microsoft", "/auth/microsoft/callback",
    "/board/rows", "/builds/{build_id}/log", "/builds/{build_id}/log/download", "/combos/part-row",
    "/projects/{pid}/branches", "/projects/{pid}/modules/available", "/projects/{pid}/modules/checkboxes",
    "/admin/system/ai/status",
}


def screens() -> set[str]:
    out = set()
    for r in app.routes:
        if isinstance(r, APIRoute) and "GET" in r.methods and r.include_in_schema is not False:
            if r.path in NOT_SCREENS or r.path.startswith("/{version"):  # friendly links redirect
                continue
            out.add(r.path)
    return out


def covered() -> dict[str, str]:
    return {c: p.slug for p in manual.book("user").parts for c in p.covers}


def test_the_library_has_three_books_in_order():
    assert [b.id for b in manual.books()] == ["user", "getting-started", "training"]
    for b in manual.books():
        assert b.title and b.description and b.sections, b.id


def test_every_screen_is_in_the_user_manual():
    missing = sorted(screens() - {c.split("?")[0] for c in covered()})
    assert not missing, f"screens with no User manual chapter (add them to a chapter's covers): {missing}"


def test_covers_only_name_real_screens_and_tabs():
    real = screens()
    for c, slug in covered().items():
        path, _, query = c.partition("?")
        assert path in real, f"{slug} covers {c}, which is not a screen"
        if query:
            assert path == "/admin/system" and query.removeprefix("tab=") in SYSTEM_TABS, (slug, c)


def test_every_system_tab_has_a_section():
    for tab in SYSTEM_TABS:
        url = manual.help_for("/admin/system", tab)
        assert url and not url.endswith("#part-system"), f"System tab {tab!r} has no manual section"


def test_system_chapter_explains_every_setting_and_channel():
    system = next(p for p in manual.book("user").parts if p.slug == "system")
    text = " ".join(s.body for s in system.sections)
    labels = [label for _, fields in system_view.GROUPS for _, label, _, _ in fields]
    labels += [c.label for c in alerts.CHANNELS.values()] + ["Email"]
    missing = [label for label in labels if label not in text]
    assert not missing, f"System chapter does not mention: {missing}"


def test_section_ids_are_unique_across_the_library():
    ids = Counter(s.id for b in manual.books() for s in b.sections)
    ids.update(f"part-{p.slug}" for b in manual.books() for p in b.parts if p.title)
    assert not [i for i, n in ids.items() if n > 1], [i for i, n in ids.items() if n > 1]


def test_sections_say_who_they_are_for():
    for b in manual.books():
        for s in b.sections:
            assert s.labels and len(s.labels) == len(s.audiences), f"{b.id}#{s.id}: unknown audience {s.audiences}"


def test_links_resolve_across_books():
    anchors = {b.id: {s.id for s in b.sections} | {f"part-{p.slug}" for p in b.parts if p.title}
               for b in manual.books()}
    for b in manual.books():
        html = str(b.intro) + "".join(str(p.intro) for p in b.parts) + "".join(str(s.html) for s in b.sections)
        for target, anchor in re.findall(r'href="/manual\?book=([a-z-]+)(?:#([^"]+))?"', html):
            assert target in anchors, f"{b.id} links to missing book {target}"
            assert not anchor or anchor in anchors[target], f"{b.id} links to missing {target}#{anchor}"
        assert 'href="manual:' not in html, f"{b.id}: a manual: link was not converted"


def test_diagrams_have_titles():
    for b in manual.books():
        for s in b.sections:
            for label in re.findall(r'<pre class="mermaid" role="img" aria-label="([^"]*)"', str(s.html)):
                assert label != "Diagram", f"{b.id}#{s.id}: a mermaid block needs a '%% title: …' first line"


def test_wiki_copies_match_the_manual():
    pages = manual.wiki_pages()
    assert set(pages) == {"User-Manual.md", "Getting-Started.md", "Training-Manual.md", "Home.md", "_Sidebar.md"}
    for name, text in pages.items():
        path = manual.WIKI_DIR / name
        assert path.exists() and path.read_text(encoding="utf-8") == text, \
            f"wiki/{name} is out of date: run `python -m previewer.cli manual-wiki`"


def test_wiki_home_and_sidebar_link_the_technical_documentation(tmp_path):
    sections = manual.tech_sections()
    assert ("Using it", "Technical-Documentation#using-it") in sections
    assert all((manual.WIKI_DIR / f"{link.partition('#')[0]}.md").exists() for _, link in sections)
    pages = manual.wiki_pages()
    assert "](Technical-Documentation)" in pages["Home.md"]
    sidebar = pages["_Sidebar.md"]
    assert "**[Technical documentation](Technical-Documentation)**" in sidebar
    assert all(f"- [{title}]({link})" in sidebar for title, link in sections)

    index = tmp_path / "Technical-Documentation.md"
    index.write_text("# Technical documentation\n\n## How it works\n\n- [A](Docs-A)\n\n"
                     "## [Known issues and limits](Docs-Known-Issues)\n", encoding="utf-8")
    assert manual.tech_sections(index) == [("How it works", "Technical-Documentation#how-it-works"),
                                           ("Known issues and limits", "Docs-Known-Issues")]
    assert manual.tech_sections(tmp_path / "missing.md") == []


def test_parsing_of_sections_audiences_links_and_diagrams():
    intro, blocks = manual._blocks("Intro.\n\n## First {#gs-first}\n<!-- for: tester, developer -->\nBody "
                                   "[x](#gs-two) [y](manual:user#part-system)\n\n```\n## not a heading\n```\n"
                                   "## Second\nText")
    assert intro == "Intro."
    assert [(t, i, a) for t, i, a, _ in blocks] == [("First", "gs-first", ["tester", "developer"]),
                                                    ("Second", None, ["everyone"])]
    html = str(manual.render(blocks[0][3], "getting-started"))
    assert 'href="/manual?book=getting-started#gs-two"' in html and 'href="/manual?book=user#part-system"' in html
    assert "## not a heading" in html
    diagram = str(manual.render("```mermaid\n%% title: Build flow\nflowchart LR\n  A --> B\n```", "user"))
    assert '<pre class="mermaid" role="img" aria-label="Build flow">' in diagram and "A --&gt; B" in diagram


def test_manual_page_books_search_and_help_links(s, user_client):
    html = user_client.get("/manual").text
    assert 'data-manual="user"' in html and 'aria-label="Books"' in html and 'aria-label="Contents"' in html
    for b in manual.books():
        assert f'href="/manual?book={b.id}"' in html
    assert 'href="/manual"' in user_client.get("/").text  # sidebar
    assert 'data-manual="training"' in user_client.get("/manual", params={"book": "training"}).text

    r = user_client.get("/manual", params={"q": "pull latest rebuild"})
    assert 'data-manual="results"' in r.text and "Open in" in r.text
    assert "Nothing in the manuals matches" in user_client.get("/manual", params={"q": "zzzqqq"}).text

    old = user_client.get("/manual", params={"tab": "system"})
    assert old.status_code == 301 and old.headers["location"] == "/manual?book=user#part-system"

    projects = user_client.get("/projects").text
    assert f'href="/manual?book=user#part-{covered()["/projects"]}"' in projects and "data-help" in projects
    alerts_tab = user_client.get("/admin/system", params={"tab": "alerts"}).text
    assert 'href="/manual?book=user#alerts" class="help-link"' in alerts_tab


def test_manual_needs_a_login():
    r = client().get("/manual")
    assert r.status_code in (302, 303) and "/login" in r.headers["location"]
