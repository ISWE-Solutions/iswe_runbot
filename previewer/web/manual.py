"""The in-app manual: Markdown chapters in previewer/manual/NN-slug.md, shown at /manual.

Each chapter starts with a front-matter block (`title:`, `covers:` = the route paths it
documents, e.g. `/projects/{pid}` or `/admin/system?tab=mail`). The coverage test checks that
every page route is covered; the Help link on each page uses the same list."""
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import markdown
from markupsafe import Markup, escape

MANUAL_DIR = Path(__file__).resolve().parent.parent / "manual"
_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_NAME = re.compile(r"^\d+-([a-z0-9-]+)\.md$")


@dataclass
class Section:
    anchor: str
    title: str
    text: str


@dataclass
class Chapter:
    slug: str
    title: str
    covers: list[str]
    html: Markup
    intro: str
    sections: list[Section] = field(default_factory=list)


def _render(text: str) -> tuple[Markup, list[tuple[str, str]]]:
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"],
                           extension_configs={"toc": {"permalink": False}})
    html = md.convert(text)
    heads = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
    return Markup(html), heads


def _parse(path: Path) -> Chapter:
    raw = path.read_text(encoding="utf-8")
    m = _FRONT.match(raw)
    meta = dict(line.split(":", 1) for line in (m.group(1).splitlines() if m else []) if ":" in line)
    body = raw[m.end():] if m else raw
    covers = [c.strip() for c in meta.get("covers", "").split(",") if c.strip()]
    html, heads = _render(body)
    parts = re.split(r"^## .*$", body, flags=re.M)
    sections = [Section(anchor, title, parts[i + 1]) for i, (anchor, title) in enumerate(heads)
                if i + 1 < len(parts)]
    return Chapter(slug=_NAME.match(path.name).group(1), title=meta.get("title", path.stem).strip(),
                   covers=covers, html=html, intro=parts[0].strip(), sections=sections)


@lru_cache(maxsize=1)
def chapters() -> tuple[Chapter, ...]:
    return tuple(_parse(p) for p in sorted(MANUAL_DIR.glob("*.md")) if _NAME.match(p.name))


def chapter(slug: str) -> Chapter | None:
    return next((c for c in chapters() if c.slug == slug), None)


def _plain(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>|]", " ", text)).strip()


def search(query: str, limit: int = 30) -> list[dict]:
    """Sections containing every word of the query, best (most hits, title hits) first."""
    words = [w for w in query.lower().split() if w]
    if not words:
        return []
    hits = []
    for c in chapters():
        for s in c.sections:
            plain = _plain(s.text)
            hay = f"{s.title} {plain}".lower()
            if all(w in hay for w in words):
                score = sum(hay.count(w) for w in words) + 10 * sum(w in s.title.lower() for w in words)
                hits.append((score, c, s, plain))
    hits.sort(key=lambda h: -h[0])
    return [{"chapter": c, "section": s, "snippet": _snippet(plain, words)} for _, c, s, plain in hits[:limit]]


def _snippet(plain: str, words: list[str], width: int = 160) -> Markup:
    low = plain.lower()
    at = min((low.find(w) for w in words if w in low), default=0)
    start = max(0, at - width // 3)
    text = ("…" if start else "") + plain[start:start + width] + ("…" if start + width < len(plain) else "")
    out = escape(text)
    for w in sorted(set(words), key=len, reverse=True):
        out = Markup(re.sub(f"({re.escape(str(escape(w)))})", r"<mark>\1</mark>", str(out), flags=re.I))
    return out


def help_for(route_path: str | None, tab: str | None = None) -> str | None:
    """/manual link for the screen with this route path (and System tab), or None."""
    if not route_path:
        return None
    exact = f"{route_path}?tab={tab}" if tab else None
    for c in chapters():
        if exact and exact in c.covers:
            return f"/manual?tab={c.slug}#{_anchor(c, tab)}"
    for c in chapters():
        if route_path in c.covers:
            return f"/manual?tab={c.slug}"
    return None


def _anchor(c: Chapter, tab: str) -> str:
    """The section of a System chapter that documents this tab (its title names the tab)."""
    want = tab.replace("-", " ").lower()
    labels = {"queue": "build queue", "tasks": "scheduled tasks", "templates": "base databases",
              "jobs": "recent jobs", "sign-in": "sign-in"}
    want = labels.get(tab, want)
    return next((s.anchor for s in c.sections if want in s.title.lower()), "")
