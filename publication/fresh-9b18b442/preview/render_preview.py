"""Build the separate Korean preview with the public reader and local Mermaid."""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

from sdd import full_document as fd, site_config, glossary
from sdd.config import load
from sdd.design_study.book_pages import (
    MERMAID_ENTRY, _heading_search, _html_path, _navigation, _render,
    _section, _write_assets, _write_pages,
)
from sdd.site_pdf import render_pdfs

source, mermaid, profile, root = map(Path, sys.argv[1:])
commit = "9b18b4427c28a51ceb895f92847adc5f60cfbdfd"
base = "https://ttolsun.github.io/libcamera-sdd/"
url = base + "preview/"
title = "libcamera SDD · 초안"
groups = {"start": {"ko": "시작하기"}, "vendor": {"ko": "For Vendor"}, "dev": {"ko": "For Developer"}}
# Topics overlap with the current edition but chapter numbers have changed.
items = [
    ("start", "한눈에 보기", "읽는 순서를 안내하는 초안입니다. 1·2장은 자동 검토를 통과했고 3·4장은 설계 검토가 남았습니다.", "index", "첫 화면"),
    ("vendor", "공개 API와 반환값", "공개 API의 호출 순서와 반환값을 수정한 뒤 독자·기술·설계 자동 검토를 통과했습니다. 사람 검토는 아직 받지 않았습니다.", "index", "공개판 입문"),
    ("dev", "CameraManager와 스레드", "Codex로 작성한 비교 원고입니다. 정지 요청과 신호 전달의 예외를 보완해 독자·기술·설계 자동 검토를 통과했습니다. 사람 검토는 아직 받지 않았습니다.", "chapter-02", "팩토리와 핸들러 수명"),
    ("dev", "미디어 장치 열거와 인계", "독자·기술 검토를 통과했지만 설계 검토에서 두 가지 수정이 필요합니다. 장치 노드가 없는 엔티티도 정규식에 중복으로 일치하면 검색 결과에 영향을 줄 수 있습니다. 열거 객체 생성, 필터 추가, 스캔 중 하나만 실패해도 열거가 중단됩니다.", "chapter-01", "장치 검색과 획득"),
    ("dev", "핸들러 매칭과 카메라 등록", "수정본이 독자·기술 검토를 통과했습니다. 최종 설계 검토가 남아 있습니다.", "chapter-02", "팩토리와 핸들러 수명"),
]
names = ["index.md"] + [f"chapter-{i:02}.md" for i in range(1, 5)]
texts = {name: (source/"ko"/name).read_text("utf8") for name in names}
if root.exists() and any(root.iterdir()):
    raise ValueError("Use a new output directory")
root.mkdir(parents=True, exist_ok=True)
cfg = load(profile.resolve(), require_explicit_cli=True)
version, _ = _write_assets(cfg, root, mermaid.resolve(), {}, glossary.Glossary([],set(),False))
rendered, entries, rows, search = {}, [], [], []
views = {"chapter-02.md": json.loads((source/"chapter-02.views.json").read_bytes())}


def header(doc, current):
    doc = re.sub(r'(<aside id="sidebar">.*?<nav [^>]*>).*?</nav>',
                 lambda m: m[1] + _navigation(rows, current, "ko", groups) + "</nav>", doc, count=1, flags=re.S)
    config, slot = site_config.read(doc, current)
    config.update(language="ko", storageRoot="./")
    doc = site_config.replace(doc, slot, config)
    doc = doc.replace('class="review-state">검토용 문서', 'class="review-state">초안 · 검토 중')
    menu = fd._menu(current, False, fd.download_name(title, False), pdf_downloads=True)
    menu = menu.replace("</div></nav>", '<a href="manuscripts.zip" download="libcamera-preview.zip" style="display:block;padding:.4rem .65rem">초안 전체 (.zip)</a></div></nav>')
    return doc.replace('<button id="search-open"', menu + '<button id="search-open"', 1)


with zipfile.ZipFile(root/"manuscripts.zip", "w", compression=zipfile.ZIP_DEFLATED) as z:
    for name, (group, label, note, target, other) in zip(names, items, strict=True):
        text = texts[name]
        heading, _ = _section(text, 12)
        body = text.partition("\n")[2]
        ids = iter(range(1, len(body)+1))
        body = re.sub(r"^#{2,5} .+$", lambda m: m[0]+" {#section-"+str(next(ids))+"}",body,flags=re.M)
        content, toc, tokens = _render(body, name, set(names), None, "", commit, figure_views=views.get(name))
        link = base + target + ".html"
        intro = (f'<p class="edition-note"><strong>초안</strong> · {note} '
                 f'<a href="{link}" target="_blank" rel="noopener noreferrer">기존판에서 {other} 보기 ↗</a></p>')
        section = groups[group]["ko"]
        rows.append((section, label, _html_path(name)))
        entries.append((section, heading, name))
        rendered[name] = heading, {}, intro + content, toc
        search.append(dict(title=heading, page=heading, url=_html_path(name)))
        search.extend(_heading_search(tokens, heading, name))
        z.writestr(name, f"> 초안 · {note}\n\n" + text)
(root/"assets/search.json").write_text(json.dumps(search, ensure_ascii=False), encoding="utf8")
_write_pages(SimpleNamespace(paths={},sdd_dir=root/".unused"), root, entries, {}, rendered, {},
             {"pages":{}}, {}, "assets/mermaid/"+MERMAID_ENTRY, title=title, asset_version=version,
             terms_version="", transform=header)
views = []


def export(pair, contents):
    for name, value in zip(pair, contents, strict=True):
        path = root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf8", newline="\n")
        if name.endswith(".html"):
            views.append(name)


pages = []
for name in names:
    page = _html_path(name)
    html = (root/page).read_text("utf8")
    pages.append((page, html))
    export(fd.page_paths(page, False), fd._page_copy(html, page, False, url))
export(fd.paths(False), fd._combined(pages, english=False, site_title=title, source_commit=commit, public_url=url))
render_pdfs(root, views, url)
print("Rendered", len(pages), "pages and", len(views), "PDFs")
