"""
Placeholder pages and course-only Previous/Next (MkDocs hook, see `hooks:` in mkdocs.yml).

Placeholders
  A page is a placeholder when it has the `!!! note "In progress"` box before
  its first `##` section (a short intro sentence above the box is fine). A section's overview page (index.md) is also a
  placeholder when every page under it is. As soon as you replace the box with
  real content, the page (and the sections above it) stop being placeholders.

  Every page gets the list of placeholder URLs; javascripts/drafts.js hides links
  to them in the sidebar, in page lists and in the footer. Typing the toggle code
  anywhere on the notes site shows or hides them (remembered in that browser).
  This only hides links: the pages are still public at their URLs and in search.

Previous / Next
  The footer's Previous / Next cards only link pages of the same course
  (a course page and its numbered chapters, e.g. 01-kinematics.md), never
  across to another course or topic.
"""
from __future__ import annotations

import json
import re

from mkdocs.structure.pages import Page

STUB = re.compile(r'^!!!\s+note\s+["\']In progress["\']', re.I | re.M)
SECTION = re.compile(r"^##\s", re.M)
CHAPTER = re.compile(r"^\d+-")

_stub_pages: set[str] = set()  # src_uri of pages that are only a placeholder box
_drafts: list[str] | None = None  # URL paths of placeholder pages, worked out once per build


def on_pre_build(config, **kwargs):
    global _drafts
    _stub_pages.clear()
    _drafts = None


def on_page_markdown(markdown, page, **kwargs):
    box, section = STUB.search(markdown), SECTION.search(markdown)
    if box and (section is None or box.start() < section.start()):
        _stub_pages.add(page.file.src_uri)
    return markdown


def _collect(items, out: dict[str, Page]) -> bool:
    """Add placeholder pages under `items` to `out`; return True if all of them are placeholders."""
    all_draft = True
    for item in items:
        if isinstance(item, Page):
            draft = item.file.src_uri in _stub_pages
        elif item.is_section:
            pages = [c for c in item.children if isinstance(c, Page)]
            index = next((p for p in pages if p.file.name == "index"), None)
            rest = [c for c in item.children if c is not index]
            draft = _collect(rest, out) if rest else (index is not None and index.file.src_uri in _stub_pages)
            if draft and index is not None:
                out[index.file.src_uri] = index
        else:  # external link
            continue
        if draft and isinstance(item, Page):
            out[item.file.src_uri] = item
        all_draft &= draft
    return all_draft


def _course_key(page: Page) -> str:
    """Chapters belong to their folder's course; any other page is its own course."""
    url = page.url.rstrip("/")
    if CHAPTER.match(page.file.name):
        url = url.rsplit("/", 1)[0] if "/" in url else ""
    return url


def on_page_context(context, page, config, nav, **kwargs):
    global _drafts
    if _drafts is None:
        found: dict[str, Page] = {}
        _collect(nav.items, found)
        _drafts = sorted(p.abs_url for p in found.values() if p.abs_url)
    for side in ("previous_page", "next_page"):
        other = getattr(page, side)
        if other is not None and _course_key(other) != _course_key(page):
            setattr(page, side, None)
    return context


def on_post_page(output, page, config, **kwargs):
    script = (
        "<script>window.NB_DRAFTS=" + json.dumps(_drafts or []) + ";"
        "try{if(localStorage.getItem('nb-show-drafts')==='1')"
        "document.documentElement.setAttribute('data-nb-drafts','shown')}catch(e){}</script>"
    )
    return output.replace("</head>", script + "</head>", 1)
