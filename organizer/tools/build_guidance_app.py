"""Package course Markdown as independent, offline review pages and an index.

No Fabric calls, deployment, hosting, or browser runtime dependencies.
Optional local Mermaid rendering uses the pinned npm development tools.
Static review output has no authentication or release enforcement.
The manifest is a local review receipt, NOT a Fabric item/app definition.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
PAGES = (
    ("01_intro.md", "Start", "01 · Introduction"),
    ("02_environment_check.md", "Start", "02 · Environment check"),
    ("03_lab1_omop_notebook.md", "Guided labs", "03 · Lab 1: Spark SQL"),
    ("04_lab2_omop_analytical_tables.md", "Guided labs", "04 · Lab 2: Dataflow Gen2"),
    ("05_lab3_omop_notebook_charts.md", "Guided labs", "05 · Lab 3: Copilot charts"),
    ("06_lab4_omop_data_agent.md", "Guided labs", "06 · Lab 4: Lakehouse agent"),
    ("07_open_hack_kickoff.md", "Open hack", "07 · Kickoff"),
    ("08_open_hack_challenges.md", "Open hack", "08 · Ideas and tools"),
    ("09_architecture.md", "Open hack", "09 · Architecture"),
    ("10_foundry_stretch.md", "Stretch", "10 · Foundry"),
    ("11_omop_data_reference.md", "Optional references", "11 · OMOP reference"),
    ("12_cms_reference.md", "Optional references", "12 · CMS reference"),
)
# Preserve protected-app bookmarks, fragments, and existing SQL release decisions.
STABLE_LESSON_IDS = {
    "04_lab2_omop_analytical_tables": "04_lab2_omop_semantic_model",
    "05_lab3_omop_notebook_charts": "05_lab3_omop_report",
}
THEME_SCRIPT = """  (() => {
    const param = new URLSearchParams(window.location.search).get("scoutTheme");
    const theme = param === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", theme);
  })();"""
MENU_SCRIPT = """  (() => {
    const menu = document.getElementById("course-menu");
    const smallScreen = window.matchMedia("(max-width: 54rem)");
    const adapt = () => { menu.open = !smallScreen.matches; };
    adapt();
    smallScreen.addEventListener("change", adapt);
  })();"""
MERMAID_CONFIG = {
    "securityLevel": "strict",
    "deterministicIds": True,
    "theme": "base",
    "fontFamily": "Segoe UI, Aptos, Calibri, sans-serif",
    "htmlLabels": False,
    "flowchart": {"htmlLabels": False},
}
CSS = """
:root {
  color-scheme: light;
  --cp-bg: #f3f8fc;
  --cp-bg-elevated: #f8fbfe;
  --cp-surface: #ffffff;
  --cp-surface-soft: #eaf3fa;
  --cp-border: #cfe0ee;
  --cp-border-strong: #7a9bb8;
  --cp-text: #1b2b3a;
  --cp-text-muted: #46596b;
  --cp-text-soft: #566b7e;
  --cp-accent: #0067b8;
  --cp-accent-hover: #005a9e;
  --cp-accent-soft: rgba(0, 103, 184, 0.08);
  --cp-accent-fg: #ffffff;
  --cp-success: #0f7b4f;
  --cp-danger: #c42b1c;
  --cp-warning: #f59e0b;
  --cp-link: #0078d4;
  --cp-shadow: 0 18px 48px rgba(0, 70, 130, 0.12);
  --cp-overlay: rgba(255, 255, 255, 0.8);
  --cp-panel: rgba(255, 255, 255, 0.86);
  --cp-panel-strong: rgba(255, 255, 255, 0.96);
  --cp-sheen: rgba(255, 255, 255, 0.55);
  --cp-highlight: rgba(0, 103, 184, 0.12);
  --lesson-prompt-bg: #e8f2ff;
  --lesson-prompt-fg: #004578;
  --lesson-code-bg: #edf8ef;
  --lesson-code-fg: #164b2b;
  --lesson-info-bg: #fff8d6;
  --lesson-info-fg: #634b00;
  --lesson-caution-bg: #fff0ef;
  --lesson-caution-fg: #8e1b14;
}
html[data-theme="dark"] {
  color-scheme: dark;
  --cp-bg: #3d3b3a;
  --cp-bg-elevated: #343231;
  --cp-surface: #292929;
  --cp-surface-soft: #2e2e2e;
  --cp-border: #474747;
  --cp-border-strong: #5f5f5f;
  --cp-text: #dedede;
  --cp-text-muted: #919191;
  --cp-text-soft: #b0b0b0;
  --cp-accent: #82c7ff;
  --cp-accent-hover: #a6d7ff;
  --cp-accent-soft: rgba(130, 199, 255, 0.14);
  --cp-accent-fg: #1a1a1a;
  --cp-success: #4ade80;
  --cp-danger: #f87171;
  --cp-warning: #fbbf24;
  --cp-link: #4da6ff;
  --cp-shadow: 0 18px 48px rgba(0, 0, 0, 0.32);
  --cp-overlay: rgba(41, 41, 41, 0.88);
  --cp-panel: rgba(41, 41, 41, 0.72);
  --cp-panel-strong: rgba(41, 41, 41, 0.96);
  --cp-sheen: rgba(255, 255, 255, 0.04);
  --cp-highlight: rgba(130, 199, 255, 0.12);
  --lesson-prompt-bg: #102e49;
  --lesson-prompt-fg: #c9e6ff;
  --lesson-code-bg: #153322;
  --lesson-code-fg: #c8efd1;
  --lesson-info-bg: #3b3215;
  --lesson-info-fg: #ffe599;
  --lesson-caution-bg: #421e1c;
  --lesson-caution-fg: #ffd1cc;
}
* { box-sizing: border-box; }
html { scroll-padding-top: 1rem; }
body { margin: 0; background: var(--cp-bg); color: var(--cp-text);
  font: 1rem/1.65 "Segoe UI", Aptos, Calibri, -apple-system, BlinkMacSystemFont, sans-serif; }
