"""Copy the Previewer's Backstage TechDocs (iswe-backstage/previewer) into wiki/ as GitHub wiki pages.

    python scripts/techdocs_to_wiki.py [path/to/iswe-backstage/previewer]

Writes one page per docs page (Docs-<Folder>-<Page>.md, from the file's path, so names stay put
when titles change), Technical-Documentation.md (the index, in mkdocs `nav` order) and wiki/images/.
Links between pages become wiki page names with GitHub's heading anchors, Backstage-only /docs/ links
become absolute, images point at wiki/images/ and mkdocs admonitions become GitHub alerts; fenced code
is never touched. Docs-*.md pages and images it no longer produces are removed. Afterwards run
`python -m previewer.cli manual-wiki` so Home and the sidebar list the index's sections.
Stdlib only: it runs on any machine with the two checkouts side by side."""
import argparse
import html
import posixpath
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPO.parent / "iswe-backstage" / "previewer"
BACKSTAGE = "https://backstage.iswe.co.zm"
SITE = f"{BACKSTAGE}/docs/default/component/previewer/"
INDEX = "Technical-Documentation"
PREFIX = "Docs-"
NOTE = ("<!-- Generated from the Backstage TechDocs (iswe-backstage/previewer) by scripts/techdocs_to_wiki.py; "
        "edit those docs, not this page. -->")
ALERTS = {"note": "NOTE", "tip": "TIP", "warning": "WARNING", "danger": "CAUTION", "info": "IMPORTANT"}

_NAV_ITEM = re.compile(r"^(\s*)- (.*)$")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_ADMONITION = re.compile(r'^(\s*)!!!\s+([\w-]+)(?:\s+"(.*)")?\s*$')
_UNSUPPORTED = re.compile(r'^\s*(\?\?\?\+?\s|===\s+")')
_LINK = re.compile(r'(!?)\[((?:[^\]`]|`[^`]*`)*)\]\(([^)\s]+)((?:\s+"[^"]*")?)\)')
_CODE_SPAN = re.compile(r"(`+)(.+?)\1")


@dataclass
class NavItem:
    title: str
    path: str | None = None
    children: list["NavItem"] = field(default_factory=list)


@dataclass
class Page:
    path: str
    name: str
    text: str
    anchors: dict[str, str] = field(default_factory=dict)


# --- mkdocs.yml ---------------------------------------------------------------------------

def _yaml_scalar(raw: str) -> tuple[str, str]:
    """(key, value) of a nav line's 'key: value', 'key:' or bare 'value', quotes removed."""
    raw = raw.strip()
    if raw[:1] in ("'", '"'):
        quote = raw[0]
        end = 1
        while True:
            end = raw.index(quote, end)
            if quote == "'" and raw[end + 1:end + 2] == "'":
                end += 2
                continue
            break
        key = raw[1:end].replace("''", "'") if quote == "'" else raw[1:end].replace('\\"', '"')
        rest = raw[end + 1:].strip()
        return key, rest[1:].strip() if rest.startswith(":") else rest
    if ": " in raw or raw.endswith(":"):
        key, _, value = raw.partition(":")
        return key.strip(), value.strip()
    return "", raw


def parse_nav(mkdocs_yml: str) -> list[NavItem]:
    """The `nav:` tree of an mkdocs.yml written in the usual block style (no YAML library needed)."""
    lines = mkdocs_yml.splitlines()
    start = next(i for i, line in enumerate(lines) if line.rstrip() == "nav:")
    root: list[NavItem] = []
    stack: list[tuple[int, list[NavItem]]] = [(-1, root)]
    for line in lines[start + 1:]:
        if line.strip() and not line[0].isspace():
            break
        m = _NAV_ITEM.match(line)
        if not m:
            continue
        indent = len(m.group(1))
        while stack[-1][0] >= indent:
            stack.pop()
        title, value = _yaml_scalar(m.group(2))
        item = NavItem(title, value or None)
        stack[-1][1].append(item)
        if not value:
            stack.append((indent, item.children))
    return root


def nav_pages(items: list[NavItem]) -> list[str]:
    out = []
    for item in items:
        if item.path:
            out.append(item.path)
        out += nav_pages(item.children)
    return out


def site_description(mkdocs_yml: str) -> str:
    m = re.search(r"^site_description:\s*(.+)$", mkdocs_yml, re.M)
    return _yaml_scalar(m.group(1))[1] if m else ""


# --- names and anchors --------------------------------------------------------------------

def page_name(path: str) -> str:
    """Wiki page name of a docs page: index.md -> Docs-Overview, how-it-works/build-pipeline.md ->
    Docs-How-It-Works-Build-Pipeline."""
    if path == "index.md":
        return f"{PREFIX}Overview"
    words = path.removesuffix(".md").replace("/", "-").split("-")
    return PREFIX + "-".join(w[:1].upper() + w[1:] for w in words if w)


