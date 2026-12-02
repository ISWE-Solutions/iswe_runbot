"""The in-app manual (previewer/manual/*.md, /manual): every screen is documented, links
between chapters resolve, and the Help link on each page finds its chapter."""
import re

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
    return {c: ch.slug for ch in manual.chapters() for c in ch.covers}


def test_every_screen_is_in_the_manual():
    missing = sorted(screens() - {c.split("?")[0] for c in covered()})
    assert not missing, f"screens with no manual chapter (add them to a chapter's covers): {missing}"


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
        assert url and "#" in url and not url.endswith("#"), f"System tab {tab!r} has no manual section"


def test_system_chapter_explains_every_setting_and_channel():
    text = " ".join(s.text for c in manual.chapters() for s in c.sections if c.slug == "system")
    labels = [label for _, fields in system_view.GROUPS for _, label, _, _ in fields]
    labels += [c.label for c in alerts.CHANNELS.values()] + ["Email"]
    missing = [label for label in labels if label not in text]
    assert not missing, f"System chapter does not mention: {missing}"


def test_links_between_chapters_resolve():
    anchors = {c.slug: {s.anchor for s in c.sections} for c in manual.chapters()}
    for c in manual.chapters():
        for slug, anchor in re.findall(r'href="/manual\?tab=([a-z0-9-]+)(?:#([^"]+))?"', str(c.html)):
            assert slug in anchors, f"{c.slug} links to missing chapter {slug}"
            assert not anchor or anchor in anchors[slug], f"{c.slug} links to missing section {slug}#{anchor}"


def test_manual_page_search_and_help_links(s, user_client):
    first = manual.chapters()[0]
    html = user_client.get("/manual").text
    assert f'data-manual="{first.slug}"' in html and 'aria-label="Manual chapters"' in html
    assert 'href="/manual"' in user_client.get("/").text  # sidebar

    r = user_client.get("/manual", params={"q": "pull latest rebuild"})
    assert 'data-manual="results"' in r.text and "<mark>" in r.text
    assert "Nothing found" in user_client.get("/manual", params={"q": "zzzqqq-nothing"}).text

    projects = user_client.get("/projects").text
    assert f'href="/manual?tab={covered()["/projects"]}"' in projects and "data-help" in projects
    alerts_tab = user_client.get("/admin/system", params={"tab": "alerts"}).text
    assert re.search(r'href="/manual\?tab=system#[a-z0-9-]*alerts[a-z0-9-]*" class="help-link"', alerts_tab)


def test_manual_needs_a_login():
    r = client().get("/manual")
    assert r.status_code in (302, 303) and "/login" in r.headers["location"]