a { color: var(--cp-link); text-decoration: underline; text-underline-offset: .2em; }
a:hover { color: var(--cp-accent); }
:focus-visible { outline: 3px solid var(--cp-accent); outline-offset: 4px; }
.skip { position: absolute; left: -10000px; }
.skip:focus { left: 1rem; top: 1rem; padding: 1rem; z-index: 3;
  background: var(--cp-surface); }
header, footer { padding: 1.5rem 2rem; background: var(--cp-surface);
  border-bottom: 1px solid var(--cp-border); }
header h1 { margin: 0; font-size: 1.75rem; }
.status { color: var(--cp-text); border-left: 4px solid var(--cp-accent); padding-left: 1rem; }
.layout { display: grid; grid-template-columns: minmax(15rem, 19rem) minmax(0, 1fr);
  max-width: 100rem; margin: auto; }
.layout:has(.course-menu:not([open])) { grid-template-columns: minmax(0, 1fr); }
.course-menu { min-width: 0; border-right: 1px solid var(--cp-border); }
.course-menu > summary { cursor: pointer; padding: 1rem 1.5rem; font-weight: 600;
  background: var(--cp-surface); border-bottom: 1px solid var(--cp-border); }
.menu-action { color: var(--cp-text-muted); font-weight: 400; }
.course-menu[open] .menu-expand, .course-menu:not([open]) .menu-collapse { display: none; }
.course-nav { padding: 0 1.5rem 1.5rem; max-height: 70vh; overflow-y: auto; }
.course-nav h2 { font-size: 1rem; margin: 1.5rem 0 .5rem; }
.course-nav ul { list-style: none; padding: 0; }
.course-nav a { display: block; padding: .5rem; border-radius: .625rem; }
.course-nav a:hover { background: var(--cp-accent-soft); }
main { min-width: 0; padding: 1.5rem; }
article { margin: 0 0 2rem; padding: 2rem; background: var(--cp-surface);
  border: 1px solid var(--cp-border); border-radius: 16px; }
article > :first-child { margin-top: 0; }
article h2 { font-size: 1.75rem; line-height: 1.25; }
article h3 { font-size: 1.35rem; line-height: 1.35; margin-top: 2rem;
  border-top: 1px solid var(--cp-border-strong); padding-top: 1.25rem; }
h2, h3, h4, h5, h6 { overflow-wrap: anywhere; }
p, li { overflow-wrap: anywhere; }
pre { padding: 1rem; overflow-x: auto; background: var(--lesson-code-bg);
  color: var(--lesson-code-fg); border: 1px solid var(--cp-success);
  border-radius: .625rem; line-height: 1.5; }
code { font-family: Consolas, "Courier New", Courier, monospace; font-size: .9em; }
:not(pre) > code { background: var(--lesson-code-bg); color: var(--lesson-code-fg);
  padding: .1rem .25rem; }
