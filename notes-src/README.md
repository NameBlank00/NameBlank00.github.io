# Notes source

Built with Material for MkDocs and published at https://nameblank00.github.io/notes/

## Preview locally
    pip install -r requirements.txt
    mkdocs serve          # open http://127.0.0.1:8000

## Add a chapter
1. Create a Markdown file, e.g. `docs/mathematics/analysis/real-analysis/01-the-real-numbers.md`
2. Add its path under the course in the `nav:` section of `mkdocs.yml` (order there = sidebar order and Previous/Next order)

## Turn a one-page course into a multi-chapter course
Replace `docs/.../real-analysis.md` with a folder `docs/.../real-analysis/` containing `index.md`
plus chapter files, and in `mkdocs.yml` change

    - Real Analysis: mathematics/analysis/real-analysis.md

to

    - Real Analysis:
      - mathematics/analysis/real-analysis/index.md
      - mathematics/analysis/real-analysis/01-the-real-numbers.md

(See Physics → Classical Mechanics → Newtonian Mechanics for a working example.)

## Math
Inline `$...$`, display `$$...$$`. Callouts: `!!! abstract "Theorem"`, `!!! example`,
and a collapsible proof with `??? proof "Proof"`.

## Sidebar
Inside a course, the left sidebar shows only that course's chapters (no links to other
courses). The notes home and the Mathematics/Physics
index pages show the full tree. This is done in `overrides/partials/nav.html`; the logo
and "Back to main site" link go to the main page (`extra.homepage`).

## Research notes
`docs/research/` holds the research notes: one folder per model (HRG, NJL, Quark-Meson, …)
with an overview `index.md`, and one page per form of the model (e.g. Non-Local NJL). Each
stub lists its planned topics. In the full sidebar, Research shows as a single "Research Notes"
line; Mathematics and Physics sit under a "Course Notes" title.

## Writing chapters in LaTeX

Chapters can be written as ordinary LaTeX documents instead of Markdown. Put them in
`tex/` using the same path as the course page in `docs/`:

```
tex/physics/quantum-theory/quantum-field-theory/
    _macros.tex                       shared \newcommand definitions (not a page)
    01-classical-field-theory.tex     one chapter = one page
    02-....tex
```

- Number the files (`01-`, `02-`, …); that's the order in the sidebar.
- The page title is the chapter's first `\section`.
- The website keeps section titles, paragraphs, lists, bold/italic and equations;
  layout commands (margins, `\vspace`, `\newpage`, …) only affect the PDF.
- `\newcommand` macros are expanded, including ones pulled in with `\input{_macros}`.
- Files starting with `_` are never turned into pages.
- The course page (e.g. `docs/physics/quantum-theory/quantum-field-theory.md`) must
  already be in `nav`; the chapters are added under it in the sidebar automatically,
  and a numbered "Chapters" list is added at the bottom of the course page.

The conversion is done by `hooks/latex.py` with pandoc (installed through
`pypandoc_binary` in `requirements.txt`). If a `.tex` file can't be converted, the
build fails and the live site keeps its previous version.

## Placeholder pages

A page whose `!!! note "In progress"` box comes before its first `##` section is a
placeholder. Links to placeholders are hidden in the sidebar, page lists and
Previous/Next cards, and so is any section whose pages are all placeholders,
including headings on overview pages (e.g. "Relativity" on the Physics page). As soon
as a page gets real content (the box is removed), it appears everywhere
automatically. See `hooks/drafts.py` and `docs/javascripts/drafts.js`.

To show or hide placeholders in your own browser, type the toggle code anywhere on
the notes site, or into the search box (the way to do it on a phone). The choice is remembered in that browser.
This only hides links: the pages are still public and show up in search.

## Previous / Next

The Previous/Next cards at the bottom of a page only link within one course (the
course page and its chapters), never to another course or topic. The sidebar
likewise shows only the current course's chapters.

## Back link on small screens

On phones and tablets the sidebar is inside the menu, so each page shows
"← <parent>" and "Main site" above its title (`overrides/main.html`). A chapter
goes back to its course, a course to its field, and a field to the notes home.

## Browser caching

GitHub Pages lets browsers keep CSS/JS files for up to 10 minutes. `hooks/cache_bust.py`
adds `?v=<content hash>` to the links to `extra.css` and our scripts, so after a push
browsers load the changed files right away.
