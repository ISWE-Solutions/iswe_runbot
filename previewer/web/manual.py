"""The Manuals page (/manual): a small library of books, like the ISWE Helpdesk's.

- User manual: previewer/manual/user/NN-slug.md, one part (chapter) per area, one section per
  screen or task. A part's front matter lists the routes it `covers:` (the coverage test checks
  every screen is documented; the Help link on each page uses the same list).
- Getting started (previewer/manual/getting-started.md): a first-day path for each kind of user.
- Training manual (previewer/manual/training.md): modules with exercises, a capstone and a
  trainer's guide.

A section is a `## Title {#id}` block; the optional next line `<!-- for: tester, developer -->`
labels who it is for. Ids are unique across the library. Links: `[t](#id)` in the same book,
`[t](manual:<book>#id)` to another; a part is `#part-<slug>`. A ```mermaid block whose first line
is `%% title: …` is drawn as a diagram. Books with `wiki:` are also published as wiki pages
(`python -m previewer.cli manual-wiki` writes wiki/; test_web_manual checks they match). The wiki's
technical pages (Docs-*.md, Technical-Documentation.md) come from the Backstage TechDocs through
scripts/techdocs_to_wiki.py; Home and the sidebar link that index's sections."""
import html
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import markdown
from markdown.extensions.toc import slugify
from markupsafe import Markup

MANUAL_DIR = Path(__file__).resolve().parent.parent / "manual"
WIKI_DIR = MANUAL_DIR.parent.parent / "wiki"
BOOK_ORDER = ("user", "getting-started", "training")
USER_BOOK = {"title": "User manual", "wiki": "User-Manual.md",
             "description": "How every screen of the Previewer works, one section at a time."}
TECH_INDEX = "Technical-Documentation.md"
AUDIENCES = {"everyone": "Everyone", "tester": "Testers", "developer": "Developers",
             "admin": "Administrators", "server": "Server admins"}

_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_PART_FILE = re.compile(r"^\d+-([a-z0-9-]+)\.md$")
_HEADING = re.compile(r"^## (.+?)(?:\s*\{#([a-z0-9-]+)\})?\s*$")
_FOR = re.compile(r"^<!--\s*for:\s*(.*?)\s*-->\s*$")
_LINK = re.compile(r"\]\((manual:([a-z-]+))?(#[a-z0-9-]+)?\)")
_TECH_PAGE = re.compile(r"^\[(.+)\]\(([^)]+)\)$")
_MERMAID = re.compile(r'<pre><code class="language-mermaid">(.*?)</code></pre>', re.S)


@dataclass
class Section:
    id: str
    title: str
    audiences: list[str]
    body: str
    html: Markup = Markup("")
    part: "Part | None" = None

    @property
    def labels(self) -> list[str]:
        return [AUDIENCES[a] for a in self.audiences if a in AUDIENCES]


@dataclass
class Part:
    slug: str
    title: str
    covers: list[str]
    intro: Markup
    intro_md: str = ""
    sections: list[Section] = field(default_factory=list)


@dataclass
class Book:
    id: str
    title: str
    description: str
    intro: Markup
    intro_md: str
    wiki: str
    parts: list[Part]

    @property
    def sections(self) -> list[Section]:
        return [s for p in self.parts for s in p.sections]


def _front(raw: str) -> tuple[dict[str, str], str]:
    m = _FRONT.match(raw)
    if not m:
        return {}, raw
    meta = dict((k.strip(), v.strip()) for k, v in
                (line.split(":", 1) for line in m.group(1).splitlines() if ":" in line))
    return meta, raw[m.end():]


def _blocks(body: str) -> tuple[str, list[tuple[str, str | None, list[str], str]]]:
    """(intro, [(title, explicit id, audiences, body)]) split on `## ` lines outside code fences."""
    intro, sections, current, fence = [], [], None, False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else _HEADING.match(line)
        if m:
            current = [m.group(1).strip(), m.group(2), ["everyone"], []]
            sections.append(current)
            continue
        if current is not None and not current[3] and _FOR.match(line):
            current[2] = [a.strip() for a in _FOR.match(line).group(1).split(",") if a.strip()]
            continue
        (current[3] if current is not None else intro).append(line)
    return "\n".join(intro).strip(), [(t, i, a, "\n".join(b).strip()) for t, i, a, b in sections]