.table-wrap { overflow-x: auto; margin: 1rem 0; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .75rem; border: 1px solid var(--cp-border); text-align: left;
  vertical-align: top; min-width: 6rem; }
th { background: var(--cp-surface-soft); }
blockquote, .admonition { margin: 1rem 0; padding: .75rem 1rem;
  background: var(--lesson-info-bg); color: var(--lesson-info-fg);
  border-left: 4px solid var(--cp-warning); }
.admonition-copilot { background: var(--lesson-prompt-bg); color: var(--lesson-prompt-fg);
  border-left-color: var(--cp-accent); }
.admonition-warning, .admonition-caution, .admonition-danger {
  background: var(--lesson-caution-bg); color: var(--lesson-caution-fg);
  border-left-color: var(--cp-danger); }
.admonition a, blockquote a { color: inherit; }
.admonition-success { background: var(--lesson-code-bg); color: var(--lesson-code-fg);
  border-left-color: var(--cp-success); }
.admonition > :last-child, blockquote > :last-child { margin-bottom: 0; }
.source, .reference { color: var(--cp-text); font-size: .9em; }
.paging { display: flex; flex-wrap: wrap; gap: 1rem; margin-top: 2rem;
  border-top: 1px solid var(--cp-border); padding-top: 1rem; }
.task-marker { color: var(--cp-text-muted); margin-right: .5rem; }
.diagram { margin: 1.5rem 0; }
.diagram-scroll { overflow: auto; border: 1px solid var(--cp-border);
  border-radius: .625rem; padding: 1rem; background: var(--cp-surface); }
.diagram svg { display: block; width: 100%; height: auto; min-width: 48rem; }
.diagram text { fill: var(--cp-text); font: 16px "Segoe UI", Aptos, Calibri, sans-serif; }
.diagram .node rect, .diagram .node polygon, .diagram .node circle,
.diagram .node ellipse, .diagram .cluster rect { fill: var(--cp-surface-soft);
  stroke: var(--cp-border-strong); stroke-width: 1.5px; }
.diagram .flowchart-link { fill: none; stroke: var(--cp-text-muted); stroke-width: 1.5px; }
.diagram marker path { fill: var(--cp-text-muted); stroke: var(--cp-text-muted); }
.diagram .labelBkg, .diagram .edgeLabel rect { fill: var(--cp-surface); }
.diagram figcaption { color: var(--cp-text-muted); margin-top: .5rem; }
.diagram details { margin-top: .75rem; }
.diagram summary { cursor: pointer; }
.course-reference { margin: 1.5rem 0; padding: 1rem; border: 1px solid var(--cp-border);
  border-radius: .625rem; background: var(--cp-surface-soft); }
.course-reference > summary { cursor: pointer; font-weight: 600; }
@media (max-width: 54rem) {
  .layout { display: block; } .course-menu { border-right: 0; }
  article { padding: 1rem; } main, header, footer { padding: 1rem; }
}
@media print {
  .course-menu, .skip, .paging { display: none; } .layout { display: block; }
  .diagram svg { min-width: 0; } .diagram-scroll { overflow: visible; }
  article { break-before: page; border: 0; } pre { white-space: pre-wrap; }
}
"""


def page_id(filename: str) -> str:
    stem = Path(filename).stem
    return STABLE_LESSON_IDS.get(stem, stem)


def page_file(filename: str) -> str:
    return Path(filename).stem + ".html"


def slug(text: str) -> str:
    """GitHub-style heading fragment for this course's simple Markdown."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


