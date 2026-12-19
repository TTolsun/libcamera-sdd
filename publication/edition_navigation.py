"""Build the edition chooser from a pinned homepage shell and release metadata."""
from pathlib import Path
import hashlib
import json
import subprocess

from sdd.site_build import verify_site, write_manifest

ROOT = Path(__file__).resolve().parents[1]
BASE = "eee451fa31c4b2fd67dcdf05f5e9518624c5e91a"
EDITION = "reader-preview-9b18b442"


def archived(name):
    return subprocess.check_output(["git", "show", BASE + ":docs/" + name], cwd=ROOT)


def build():
    docs = ROOT / "docs"
    proof = json.loads((ROOT / "publication" / (EDITION + ".json")).read_bytes())
    preview = docs / "upstream" / EDITION
    assert verify_site(preview) == proof["checks"]
    assert proof["build_id"] == json.loads((preview / "site-manifest.json").read_bytes())["build_id"]
    manifest = json.loads(archived("site-manifest.json"))
    count = len(proof["chapters"])
    for path, label, note, prefix in [
        ("index.html", f"새 한국어 설계서 미리보기 · {count}장",
         "전체 아키텍처부터 프레임 반환까지 읽어 보세요. 장 간 교차 검토가 진행 중입니다.", ""),
        ("en/index.html", f"New design guide in Korean · {count} chapters",
         "Explore the architecture and follow a frame through the pipeline. Cross-chapter review is in progress.", "../"),
    ]:
        source = archived(path)
        assert hashlib.sha256(source).hexdigest() == manifest["outputs"][path]
        heading, slot, body = source.decode().partition("</h1>")
        assert slot and body.startswith('<div class="reader-start">')
        link = f'{prefix}upstream/{EDITION}/index.html'
        chooser = f'<p><strong><a href="{link}">{label} →</a></strong><br>{note}</p>'
        (docs / path).write_bytes((heading + slot + chooser + body).encode())
    manifest["inputs"]["edition_navigation"] = dict(
        base=BASE, preview=proof["build_id"], renderer=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    write_manifest(docs, manifest, list(manifest["outputs"]))
    print(verify_site(docs))


if __name__ == "__main__":
    build()