def heading_text(md: str) -> str:
    """A heading's visible text: code spans kept as written, links, emphasis and HTML removed."""
    out = []
    pos = 0
    for m in _CODE_SPAN.finditer(md):
        out.append(_plain(md[pos:m.start()]))
        out.append(m.group(2).strip())
        pos = m.end()
    out.append(_plain(md[pos:]))
    return "".join(out).strip()


def _plain(md: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\*+|(?<!\w)_+|_+(?!\w)", "", text)
    return html.unescape(re.sub(r"\\(.)", r"\1", text))


def mkdocs_slug(text: str) -> str:
    """Python-Markdown's toc slugify, which TechDocs uses for heading ids."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text)


def github_slug(text: str) -> str:
    """GitHub's heading id: lowercase, punctuation dropped, every space a hyphen."""
    kept = "".join(c for c in text.lower() if c in "-_ " or unicodedata.category(c)[0] in "LMN")
    return kept.replace(" ", "-")


def _unique(slug: str, seen: dict[str, int], sep: str) -> str:
    if slug not in seen:
        seen[slug] = 0
        return slug
    while True:
        seen[slug] += 1
        candidate = f"{slug}{sep}{seen[slug]}"
        if candidate not in seen:
            seen[candidate] = 0
            return candidate


def _outside_fences(lines: list[str]):
    """(index, line) of every line that is not inside a fenced code block (fences excluded)."""
    fence = ""
    for i, line in enumerate(lines):
        m = _FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                    and not line.strip()[len(m.group(1)):].strip():
                fence = ""
            continue
        if m:
            fence = m.group(1)
            continue
        yield i, line


def anchor_map(text: str) -> dict[str, str]:
    """{TechDocs heading id: GitHub heading id} for every heading of a page."""
    mk_seen: dict[str, int] = {}
    gh_seen: dict[str, int] = {}
    out = {}
    for _, line in _outside_fences(text.splitlines()):
        m = _HEADING.match(line)
        if m:
            title = heading_text(m.group(2))
            out[_unique(mkdocs_slug(title), mk_seen, "_")] = _unique(github_slug(title), gh_seen, "-")
    return out


# --- conversion ---------------------------------------------------------------------------

class Converter:
    def __init__(self, pages: dict[str, Page], assets: set[str]) -> None:
        self.pages = pages
        self.assets = assets
        self.problems: list[str] = []

    def page(self, page: Page) -> str:
        body = self._lines(page.text.splitlines(), page)
        return "\n".join([NOTE, "", *body]).rstrip() + "\n"

    def _lines(self, lines: list[str], page: Page) -> list[str]:
        out: list[str] = []
        fence = ""
        i = 0
        while i < len(lines):
            line = lines[i]
            m = _FENCE.match(line)
            if fence:
                if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                        and not line.strip()[len(m.group(1)):].strip():
                    fence = ""
                out.append(line)
                i += 1
                continue
            if m:
                fence = m.group(1)
                out.append(line)
                i += 1
                continue
            a = _ADMONITION.match(line)
            if a:
                body, i = self._admonition_body(lines, i + 1, len(a.group(1)))
                out += self._alert(a.group(1), a.group(2), a.group(3), self._lines(body, page))
                continue
            if _UNSUPPORTED.match(line):
                self.problems.append(f"{page.path}:{i + 1}: collapsible block or content tab left as is")
            out.append(self._links(line, page))
            i += 1
        return out

    @staticmethod
    def _admonition_body(lines: list[str], i: int, base: int) -> tuple[list[str], int]:
        """The indented body that starts at line i (dedented) and the index of the line after it."""
        body: list[str] = []
        while i < len(lines):
            line = lines[i]
            if line.strip() and len(line) - len(line.lstrip(" ")) < base + 4:
                break
            body.append(line[base + 4:] if line.strip() else "")
            i += 1
        while body and not body[-1]:
            body.pop()
            i -= 1
        return body, i

    @staticmethod
    def _alert(indent: str, kind: str, title: str | None, body: list[str]) -> list[str]:
        """A GitHub alert; inside a list item (indented), where alerts do not render, a plain quote."""
        label = ALERTS.get(kind.lower(), "NOTE")
        if indent:
            head = [f"**{label.title()}: {title}**" if title else f"**{label.title()}**"]
        else:
            head = [f"[!{label}]"] + ([f"**{title}**"] if title else [])
        quoted = head + ([""] if body else []) + body
        return [f"{indent}> {line}".rstrip() if line else f"{indent}>" for line in quoted]

    def _links(self, line: str, page: Page) -> str:
        out = []
        pos = 0
        for m in _CODE_SPAN.finditer(line):
            out.append(_LINK.sub(lambda l: self._link(l, page), line[pos:m.start()]))
            out.append(m.group(0))
            pos = m.end()
        out.append(_LINK.sub(lambda l: self._link(l, page), line[pos:]))
        return "".join(out)

    def _link(self, m: re.Match, page: Page) -> str:
        bang, text, target, title = m.groups()
        return f"{bang}[{text}]({self._target(target, page)}{title})"

    def _target(self, target: str, page: Page) -> str:
        if re.match(r"^[a-z][a-z0-9+.-]*:", target):
            return target
        if target.startswith("/docs/"):
            return BACKSTAGE + target
        path, _, anchor = target.partition("#")
        if not path:
            return f"#{self._anchor(page, anchor)}"
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(page.path), path))
        resolved = next((p for p in (resolved, f"{resolved}.md", f"{resolved}/index.md") if p in self.pages), resolved)
        if resolved in self.pages:
            other = self.pages[resolved]
            return other.name + (f"#{self._anchor(other, anchor)}" if anchor else "")
        if resolved in self.assets:
            return resolved + (f"#{anchor}" if anchor else "")
        self.problems.append(f"{page.path}: link to {target} matches no page or image")
        return target

    def _anchor(self, page: Page, anchor: str) -> str:
        if anchor in page.anchors:
            return page.anchors[anchor]
        self.problems.append(f"{page.path}: #{anchor} matches no heading")
        return anchor