class Renderer:
    """Escaped, dependency-free course Markdown subset, never a raw HTML engine.

    Supports fenced code, inline code/emphasis/links, headings, lists, tables,
    blockquotes and MkDocs !!! admonitions. Images become explicit links or
    source references; they never fetch remote assets. Unsupported raw HTML is
    displayed literally. Repository-relative non-course targets remain readable
    source references, since they are deliberately not copied into the package.
    """

    def __init__(self) -> None:
        self.issues: list[dict[str, str]] = []
        self.anchors: dict[str, set[str]] = {}
        self.headings: dict[str, dict[str, int]] = {}
        self.diagrams: dict[str, str] = {}
        self.diagram_source: Path | None = None
        self.diagram_count: dict[str, int] = {}

    def issue(self, source: str, target: str, reason: str) -> None:
        item = {"source": source, "target": target, "reason": reason}
        if item not in self.issues:
            self.issues.append(item)

    def link(self, label: str, target: str, source: str) -> str:
        target = html.unescape(target.strip())
        parsed = urlsplit(target)
        if parsed.scheme in ("https", "http") and parsed.netloc:
            return f'<a href="{html.escape(target, quote=True)}" rel="noreferrer">{label}</a>'
        if not parsed.scheme and not parsed.netloc:
            path = unquote(parsed.path)
            name = Path(path).name if path else source
            # Only same-directory course paths can become packaged lesson links.
            if name in self.anchors and path in ("", name, "./" + name) and not parsed.query:
                fragment = unquote(parsed.fragment)
                if not fragment or fragment in self.anchors[name]:
                    dest = "" if name == source and fragment else page_file(name)
                    if fragment:
                        dest += "#" + page_id(name) + "--" + fragment
                    return f'<a href="{html.escape(dest, quote=True)}">{label}</a>'
                self.issue(source, target, "missing-course-anchor")
            elif re.match(r"^\d{2}_.+\.md$", name):
                self.issue(source, target, "missing-course-page")
            else:
                self.issue(source, target, "source-reference-not-bundled")
        else:
            self.issue(source, target, "unsupported-link-scheme")
        return f'<span class="reference">{label} (source reference: <code>{html.escape(target)}</code>)</span>'

    def inline(self, text: str, source: str) -> str:
        # Tokenize before escaping so code and link labels cannot inject markup.
        tokens = re.compile(r"(`+)(.+?)\1|!?\[([^\]\n]+)\]\(([^)\s]+)(?: \"[^\"]*\")?\)")
        marker = "\x00"
        while marker in text:
            marker += "\x00"
        result, protected, offset = [], [], 0
        for match in tokens.finditer(text):
            result.append(html.escape(text[offset:match.start()]))
            if match.group(1):
                protected.append("<code>" + html.escape(match.group(2)) + "</code>")
            else:
                label = self.inline(match.group(3), source)
                protected.append(self.link(label, match.group(4), source))
            result.append(f"{marker}{len(protected) - 1}{marker}")
            offset = match.end()
        result.append(html.escape(text[offset:]))
        emphasized = self.emphasis("".join(result))
        return re.sub(
            re.escape(marker) + r"(\d+)" + re.escape(marker),
            lambda match: protected[int(match.group(1))],
            emphasized,
        )

    @staticmethod
    def emphasis(text: str) -> str:
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        return re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", text)

    @staticmethod
    def cells(line: str) -> list[str]:
        # Preserve escaped pipes and pipes within inline code.
        cells, current, fence, i = [], [], 0, 0
        line = line.strip().strip("|")
        while i < len(line):
            if line[i:i + 2] == r"\|":
                current.append("|")
                i += 2
                continue
            if line[i] == "`":
                j = i
                while j < len(line) and line[j] == "`":
                    j += 1
                count = j - i
                fence = 0 if count == fence else (count if not fence else fence)
                current.append(line[i:j])
                i = j
                continue
            if line[i] == "|" and not fence:
                cells.append("".join(current).strip())
                current = []
            else:
                current.append(line[i])
            i += 1
        return cells + ["".join(current).strip()]

    def render(self, text: str, source: str) -> str:
        lines, out, i = text.splitlines(), [], 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            fence = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
            heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
            admonition = re.match(r'^(\s*)!!!\s+(\w+)(?:\s+"([^"]*)")?\s*$', line)
            listing = re.match(r"^(\s*)([-+*]|\d+[.)])\s+(.+)$", line)
            details = re.match(r"^::: details (.+)$", line)
            if details:
                body = []
                i += 1
                while i < len(lines) and lines[i] != ":::":
                    body.append(lines[i])
                    i += 1
                if i == len(lines):
                    raise ValueError(f"{source}: unclosed details block")
                out.append('<details class="course-reference"><summary>' +
                           html.escape(details.group(1)) + "</summary>" +
                           self.render("\n".join(body), source) + "</details>")
            elif fence:
                marker, info = fence.groups()
                code = []
                i += 1
                while i < len(lines) and not re.fullmatch(
                    r"\s*" + re.escape(marker[0]) + "{" + str(len(marker)) + r",}\s*", lines[i]
                ):
                    code.append(lines[i])
                    i += 1
                if i == len(lines):
                    raise ValueError(f"{source}: unclosed code fence")
                language = re.sub(r"[^\w+-]", "", info.strip().split()[0]) if info.strip() else ""
                body = "\n".join(code)
                if language == "mermaid":
                    key = sha256(body.encode())
                    self.diagrams[key] = body
                    if self.diagram_source is not None:
                        number = self.diagram_count.get(source, 0) + 1
                        self.diagram_count[source] = number
                        prefix = f"{page_id(source)}-diagram-{number}"
                        svg = diagram_svg(self.diagram_source, key, prefix)
                        out.append(
                            '<figure class="diagram"><div class="diagram-scroll" role="region" '
                            f'aria-label="Scrollable diagram {number}" tabindex="0">{svg}</div>'
                            f'<figcaption>Diagram {number}. Scroll horizontally for detail.</figcaption>'
                            '<details><summary>Diagram source</summary><pre><code class="language-mermaid">' +
                            html.escape(body) + "</code></pre></details></figure>"
                        )
                else:
                    out.append(f'<pre><code class="language-{language}">' +
                               html.escape(body) + "</code></pre>")
            elif heading:
                level, title = heading.groups()
                key = slug(title)
                counts = self.headings.setdefault(source, {})
                occurrence = counts.get(key, 0)
                counts[key] = occurrence + 1
                fragment = key + (f"-{occurrence}" if occurrence else "")
                self.anchors.setdefault(source, set()).add(fragment)
                depth = min(len(level) + 1, 6)
                out.append(f'<h{depth} id="{page_id(source)}--{fragment}">' +
                           self.inline(title, source) + f"</h{depth}>")
            elif admonition:
                indent, kind, title = admonition.groups()
                prefix = " " * (len(indent) + 4)
                body = []
                i += 1
                while i < len(lines):
                    if lines[i].startswith(prefix):
                        body.append(lines[i][len(prefix):])
                    elif not lines[i].strip() and i + 1 < len(lines) and lines[i + 1].startswith(prefix):
                        body.append("")
                    else:
                        break
                    i += 1
                out.append(f'<aside class="admonition admonition-{kind.lower()}"><strong>' +
                           html.escape(title or kind.capitalize()) + "</strong>" +
                           self.render("\n".join(body), source) + "</aside>")
                continue
            elif line.lstrip().startswith(">"):
                body = []
                while i < len(lines) and lines[i].lstrip().startswith(">"):
                    body.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                out.append("<blockquote>" + self.render("\n".join(body), source) + "</blockquote>")
                continue
            elif i + 1 < len(lines) and "|" in line and re.fullmatch(
                r"\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*", lines[i + 1]
            ):
                header = self.cells(line)
                out.append('<div class="table-wrap" role="region" aria-label="Course table" tabindex="0"><table><thead><tr>')
                out.extend("<th scope=\"col\">" + self.inline(cell, source) + "</th>" for cell in header)
                out.append("</tr></thead><tbody>")
                i += 2
                while i < len(lines) and "|" in lines[i] and lines[i].strip():
                    cells = self.cells(lines[i])
                    if len(cells) != len(header):
                        raise ValueError(f"{source}: table row has {len(cells)} cells; expected {len(header)}")
                    out.append("<tr>" + "".join("<td>" + self.inline(cell, source) + "</td>" for cell in cells) + "</tr>")
                    i += 1
                out.append("</tbody></table></div>")
                continue
            elif listing:
                # Recursively render indented continuation blocks and nested lists.
                base = len(listing.group(1))
                ordered = listing.group(2)[0].isdigit()
                tag = "ol" if ordered else "ul"
                first_number = int(re.match(r"\d+", listing.group(2)).group()) if ordered else None
                start = f' start="{first_number}"' if ordered else ""
                out.append(f"<{tag}{start}>")
                while i < len(lines):
                    item = re.match(r"^(\s*)([-+*]|\d+[.)])\s+(.+)$", lines[i])
                    if not item or len(item.group(1)) != base or item.group(2)[0].isdigit() != ordered:
                        break
                    body = [item.group(3)]
                    task = re.match(r"^\[([ xX])\]\s+(.+)$", body[0])
                    marker = ""
                    if task:
                        checked = task.group(1).lower() == "x"
                        marker = ('<span class="task-marker" role="img" aria-label="' +
                                  ("Completed" if checked else "Not completed") + '">' +
                                  ("☑" if checked else "☐") + "</span>")
                        body[0] = task.group(2)
                    indent = item.start(3)
                    i += 1
                    while i < len(lines):
                        if lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) > base:
                            body.append(lines[i][min(indent, len(lines[i]) - len(lines[i].lstrip())):])
                        elif not lines[i].strip() and i + 1 < len(lines) and (
                            len(lines[i + 1]) - len(lines[i + 1].lstrip()) > base
                        ):
                            body.append("")
                        else:
                            break
                        i += 1
                    content = self.render("\n".join(body), source)
                    if marker:
                        content = content.replace("<p>", "<p>" + marker, 1)
                    out.append("<li>" + content + "</li>")
                out.append(f"</{tag}>")
                continue
            elif re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", line):
                out.append("<hr>")
            else:
                paragraph = [line]
                i += 1
                while i < len(lines) and lines[i].strip() and not re.match(
                    r"^\s*(?:#{1,6}\s|`{3,}|~{3,}|!!!\s|::: details |>|[-+*]\s|\d+[.)]\s)", lines[i]
                ):
                    if i + 1 < len(lines) and "|" in lines[i] and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
                        break
                    paragraph.append(lines[i])
                    i += 1
                out.append("<p>" + self.inline("\n".join(paragraph), source) + "</p>")
                continue
            i += 1
        return "\n".join(out)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def diagram_toolchain() -> dict:
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    return {
        "renderer": "@mermaid-js/mermaid-cli",
        "version": package["devDependencies"]["@mermaid-js/mermaid-cli"],
        "lock_sha256": sha256((ROOT / "package-lock.json").read_bytes()),
        "config": MERMAID_CONFIG,
    }


