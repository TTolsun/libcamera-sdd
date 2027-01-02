"""Reject site outputs and archived verification runs even when a contributor bypasses .gitignore."""
import subprocess

# Keep the original before/after examples from the small offline demos.
examples = {f"{base}/{revision}/site/{page}.html"
            for base in ("cli-runners/mini-hal", "llm-visuals/import-replay")
            for revision in ("before", "after") for page in ("index", "completion")}
evidence_dirs = ("publication/", "cli-runners/", "qwen-full/")
archive_extensions = (".zip", ".gz", ".xz", ".tgz", ".tar", ".bz2", ".zst",
                      ".7z", ".rar", ".lzma", ".lz4")
paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
for path in paths:
    lower = path.lower()
    if lower.startswith(evidence_dirs) and lower.endswith(archive_extensions):
        raise SystemExit(f"Keep verification archives outside Git: {path}")
    if lower.startswith("docs/") or (
            lower.endswith((".html", ".htm", ".pdf")) and path not in examples):
        raise SystemExit(f"Generated file in Git: {path}")
