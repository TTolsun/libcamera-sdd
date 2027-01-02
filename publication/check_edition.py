"""Check release integrity and cross-language routes in the generated edition."""
from editorial_titles import verify_titles
import hashlib
import sys
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ROOT = Path(sys.argv[1]).resolve()
SITE = "https://ttolsun.github.io/libcamera-sdd/"
EXPECTED = set(json.loads(Path(__file__).with_name("reading-pages.json").read_bytes()))
REDIRECTS = json.loads(Path(__file__).with_name("relocations.json").read_bytes())
GUIDE_VIEWS = ["fig-stack", "fig-architecture", "fig-objects",
               "fig-discovery", "fig-frame", "fig-feedback"]


class Page(HTMLParser):
    def __init__(self, path, language):
        self.base = SITE + ("en/" if language == "en" else "")
        self.url = self.base + path.name
        super().__init__()
        self.anchors = set()
        self.headings = []
        self.figures = 0
        self.section = None
        self.map_sections = []
        self.map_titles = {}
        self.languages = set()
        self.expected_routes = {
            "ko": ("../" if language == "en" else "") + path.name,
            "en": ("en/" if language == "ko" else "") + path.name,
        }
        self.switches = set()
        self.language = None
        self.article = False
        self.in_article = False
        self.section_links = []
        text = path.read_text(encoding="utf8")
        for name in ("full", "pages/" + path.stem):
            if text.count(f'href="download/{name}.html?print"') != 1:
                raise ValueError(f"Missing print action for {name} in {path}")
        self.feed(text)
        self.close()
        if (not self.article or self.language != language
                or self.languages != {"ko", "en"} or self.switches != self.languages):
            raise ValueError(f"Missing language or alternate in {path}")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.article = True
            self.in_article = True
        if self.in_article and tag == "a" and attrs.get("href"):
            url = urlsplit(urljoin(self.url, attrs["href"]))
            if url.fragment and url.hostname == urlsplit(SITE).hostname:
                root = urlsplit(self.base).path
                path = unquote(url.path)
                if not path.startswith(root):
                    raise ValueError(f"Destination outside language root: {url.path}")
                self.section_links.append((path[len(root):] or "index.html", unquote(url.fragment)))
        if tag == "meta" and (attrs.get("http-equiv") or "").strip().lower() == "refresh":
            raise ValueError("Automatic navigation is not a document")
        if tag == "html":
            self.language = attrs.get("lang")
        if "id" in attrs:
            self.anchors.add(attrs["id"])
            if tag in ("h2", "h3"):
                self.section = attrs["id"]
                self.headings.append(attrs["id"])
        if tag == "svg" and "data-view" in attrs:
            self.figures += 1
            if attrs["data-view"] in {"structure", "trace"}:
                self.map_sections.append(self.section)
                self.map_titles[self.section] = attrs.get("aria-label", "").strip()
        if ((tag == "link" and attrs.get("rel") == "alternate")
                or (tag == "a" and "hreflang" in attrs)):
            lang = attrs.get("hreflang")
            if lang not in self.expected_routes or attrs.get("href") != self.expected_routes[lang]:
                raise ValueError(f"Incorrect alternate route: {attrs}")
            if tag == "a" and attrs.get("lang") != lang:
                raise ValueError(f"Incorrect language selector: {attrs}")
            (self.languages if tag == "link" else self.switches).add(lang)

    def handle_endtag(self, tag):
        if tag == "article":
            self.in_article = False


def check_section_links(pages):
    if pages.keys() != EXPECTED:
        raise ValueError(f"Different reading inventory: {pages.keys() ^ EXPECTED}")
    for name, page in pages.items():
        for path, anchor in page.section_links:
            target = pages.get(path or name)
            if target is None or anchor not in target.anchors:
                raise ValueError(f"Missing same-language destination from {name} to {path}#{anchor}")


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
        if path.suffix.lower() == ".pdf":
            raise ValueError(f"Unexpected prebuilt PDF {path}")
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link {path}")
        if path.is_file() and path != ROOT / "site-manifest.json":
            content = path.read_bytes()
            if path.suffix in {".html", ".md", ".json", ".js", ".css"} and b"edition/" in content.lower():
                raise ValueError(f"Retired publication path in {path}")
            actual[path.relative_to(ROOT).as_posix()] = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise ValueError("Files or hashes differ from the release manifest")
    verify_titles(ROOT, Path(__file__).with_name("titles.sha256").read_text("ascii").strip(), REDIRECTS)
    routes = {}
    for lang, base in (("ko", ROOT), ("en", ROOT / "en")):
        pages = {p.name: Page(p, lang) for p in base.glob("*.html") if p.name not in REDIRECTS}
        for old, spec in REDIRECTS.items():
            if (old in EXPECTED or Path(old).name != old or not old.endswith(".html")
                    or spec["page"] not in pages or not isinstance(spec["fragments"], dict)
                    or spec["default"] not in pages[spec["page"]].anchors
                    or not set(spec["fragments"].values()) <= pages[spec["page"]].anchors):
                raise ValueError(f"Invalid relocated section in {old}")
            text = (base / old).read_text("utf8")
            if (f'lang="{lang}"' not in text
                    or f'href="{spec["page"]}#{spec["default"]}"' not in text
                    or json.dumps(list(spec["fragments"].items())) not in text
                    or f'location.hash.slice(1))||"{spec["default"]}"' not in text
                    or f'location.replace("{spec["page"]}#"' not in text):
                raise ValueError(f"Invalid bookmark forwarding in {old}")
        check_section_links(pages)
        routes[lang] = {n: (p.headings, p.figures, p.section_links) for n, p in pages.items()}
        if not {"index.html", "glossary.html"} <= pages.keys() or not any(p.figures for p in pages.values()):
            raise ValueError(f"Missing guide, glossary or diagrams in {lang}")
        guide = pages["index.html"]
        if "architecture" not in guide.anchors or guide.map_sections != GUIDE_VIEWS:
            raise ValueError(f"Missing or misplaced guide diagrams in {lang}")
        search = json.loads((base / "assets/search.json").read_text("utf8"))
        indexed = {(row["url"], row["title"]) for row in search if row["title"].strip()}
        for anchor in GUIDE_VIEWS:
            if ("index.html#" + anchor, guide.map_titles[anchor]) not in indexed:
                raise ValueError(f"Unsearchable guide diagram {lang}/{anchor}")
        for row in search:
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