def diagram_svg(source: Path, key: str, prefix: str) -> str:
    directory = source / "diagrams"
    try:
        receipt = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        raw = (directory / f"{key}.svg").read_bytes()
        if receipt["toolchain"] != diagram_toolchain() or receipt["diagrams"][key] != sha256(raw):
            raise ValueError("stale render receipt")
    except (OSError, KeyError, ValueError) as error:
        raise ValueError("Missing or stale Mermaid graphic; run npm run build:guidance") from error
    if re.search(rb"<!DOCTYPE|<!ENTITY", raw, re.I):
        raise ValueError("Unsupported SVG document declarations")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError("Invalid rendered diagram SVG") from error
    namespace = "{http://www.w3.org/2000/svg}"
    allowed = {"svg", "g", "defs", "marker", "path", "rect", "circle", "ellipse",
               "polygon", "polyline", "line", "text", "tspan", "title", "desc", "clipPath"}
    for parent in root.iter():
        for child in list(parent):
            if child.tag in {namespace + name for name in ("style", "filter", "linearGradient")}:
                parent.remove(child)
    ids = {element.attrib["id"]: prefix + "-" + element.attrib["id"]
           for element in root.iter() if "id" in element.attrib}
    for element in root.iter():
        if element.tag not in {namespace + name for name in allowed}:
            raise ValueError("Unsupported element in rendered diagram")
        for attribute, value in list(element.attrib.items()):
            if attribute.lower().startswith("on") or attribute.endswith("href"):
                raise ValueError("Active content in rendered diagram")
            if attribute in ("style", "fill", "stroke", "color", "filter"):
                del element.attrib[attribute]
                continue
            if attribute == "id":
                element.set(attribute, ids[value])
            elif attribute in ("aria-labelledby", "aria-describedby"):
                element.set(attribute, " ".join(ids.get(item, item) for item in value.split()))
            elif "url(" in value:
                match = re.fullmatch(r"url\(#([^)]+)\)", value)
                if not match or match[1] not in ids:
                    raise ValueError("External reference in rendered diagram")
                element.set(attribute, "url(#" + ids[match[1]] + ")")
    root.set("role", "img")
    root.set("aria-label", "Flowchart; text equivalent in Diagram source below")
    if root.tag != namespace + "svg":
        raise ValueError("Rendered diagram must have an SVG root")
    viewbox = root.get("viewBox", "").split()
    if len(viewbox) != 4 or not 0 < float(viewbox[2]) < 100000:
        raise ValueError("Rendered diagram must have a valid viewBox")
    root.set("style", f"min-width: {float(viewbox[2]):g}px")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="unicode")


