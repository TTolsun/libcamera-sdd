"""Check release integrity and cross-language routes in the generated edition."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1] / "docs" / "edition"


class Page(HTMLParser):
    def __init__(self, path, language):
        super().__init__()
        self.anchors = set()
        self.headings = []
        self.figures = 0
        self.languages = set()
        self.language = None
        self.feed(path.read_text(encoding="utf8"))
        self.close()
        if self.language != language or self.languages != {"ko", "en"}:
            raise ValueError(f"Missing language or alternate in {path}")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.language = attrs.get("lang")
        if "id" in attrs:
            self.anchors.add(attrs["id"])
            if tag in ("h2", "h3"):
                self.headings.append(attrs["id"])
        if tag == "svg" and "data-view" in attrs:
            self.figures += 1
        if tag == "link" and attrs.get("rel") == "alternate":
            self.languages.add(attrs.get("hreflang"))


def check():
    expected = json.loads((ROOT / "site-manifest.json").read_text())["outputs"]
    actual = {}
    for path in ROOT.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link {path}")
        if path.is_file() and path != ROOT / "site-manifest.json":
            actual[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("Files or hashes differ from the release manifest")
    routes = {}
    for lang, base in (("ko", ROOT), ("en", ROOT / "en")):
        pages = {p.name: Page(p, lang) for p in base.glob("*.html")}
        routes[lang] = {n: (p.headings, p.figures) for n, p in pages.items()}
        if not {"index.html", "glossary.html"} <= pages.keys() or not any(p.figures for p in pages.values()):
            raise ValueError(f"Missing guide, glossary or diagrams in {lang}")
        for row in json.loads((base / "assets/search.json").read_text()):
            url = urlsplit(row["url"])
            if url.path not in pages or (url.fragment and unquote(url.fragment) not in pages[url.path].anchors):
                raise ValueError(f"Broken search entry {row['url']}")
        for name in ["full", *("pages/" + Path(p).stem for p in pages)]:
            for suffix in (".md", ".html"):
                if not (base / "download" / (name + suffix)).read_bytes():
                    raise ValueError(f"Empty export in {lang} for {name}")
    if routes["ko"] != routes["en"]:
        raise ValueError("Different chapter routes, heading anchors or figure counts")
    print(f"{len(actual)} files and {len(routes['ko'])} bilingual page pairs verified")


if __name__ == "__main__":
    check()