def _links(text: str, book: str) -> str:
    """manual:<book>#id and #id -> /manual?book=…#id, so they work on any page (and in search)."""
    def to(m: re.Match) -> str:
        target, anchor = m.group(2) or book, m.group(3) or ""
        if not m.group(1) and not anchor:
            return m.group(0)
        return f"](/manual?book={target}{anchor})"
    return _LINK.sub(to, text)


def _diagram(m: re.Match) -> str:
    src = html.unescape(m.group(1))
    title = next((l.split(":", 1)[1].strip() for l in src.splitlines() if l.strip().startswith("%% title:")),
                 "Diagram")
    return (f'<figure class="manual-diagram"><pre class="mermaid" role="img" '
            f'aria-label="{html.escape(title)}">{html.escape(src)}</pre></figure>')


def render(text: str, book: str) -> Markup:
    out = markdown.markdown(_links(text, book), extensions=["tables", "fenced_code", "sane_lists", "attr_list"])
    return Markup(_MERMAID.sub(_diagram, out))


def _sections(blocks, book: str, part: "Part | None") -> list[Section]:
    return [Section(id=i or slugify(t, "-"), title=t, audiences=a, body=b, html=render(b, book), part=part)
            for t, i, a, b in blocks]


def _user_book() -> Book | None:
    files = sorted(p for p in (MANUAL_DIR / "user").glob("*.md") if _PART_FILE.match(p.name))
    if not files:
        return None
    parts = []
    for p in files:
        meta, body = _front(p.read_text(encoding="utf-8"))
        intro, blocks = _blocks(body)
        part = Part(slug=_PART_FILE.match(p.name).group(1), title=meta.get("title", p.stem),
                    covers=[c.strip() for c in meta.get("covers", "").split(",") if c.strip()],
                    intro=render(intro, "user"), intro_md=intro)
        part.sections = _sections(blocks, "user", part)
        parts.append(part)
    return Book("user", USER_BOOK["title"], USER_BOOK["description"], Markup(""), "", USER_BOOK["wiki"], parts)


def _single_book(book_id: str) -> Book | None:
    path = MANUAL_DIR / f"{book_id}.md"
    if not path.exists():
        return None
    meta, body = _front(path.read_text(encoding="utf-8"))
    intro, blocks = _blocks(body)
    part = Part(slug=book_id, title="", covers=[], intro=Markup(""))
    part.sections = _sections(blocks, book_id, part)
    return Book(book_id, meta.get("title", book_id), meta.get("description", ""), render(intro, book_id),
                intro, meta.get("wiki", ""), [part])


@lru_cache(maxsize=1)
def books() -> tuple[Book, ...]:
    found = [_user_book() if b == "user" else _single_book(b) for b in BOOK_ORDER]
    return tuple(b for b in found if b)


def book(book_id: str | None) -> Book | None:
    return next((b for b in books() if b.id == book_id), None)


# --- search -------------------------------------------------------------------------------

def _plain(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>|]", " ", text)).strip().lower()


def search(query: str, limit: int = 40) -> list[tuple[Book, Section]]:
    """Sections of every book containing every word, best first (title hits count most)."""
    words = [w for w in query.lower().split() if w]
    if not words:
        return []
    hits = []
    for order, b in enumerate(books()):
        for s in b.sections:
            hay = f"{s.title.lower()} {_plain(s.body)}"
            if all(w in hay for w in words):
                score = sum(hay.count(w) for w in words) + 10 * sum(w in s.title.lower() for w in words)
                hits.append((-score, order, b, s))
    hits.sort(key=lambda h: (h[0], h[1]))
    return [(b, s) for _, _, b, s in hits[:limit]]


# --- Help link ----------------------------------------------------------------------------

def help_for(route_path: str | None, tab: str | None = None) -> str | None:
    """/manual link for the screen with this route path (and System tab), or None."""
    user = book("user")
    if not route_path or not user:
        return None
    if tab:
        for part in user.parts:
            if f"{route_path}?tab={tab}" in part.covers:
                return f"/manual?book=user#{_tab_section(part, tab)}"
    for part in user.parts:
        if route_path in part.covers:
            return f"/manual?book=user#part-{part.slug}"
    return None


