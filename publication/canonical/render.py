"""Build the bilingual public reader using camera-hal-sdd-generator and local Mermaid assets."""
import argparse
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from types import SimpleNamespace

from sdd import full_document as fd, site_config
from sdd.config import load
from sdd.design_study.book_downloads import reading_order
from sdd.design_study.book_pages import (
    DisplayText, KOREAN, MERMAID_ENTRY, _english, _heading_search, _html_path,
    _navigation, _render, _section, _write_assets, _write_pages, glossary, selector,
)
from sdd.site_build import verify_site, write_manifest
from sdd.site_pdf import render_pdfs


def header(doc, current, rows, english, groups, available):
    lang = 'en' if english else 'ko'
    if english:
        parser = DisplayText(_english)
        parser.feed(doc)
        doc = ''.join(parser.output).replace('<html lang="ko">', '<html lang="en">', 1)
        doc = doc.replace('href="./assets/', 'href="../assets/').replace('src="./assets/', 'src="../assets/')
    doc = re.sub(r'(<aside id="sidebar">.*?<nav [^>]*>).*?</nav>',
                 lambda m: m[1] + _navigation(rows, current, lang, groups) + '</nav>', doc, count=1, flags=re.S)
    config, slot = site_config.read(doc, current)
    config.update(language=lang, storageRoot='../' if english else './')
    doc = selector(site_config.replace(doc, slot, config), current, english)
    doc = doc.replace('</head>', '<style>.language-selector summary{list-style:none}'
                      '.language-selector summary::-webkit-details-marker{display:none}</style></head>', 1)
    old, new = (('Review copy', 'Current edition · Human review pending') if english
                else ('검토용 문서', '정본 · 사람 검토 대기'))
    doc = doc.replace(f'<span class="review-state">{old}</span>',
                      f'<span class="review-state">{new}</span>', 1)
    if not english and current not in available:
        doc = re.sub(r'<link rel="alternate" hreflang="en"[^>]*>', '', doc)
        doc = re.sub(r'<a lang="en" hreflang="en"[^>]*>English</a>',
                     '<span aria-disabled="true" style="display:block;padding:.4rem .65rem;white-space:nowrap;color:var(--muted)">English · 번역 준비 중</span>'
                     '<a lang="en" href="en/index.html">영문 시작하기</a>', doc)
    menu = fd._menu(('en/' if english else '') + current, english,
                    fd.download_name('libcamera SDD', english), pdf_downloads=True)
    zipfile_url = ('../' if english else '') + 'manuscripts.zip'
    label = 'Both languages' if english else '한영 원고 전체'
    link = (f'<hr style="border:0;border-top:1px solid var(--line);margin:.25rem 0">'
            f'<a href="{zipfile_url}" download="libcamera-sdd.zip" '
            f'style="display:block;padding:.35rem .65rem">{label} (.zip)</a>')
    menu = menu.replace('</div></nav>', link + '</div></nav>')
    return doc.replace('<button id="search-open"', menu + '<button id="search-open"', 1)


def render(root, edition, lang, texts, version, available=()):
    en = lang == 'en'
    out = root/'en' if en else root
    (out/'assets').mkdir(parents=True, exist_ok=True)
    rendered, entries, rows, search = {}, [], [], []
    for name, text in texts.items():
        if en and KOREAN.search(text):
            raise ValueError(f'Untranslated content in {name}')
        title, _ = _section(text, 12)
        body = text.partition('\n')[2]
        if en and name == "index.md" and len(texts)<len(edition['navigation']):
            body = re.sub(r"\[([^\]]+)\]\((chapter-\d+\.md)\)",
                          lambda m:m[0] if m[2] in texts else m[1], body)
        ids = iter(range(1, len(body)+1))
        body = re.sub(r'^#{2,5} .+$', lambda m: m[0] + ' {#section-' + str(next(ids)) + '}', body, flags=re.M)
        content, toc, tokens = _render(body, name, set(texts), None, '', edition['commit'])
        if name == 'index.md':
            cards = ''.join(f'<section><h3>{who}</h3><p>{goal}</p><a href="#section-{where}">{action} →</a></section>'
                            for who, goal, where, action in edition['cards'][lang])
            if len(available) < len(edition['navigation']):
                count, total = len(available)-1, len(edition['navigation'])-1
                note = (f"This edition includes the introduction and {count} of {total} chapters in English. "
                        "The remaining translations are under review." if en else
                        f"한국어 전 {total}장 중 {count}장과 입문을 영어로도 읽을 수 있습니다.")
                content += '<p class="edition-note">'+note+'</p>'
            content = content.replace('<h2', '<div class="reader-start">' + cards + '</div><h2', 1)
        item = edition['navigation'][name]
        group = edition['groups'][item['group']][lang]
        rows.append((group, item[lang], _html_path(name)))
        entries.append((group, title, name))
        rendered[name] = title, {}, content, toc
        search.append(dict(title=title, page=title, url=_html_path(name)))
        search.extend(_heading_search(tokens, title, name))
    (out/'assets/search.json').write_text(json.dumps(search, ensure_ascii=False), encoding='utf8')
    _write_pages(SimpleNamespace(paths={}, sdd_dir=root/'.unused'), out, entries, {}, rendered, {},
                 {'pages':{}}, {}, ('../' if en else '')+'assets/mermaid/'+MERMAID_ENTRY,
                 title='libcamera SDD', asset_version=version, terms_version='',
                 transform=lambda doc, current:header(doc, current, rows, en, edition['groups'], available))


