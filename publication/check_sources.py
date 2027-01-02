"""Reject site outputs even when a contributor bypasses .gitignore."""
import subprocess

# Keep the original before/after examples from the small offline demos.
examples = {f"{base}/{revision}/site/{page}.html"
            for base in ("cli-runners/mini-hal", "llm-visuals/import-replay")
            for revision in ("before", "after") for page in ("index", "completion")}
paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
for path in paths:
    if path.lower().startswith("docs/") or (
            path.lower().endswith((".html", ".htm", ".pdf")) and path not in examples):
        raise SystemExit(f"Generated file in Git: {path}")
