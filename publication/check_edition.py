"""Check release integrity and cross-language routes in the generated edition."""
from editorial_titles import verify_titles
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1] / "docs"


class Page(HTMLParser):
    def __init__(self, path, language):
        super().__init__()
        self.anchors = set()
        self.headings = []
        self.figures = 0
        self.languages = set()
        self.language = None
        self.article = False
        self.feed(path.read_text(encoding="utf8"))
        self.close()
        if not self.article or self.language != language or self.languages != {"ko", "en"}:
            raise ValueError(f"Missing language or alternate in {path}")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.article = True
        if tag == "meta" and (attrs.get("http-equiv") or "").strip().lower() == "refresh":
            raise ValueError("Automatic navigation is not a document")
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
    manifest = json.loads((ROOT / "site-manifest.json").read_bytes())
    build = manifest.pop("build_id")
    if build != hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest():
        raise ValueError("Wrong build ID")
    expected = manifest["outputs"]
    if (ROOT / "edition").exists() or (ROOT / "404.html").exists() or ".nojekyll" not in expected:
        raise ValueError("Serve only the direct root publication")
    actual = {}
    for path in ROOT.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link {path}")
        if path.is_file() and path != ROOT / "site-manifest.json":
            content = path.read_bytes()
            if path.suffix in {".html", ".md", ".json", ".js", ".css"} and b"edition/" in content.lower():
                raise ValueError(f"Retired publication path in {path}")
            actual[path.relative_to(ROOT).as_posix()] = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise ValueError("Files or hashes differ from the release manifest")
    verify_titles(ROOT, Path(__file__).with_name("titles.sha256").read_text("ascii").strip())
    routes = {}
    for lang, base in (("ko", ROOT), ("en", ROOT / "en")):
        pages = {p.name: Page(p, lang) for p in base.glob("*.html")}
        routes[lang] = {n: (p.headings, p.figures) for n, p in pages.items()}
        if not {"index.html", "glossary.html"} <= pages.keys() or not any(p.figures for p in pages.values()):
            raise ValueError(f"Missing guide, glossary or diagrams in {lang}")
        for row in json.loads((base / "assets/search.json").read_text()):
            url = urlsplit(row["url"])
            if url.scheme or url.netloc or url.path not in pages or (url.fragment and unquote(url.fragment) not in pages[url.path].anchors):
                raise ValueError(f"Broken search entry {row['url']}")
        for name in ["full", *("pages/" + Path(p).stem for p in pages)]:
            for suffix in (".md", ".html"):
                if not (base / "download" / (name + suffix)).read_bytes():
                    raise ValueError(f"Empty export in {lang} for {name}")
    if routes["ko"] != routes["en"]:
        raise ValueError("Different chapter routes, heading anchors or figure counts")
    print(f"{build} {len(actual)} files and {len(routes['ko'])} bilingual page pairs verified")


if __name__ == "__main__":
    check()
