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
    ("start", "두 판 비교하기", "한국어 초안 4편을 공개판과 비교할 수 있습니다. 각 글에서 관련 주제를 새 탭으로 열어 보세요.", "index", "공개판 첫 화면"),
    ("vendor", "공개 API와 반환값", "기술 검토에서 오류가 발견됐습니다. 연결이 끊겼을 때 모든 호출이 -ENODEV를 반환하지는 않습니다. 구성과 요청 생성은 nullptr을 반환할 수 있습니다.", "index", "공개판 입문"),
    ("dev", "CameraManager와 스레드", "설계 검토 후 수정 대기 중입니다. 재시작 시 이전 초기화 상태를 읽는 경로와 다음 팩토리로 넘어가는 조건이 그림에 빠져 있습니다.", "chapter-02", "팩토리와 핸들러 수명"),
    ("dev", "미디어 장치 열거와 인계", "설계 검토 후 수정 대기 중입니다. udev에서 처리를 보류하는 조건과 sysfs로 전환하는 경로가 일부 그림에서 본문과 다릅니다.", "chapter-01", "장치 검색과 획득"),
    ("dev", "핸들러 매칭과 카메라 등록", "수정본이 독자·기술 검토를 통과했습니다. 최종 설계 검토가 남아 있습니다.", "chapter-02", "팩토리와 핸들러 수명"),
]
names = ["index.md"] + [f"chapter-{i:02}.md" for i in range(1, 5)]
texts = {name: (source/"ko"/name).read_text("utf8") for name in names[1:]}
texts["index.md"] = "# libcamera 설계 문서 비교\n\n## 새 원고 읽기\n\n" + "\n\n".join(
    f"- [{texts[name].splitlines()[0][2:]}]({name})" for name in names[1:]
) + "\n\n## 검토 범위\n\n새 목차는 libcamera 소스에서 다시 구성했습니다. 같은 번호의 장이 서로 다른 주제를 다룰 수 있습니다. 본문 위의 비교 링크는 주제가 가까운 공개판 문서로 연결됩니다.\n\n네 편 모두 초안입니다. 첫 세 편은 검토에서 발견한 문제를 수정하기 전이며, 마지막 글은 수정 후 최종 설계 검토를 기다리고 있습니다. 다운로드 파일에는 이 비교판의 한국어 원고만 담았습니다.\n"
if root.exists() and any(root.iterdir()):
    raise ValueError("Use a new output directory")
root.mkdir(parents=True, exist_ok=True)
cfg = load(profile.resolve(), require_explicit_cli=True)
version, _ = _write_assets(cfg, root, mermaid.resolve(), {}, glossary.Glossary([],set(),False))
rendered, entries, rows, search = {}, [], [], []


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
        content, toc, tokens = _render(body, name, set(names), None, "", commit)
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