def index_page(nav: list[NavItem], pages: dict[str, Page], description: str) -> str:
    out = [NOTE, "# Technical documentation", ""]
    if description:
        out += [f"_{description}_", ""]
    out += [f"These pages are copies of the [Previewer documentation in Backstage]({SITE}), generated from the "
            "same text. The [manuals](Home) explain the Previewer's screens one at a time.", ""]
    for item in nav:
        if item.path:
            out += [f"## [{item.title}]({pages[item.path].name})", ""]
            continue
        out += [f"## {item.title}", ""]
        out += _index_list(item.children, pages, 0) + [""]
    return "\n".join(out).rstrip() + "\n"


def _index_list(items: list[NavItem], pages: dict[str, Page], depth: int) -> list[str]:
    out = []
    for item in items:
        pad = "  " * depth
        out.append(f"{pad}- [{item.title}]({pages[item.path].name})" if item.path else f"{pad}- {item.title}")
        out += _index_list(item.children, pages, depth + 1)
    return out


# --- files --------------------------------------------------------------------------------

def convert(source: Path, wiki: Path) -> tuple[list[Path], list[str]]:
    """Write the technical pages, the index and the images into `wiki`; ([written], [problems])."""
    docs = source / "docs"
    mkdocs_yml = (source / "mkdocs.yml").read_text(encoding="utf-8")
    nav = parse_nav(mkdocs_yml)
    order = nav_pages(nav)
    on_disk = sorted(p.relative_to(docs).as_posix() for p in docs.rglob("*.md"))
    problems = [f"{p}: not in the mkdocs nav, not copied" for p in on_disk if p not in order]
    problems += [f"{p}: in the mkdocs nav but missing" for p in order if p not in on_disk]
    pages = {}
    for path in order:
        if path in on_disk:
            text = (docs / path).read_text(encoding="utf-8")
            pages[path] = Page(path, page_name(path), text, anchor_map(text))
    names = [p.name for p in pages.values()]
    problems += [f"two pages are both called {n}" for n in sorted({n for n in names if names.count(n) > 1})]
    images = docs / "images"
    assets = {p.relative_to(docs).as_posix() for p in images.rglob("*") if p.is_file()} if images.is_dir() else set()

    converter = Converter(pages, assets)
    wiki.mkdir(parents=True, exist_ok=True)
    written = []
    for page in pages.values():
        target = wiki / f"{page.name}.md"
        target.write_text(converter.page(page), encoding="utf-8")
        written.append(target)
    index = wiki / f"{INDEX}.md"
    index.write_text(index_page(nav, pages, site_description(mkdocs_yml)), encoding="utf-8")
    written.append(index)

    keep = {f"{p.name}.md" for p in pages.values()}
    for stale in wiki.glob(f"{PREFIX}*.md"):
        if stale.name not in keep:
            stale.unlink()
    wiki_images = wiki / "images"
    for asset in sorted(assets):
        target = wiki / asset
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(docs / asset, target)
        written.append(target)
    if wiki_images.is_dir():
        for stale in sorted(wiki_images.rglob("*"), reverse=True):
            rel = stale.relative_to(wiki).as_posix()
            if stale.is_file() and rel not in assets:
                stale.unlink()
            elif stale.is_dir() and not any(stale.iterdir()):
                stale.rmdir()
    return written, problems + converter.problems


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Copy the Previewer's Backstage TechDocs into wiki/.")
    p.add_argument("source", nargs="?", type=Path, default=DEFAULT_SOURCE,
                   help=f"the Backstage previewer folder (default: {DEFAULT_SOURCE})")
    p.add_argument("--wiki", type=Path, default=REPO / "wiki", help="the wiki folder to write (default: wiki/)")
    args = p.parse_args(argv)
    if not (args.source / "mkdocs.yml").is_file():
        print(f"No mkdocs.yml in {args.source}", file=sys.stderr)
        return 2
    written, problems = convert(args.source, args.wiki)
    for path in written:
        print(f"wrote {path}")
    for problem in problems:
        print(f"warning: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
