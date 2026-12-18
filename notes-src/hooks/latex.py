"""
LaTeX chapters -> plain notes pages (MkDocs hook, see `hooks:` in mkdocs.yml).

Write chapters as ordinary LaTeX documents in

    notes-src/tex/<course path>/<NN-name>.tex
    e.g. notes-src/tex/physics/quantum-theory/quantum-field-theory/01-classical-field-theory.tex

The course's page (docs/<course path>.md or docs/<course path>/index.md) must already
be in `nav`. At build time every .tex file is converted with pandoc and added to the
sidebar under that course, in file-name order (so number them 01-, 02-, ...):

  - kept:    section titles, paragraphs, lists, bold/italic, inline and display equations
  - dropped: page layout (documentclass options, \\vspace, \\newpage, margins, ...)
  - macros:  \\newcommand definitions are expanded, including ones from \\input files

Files whose names start with "_" are not pages; use them for shared definitions,
e.g. \\input{_macros} at the top of each chapter.

The page title is the chapter's first \\section.
"""
from __future__ import annotations

import re
from pathlib import Path

import pypandoc
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File

TEX_DIR = Path(__file__).resolve().parent.parent / "tex"

# Plain Markdown plus $...$ / $$...$$ math, which pymdownx.arithmatex hands to MathJax.
PANDOC_TO = "markdown_strict+tex_math_dollars+pipe_tables"
PANDOC_ARGS = ["--wrap=none"]
DISPLAY_MATH = re.compile(r"\$\$(.+?)\$\$", re.S)

_chapters: dict[str, list[Path]] = {}  # course path -> its .tex chapters, sorted
_cache: dict[Path, tuple[float, str]] = {}  # .tex path -> (mtime, markdown)


def _find_chapters() -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    if TEX_DIR.is_dir():
        for tex in sorted(TEX_DIR.rglob("*.tex")):
            if tex.name.startswith("_"):
                continue
            course = tex.parent.relative_to(TEX_DIR).as_posix()
            found.setdefault(course, []).append(tex)
    return found


def _page_uri(course: str, tex: Path) -> str:
    return f"{course}/{tex.stem}.md"


def _convert(tex: Path) -> str:
    mtime = tex.stat().st_mtime
    cached = _cache.get(tex)
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        md = pypandoc.convert_file(
            str(tex), PANDOC_TO, format="latex",
            extra_args=PANDOC_ARGS, cworkdir=str(tex.parent),
        )
    except RuntimeError as e:
        raise PluginError(f"Could not convert {tex.relative_to(TEX_DIR.parent)}:\n{e}") from e
    # pandoc leaves display math inside the paragraph ("... equation $$...$$ so ...");
    # put each display equation on its own lines so it renders as a block.
    md = DISPLAY_MATH.sub(lambda m: f"\n\n$$\n{m.group(1).strip()}\n$$\n\n", md)
    _cache[tex] = (mtime, md)
    return md


def _attach(nav, course: str, chapter_uris: list[str]) -> bool:
    """Turn the course's nav entry into a section: [course page, chapter, chapter, ...]."""
    targets = {f"{course}.md", f"{course}/index.md"}
    for i, entry in enumerate(nav):
        if isinstance(entry, dict):
            (title, value), = entry.items()
            if isinstance(value, str) and value in targets:
                nav[i] = {title: [value, *chapter_uris]}
                return True
            if isinstance(value, list) and value and all(isinstance(v, str) for v in value) \
                    and value[0] in targets:
                nav[i] = {title: [value[0], *chapter_uris]}
                return True
            if isinstance(value, list) and _attach(value, course, chapter_uris):
                return True
        elif isinstance(entry, str) and entry in targets:
            nav[i] = {course.rsplit("/", 1)[-1].replace("-", " ").title(): [entry, *chapter_uris]}
            return True
    return False


def on_config(config, **kwargs):
    global _chapters
    _chapters = _find_chapters()
    for course, texs in _chapters.items():
        uris = [_page_uri(course, t) for t in texs]
        if not _attach(config["nav"], course, uris):
            raise PluginError(
                f"tex/{course}/ has chapters, but no nav entry for {course}.md or "
                f"{course}/index.md in mkdocs.yml. Add the course page to nav first."
            )
    return config


def on_files(files, config, **kwargs):
    for course, texs in _chapters.items():
        for tex in texs:
            uri = _page_uri(course, tex)
            if files.get_file_from_path(uri) is not None:
                raise PluginError(f"docs/{uri} already exists; tex/{course}/{tex.name} would replace it.")
            files.append(File.generated(config, uri, content=_convert(tex)))
    return files


def _title(md: str, tex: Path) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return tex.stem.split("-", 1)[-1].replace("-", " ").title()


def on_page_markdown(markdown, page, **kwargs):
    """List a LaTeX course's chapters at the bottom of its course page."""
    src = page.file.src_uri
    for course, texs in _chapters.items():
        if src == f"{course}.md":
            prefix = course.rsplit("/", 1)[-1] + "/"
        elif src == f"{course}/index.md":
            prefix = ""
        else:
            continue
        items = "\n".join(
            f"{i}. [{_title(_convert(t), t)}]({prefix}{t.stem}.md)" for i, t in enumerate(texs, 1)
        )
        return markdown.rstrip() + "\n\n## Chapters\n\n" + items + "\n"
    return markdown