def render_diagrams(source: Path) -> None:
    collector = Renderer()
    for name, _, _ in PAGES:
        collector.render((source / name).read_text(encoding="utf-8-sig"), name)
    toolchain = diagram_toolchain()
    installed = ROOT / "node_modules" / "@mermaid-js" / "mermaid-cli"
    if not installed.is_dir():
        raise ValueError("Install the pinned renderer first: npm install")
    if json.loads((installed / "package.json").read_text(encoding="utf-8"))["version"] != toolchain["version"]:
        raise ValueError("Installed Mermaid renderer differs from package.json; run npm install")
    node = shutil.which("node")
    if not node:
        raise ValueError("Node.js is required to render diagrams")
    artifacts = {}
    with tempfile.TemporaryDirectory(prefix="omop-diagrams-") as work:
        work = Path(work)
        for key, text in collector.diagrams.items():
            (work / "input.mmd").write_text(text, encoding="utf-8")
            config = {**MERMAID_CONFIG, "deterministicIDSeed": key}
            (work / "config.json").write_text(json.dumps(config), encoding="utf-8")
            subprocess.run(
                [node, str(installed / "src" / "cli.js"), "-i", str(work / "input.mmd"),
                 "-o", str(work / "output.svg"), "-c", str(work / "config.json")],
                check=True, timeout=120,
            )
            artifacts[f"{key}.svg"] = (work / "output.svg").read_bytes()
    directory = source / "diagrams"
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in artifacts.items():
        (directory / name).write_bytes(data)
    receipt = {"toolchain": toolchain,
               "diagrams": {Path(name).stem: sha256(data) for name, data in sorted(artifacts.items())}}
    (directory / "manifest.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def build(source: Path) -> dict[str, bytes]:
    sources = {name: (source / name).read_bytes() for name, _, _ in PAGES}
    texts = {name: data.decode("utf-8-sig").replace("\r\n", "\n") for name, data in sources.items()}
    # First pass collects actual heading fragments (including duplicates/nesting).
    renderer = Renderer()
    renderer.anchors = {name: set() for name in sources}
    for name in sources:
        renderer.render(texts[name], name)
    renderer.headings.clear()
    renderer.issues.clear()
    renderer.diagram_source = source
    rendered = {name: renderer.render(texts[name], name) for name in sources}
    nav, section = [], None
    for name, group, label in PAGES:
        if group != section:
            if section:
                nav.append("</ul>")
            nav.append("<h2>" + html.escape(group) + "</h2><ul>")
            section = group
        nav.append(f'<li><a href="{page_file(name)}">{html.escape(label)}</a></li>')
    nav.append("</ul>")
    documents = {}
    for n, (name, group, label) in enumerate(PAGES):
        paging = []
        if n:
            previous, _, previous_label = PAGES[n - 1]
            paging.append(f'<a rel="prev" href="{page_file(previous)}">Previous: {html.escape(previous_label)}</a>')
        if n + 1 < len(PAGES):
            following, _, following_label = PAGES[n + 1]
            paging.append(f'<a rel="next" href="{page_file(following)}">Next: {html.escape(following_label)}</a>')
        paging.append('<a href="index.html">Course index</a>')
        article = (
            f'<article id="{page_id(name)}" aria-label="{html.escape(label)}">\n'
            f'<p class="source">{html.escape(group)} · Source: <code>{name}</code></p>\n' +
            rendered[name] + '\n<nav class="paging" aria-label="Previous and next pages">' +
            " ".join(paging) + "</nav></article>"
        )
        documents[page_file(name)] = document(label, "\n".join(nav), article)
    overview = (
        '<section aria-labelledby="course-overview"><h2 id="course-overview">Choose a lesson</h2>'
        '<p>Each lesson is a separate document. Use the course navigation in order with '
        'your facilitator; reference pages remain available throughout.</p>'
        '<p>This static package is for unrestricted local review. The deployed learning hub '
        'uses Fabric item access and SQL lesson releases; this directory enforces neither. Do not expose '
        'this directory as a participant site expecting hidden links to protect lessons.</p></section>'
    )
    documents["index.html"] = document("Course index", "\n".join(nav), overview)
    manifest = {
        "format": "omop-independent-guidance-review-v2",
        "status": "local-review-only-not-published",
        "artifact": "index.html",
        "artifact_sha256": sha256(documents["index.html"]),
        "artifacts": {name: sha256(data) for name, data in sorted(documents.items())},
        "generator_sha256": sha256(Path(__file__).read_bytes()),
        "pages": [
            {"source": name, "section": section, "label": label,
             "file": page_file(name), "anchor": page_id(name),
             "source_sha256": sha256(sources[name]),
             "artifact_sha256": sha256(documents[page_file(name)])}
            for name, section, label in PAGES
        ],
        "references": sorted(renderer.issues, key=lambda x: (x["source"], x["target"], x["reason"])),
        "hosting_url": None,
        "workspace_binding": None,
        "access_control": "not-implemented-static-review-only",
        "diagrams": {key: sha256((source / "diagrams" / f"{key}.svg").read_bytes())
                     for key in sorted(renderer.diagrams)},
        "note": "Local provenance receipt; not a Fabric definition, access policy, or deployment manifest.",
    }
    return {
        **documents,
        "manifest.json": (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    }


def document(title: str, navigation: str, content: str) -> bytes:
    script_hashes = " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'"
        for script in (THEME_SCRIPT, MENU_SCRIPT)
    )
    csp = ("default-src 'none'; script-src " + script_hashes + "; style-src 'unsafe-inline'; "
           "connect-src 'none'; img-src 'none'; object-src 'none'; frame-src 'none'; "
           "base-uri 'none'; form-action 'none'")
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="referrer" content="no-referrer">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{html.escape(csp, quote=True)}">\n'
        f'<title>{html.escape(title)} · OMOP learning · Review build</title>\n'
        f"<script>{THEME_SCRIPT}</script>\n<style>{CSS}</style></head>\n"
        '<body><a class="skip" href="#main">Skip to learning content</a>\n'
        '<header><h1>OMOP progressive learning hub</h1>'
        '<p>Orient → explore → prepare analytical tables → chart → converse → hack.</p>'
        '<p class="status"><strong>Local review build · Not published to Fabric.</strong> '
        'All pages are accessible in this static review package. Role/release enforcement is not implemented. '
        'Workspace items and licensed services are not bundled.</p></header>\n'
        '<div class="layout"><details class="course-menu" id="course-menu" open>'
        '<summary>Course menu <span class="menu-action menu-expand">— Expand</span>'
        '<span class="menu-action menu-collapse">— Collapse</span></summary>'
        '<nav class="course-nav" id="course-navigation" aria-label="Course navigation">' +
        navigation + f'</nav></details><script>{MENU_SCRIPT}</script><main id="main">\n' + content +
        '</main></div><footer>Authoritative sources: numbered Markdown pages in '
        '<code>hackathon_guidance</code>. Rebuild after edits; use the manifest to verify provenance. '
        'No telemetry, external runtime resources, data connection, or publication is included. '
        'External links open only when you choose them.</footer></body></html>\n'
    ).encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "hackathon_guidance")
    parser.add_argument("--output", type=Path, default=ROOT / "hackathon_guidance" / "app")
    parser.add_argument("--check", action="store_true", help="Compare expected bytes; never write files.")
    parser.add_argument("--strict-links", action="store_true", help="Fail missing course pages/fragments or unsafe links.")
    parser.add_argument("--render-diagrams", action="store_true", help="Render Mermaid locally using the pinned npm tool.")
    args = parser.parse_args(argv)
    if args.check and args.render_diagrams:
        parser.error("--check cannot render or write diagrams")
    try:
        if args.render_diagrams:
            render_diagrams(args.source)
        artifacts = build(args.source)
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as error:
        print(f"Guidance build failed: {error}", file=sys.stderr)
        return 1
    manifest = json.loads(artifacts["manifest.json"])
    issues = [ref for ref in manifest["references"] if ref["reason"] != "source-reference-not-bundled"]
    if args.strict_links and issues:
        print("Resolve course/unsafe links before publication review:", file=sys.stderr)
        for ref in issues:
            print(f"  {ref['source']}: {ref['target']} ({ref['reason']})", file=sys.stderr)
        return 1
    unexpected = sorted(
        path.name for path in args.output.glob("*.html")
        if re.fullmatch(r"\d{2}_.+\.html", path.name) and path.name not in artifacts
    )
    if unexpected:
        print("Obsolete lesson files require explicit cleanup: " + ", ".join(unexpected), file=sys.stderr)
        return 1
    if args.check:
        stale = [name for name, data in artifacts.items()
                 if not (args.output / name).is_file() or (args.output / name).read_bytes() != data]
        if stale:
            print("Missing or stale guidance artifacts: " + ", ".join(stale), file=sys.stderr)
            return 1
        print("Guidance hub and provenance manifest are current.")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, data in artifacts.items():
            (args.output / name).write_bytes(data)
        print(f"Built {len(PAGES)} independent lessons and index into {args.output}")
    print(f"Review references: {len(manifest['references'])}; unresolved course/unsafe links: {len(issues)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