def downloads(root, edition, names):
    views = []
    def export(pair, contents):
        for name, value in zip(pair, contents, strict=True):
            path = root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value, encoding='utf8', newline='\n')
            if name.endswith('.html'):
                views.append(name)
    for english in [False, True]:
        pages = []
        for name in names["en" if english else "ko"]:
            page = ('en/' if english else '')+_html_path(name)
            html = (root/page).read_text('utf8')
            pages.append((page, html))
            export(fd.page_paths(page, english), fd._page_copy(html, page, english, edition['url']))
        export(fd.paths(english), fd._combined(pages, english=english, site_title='libcamera SDD',
                                               source_commit=edition['commit'], public_url=edition['url']))
    render_pdfs(root, views, edition['url'])


def build(source, root, profile, mermaid, *, proof=False):
    edition = json.loads((source/'edition.json').read_bytes())
    books = {lang:{name:(source/lang/name).read_text('utf8') for name in edition['navigation'] if (source/lang/name).is_file()}
             for lang in ('ko', 'en')}
    names = reading_order(books['ko'], books['ko'])
    if 'index.md' not in books['en'] or len(names)!=len(edition['navigation']):
        raise ValueError('Missing canonical source')
    available = {_html_path(name) for name in books['en']}
    for name in names:
        def structure(text):
            return (re.findall(r'^(#{1,5}) ',text,re.M),
                    re.findall(r'\]\(([^)]+)\)',text),
                    [re.sub(r'"[^"]+"|\|[^|]+\|', '_', s) for s in text.split(chr(96)*3)[1::2]])
        if name not in books['en']:
            continue
        if structure(books['ko'][name]) != structure(books['en'][name]):
            raise ValueError(f'Inconsistent structures: {name}')
    if root.exists() and any(root.iterdir()):
        raise ValueError('Use an empty build directory.')
    cfg = load(profile.resolve(),require_explicit_cli=True)
    version, _ = _write_assets(cfg, root, mermaid.resolve(), {}, glossary.Glossary([],set(),False))
    (root/'.nojekyll').touch()
    inputs = {}
    with zipfile.ZipFile(root/'manuscripts.zip','w') as z:
        for lang, book in books.items():
            render(root, edition, lang, book, version, available)
            for name, text in book.items():
                key = lang+'/'+name
                content = text
                if lang=='en' and name=='index.md':
                    content = re.sub(r"\[([^\]]+)\]\((chapter-\d+\.md)\)",
                                     lambda m:m[0] if m[2] in book else m[1], text)
                z.writestr(zipfile.ZipInfo(key), content.encode(), compress_type=zipfile.ZIP_DEFLATED)
                inputs[key] = hashlib.sha256(text.encode()).hexdigest()
    if proof:
        return
    downloads(root, edition, books)
    meta = dict(schema=1, source_commit=edition['commit'], human_review='pending', inputs=inputs)
    write_manifest(root,meta,[p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()])
    manifest = root/'site-manifest.json'
    manifest.write_bytes(manifest.read_bytes().replace(b'\r\n', b'\n'))
    print(meta['build_id'],verify_site(root),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['source','output','profile','mermaid']:
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    build(args.source,args.output,args.profile,args.mermaid)