def _tab_section(part: Part, tab: str) -> str:
    """The System section that documents this tab (its title names the tab)."""
    labels = {"queue": "build queue", "tasks": "scheduled tasks", "templates": "base databases",
              "jobs": "recent jobs", "sign-in": "sign-in", "ai": "ai assistant"}
    want = labels.get(tab, tab.replace("-", " ").lower())
    return next((s.id for s in part.sections if want in s.title.lower()), f"part-{part.slug}")


# --- wiki copies --------------------------------------------------------------------------

def _wiki_links(text: str) -> str:
    def to(m: re.Match) -> str:
        if not m.group(1):
            return m.group(0)
        b = book(m.group(2))
        page = (b.wiki if b and b.wiki else m.group(2)).removesuffix(".md")
        return f"]({page}{m.group(3) or ''})"
    return _LINK.sub(to, text)


def wiki_pages() -> dict[str, str]:
    """{file name: Markdown} for every book with a wiki page; generated, never edited by hand."""
    pages = {}
    for b in books():
        if not b.wiki:
            continue
        out = ["<!-- Generated from previewer/manual by `python -m previewer.cli manual-wiki`; "
               "edit the manual, not this page. -->", f"# {b.title}", "", f"_{b.description}_", ""]
        if b.intro_md:
            out += [_wiki_links(b.intro_md), ""]
        for part in b.parts:
            if part.title:
                out += [f'<a id="part-{part.slug}"></a>', "", f"# {part.title}", ""]
                if part.intro_md:
                    out += [_wiki_links(part.intro_md), ""]
            for s in part.sections:
                out += [f'<a id="{s.id}"></a>', "", f"## {s.title}", ""]
                if s.audiences != ["everyone"]:
                    out += [f"_For: {', '.join(s.labels)}_", ""]
                out += [_wiki_links(s.body), ""]
        pages[b.wiki] = "\n".join(out).rstrip() + "\n"
    if pages:
        pages.update(_wiki_home())
    return pages


def tech_sections(index: Path | None = None) -> list[tuple[str, str]]:
    """(title, wiki link) of each `## ` section of the technical documentation's index page, or [] when
    the wiki has none. A section that is a single page (`## [Title](Page)`) links that page."""
    index = index or WIKI_DIR / TECH_INDEX
    if not index.exists():
        return []
    page = index.stem
    out = []
    for line in index.read_text(encoding="utf-8").splitlines():
        if not line.startswith("## "):
            continue
        title = line[3:].strip()
        if m := _TECH_PAGE.match(title):
            out.append((m.group(1), m.group(2)))
        else:
            anchor = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
            out.append((title, f"{page}#{anchor}"))
    return out


def _wiki_home() -> dict[str, str]:
    """Home.md (the wiki's front page) and _Sidebar.md (shown beside every page)."""
    note = "<!-- Generated by `python -m previewer.cli manual-wiki`; do not edit here. -->"
    listed = [b for b in books() if b.wiki]
    home = [note, "# Previewer manuals", "",
            "Previewer turns every branch of a GitHub repository of custom Odoo modules into a running Odoo "
            "preview at its own address. These pages are copies of the manuals inside the Previewer "
            "(sidebar → **Manual**), generated from the same text.", ""]
    home += [f"- **[{b.title}]({b.wiki.removesuffix('.md')})**: {b.description}" for b in listed]
    sidebar = [note, "**Manuals**", ""] + [f"- [{b.title}]({b.wiki.removesuffix('.md')})" for b in listed]
    for b in listed:
        if b.id != "user":
            sidebar += [f"", f"**{b.title}**", ""]
            sidebar += [f"- [{s.title}]({b.wiki.removesuffix('.md')}#{s.id})" for s in b.sections]
    if sections := tech_sections():
        index = TECH_INDEX.removesuffix(".md")
        home += ["", f"**[Technical documentation]({index})**: how the Previewer works, and how to run, deploy "
                 "and develop it. Copied from the Previewer's documentation in Backstage."]
        sidebar += ["", f"**[Technical documentation]({index})**", ""]
        sidebar += [f"- [{title}]({link})" for title, link in sections]
    return {"Home.md": "\n".join(home) + "\n", "_Sidebar.md": "\n".join(sidebar) + "\n"}


def write_wiki(target: Path = WIKI_DIR) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in wiki_pages().items():
        (target / name).write_text(text, encoding="utf-8")
        written.append(target / name)
    return written
