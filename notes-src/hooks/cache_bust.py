"""
Cache busting for our own CSS/JS (MkDocs hook, see `hooks:` in mkdocs.yml).

GitHub Pages lets browsers keep stylesheets and scripts for up to 10 minutes, so after
a push a page could keep using the old extra.css. This adds "?v=<hash of the file>" to
every extra_css / extra_javascript link that points to a file in docs/, so a changed
file always gets a new URL and browsers fetch it right away.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_versions: dict[str, str] = {}  # docs-relative path -> short content hash


def on_config(config, **kwargs):
    _versions.clear()
    docs = Path(config["docs_dir"])
    for entry in [*config["extra_css"], *config["extra_javascript"]]:
        path = getattr(entry, "path", entry)
        file = docs / path
        if "://" not in path and file.is_file():
            _versions[path] = hashlib.sha256(file.read_bytes()).hexdigest()[:10]
    return config


def on_post_page(output, page, config, **kwargs):
    for path, version in _versions.items():
        # href="../../stylesheets/extra.css" / src="javascripts/drafts.js" (any relative prefix)
        output = re.sub(
            r'((?:href|src)="(?:[^"]*/)?' + re.escape(path) + r')"',
            lambda m: f'{m.group(1)}?v={version}"',
            output,
        )
    return output
