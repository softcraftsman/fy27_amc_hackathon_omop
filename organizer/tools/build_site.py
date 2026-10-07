"""Build the participant guidance into a minimal, unindexed static site.

Usage: python organizer/tools/build_site.py [output_dir]

Converts hackathon_guidance/NN_*.md to HTML. README.md is not published
because it links to organizer-only material.
"""
import html
import re
import sys
from pathlib import Path

import markdown

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "hackathon_guidance"
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "site"

PAGE_PATTERN = re.compile(r"^\d{2}_.+\.md$")
LINK_PATTERN = re.compile(r'href="(\d{2}_[^"#]+)\.md(#[^"]*)?"')

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<title>{title}</title>
<style>
body {{ font: 16px/1.6 system-ui, sans-serif; max-width: 52rem; margin: 2rem auto; padding: 0 1rem; color: #1b1b1b; }}
h1, h2, h3 {{ line-height: 1.25; }}
table {{ border-collapse: collapse; margin: 1rem 0; }}
th, td {{ border: 1px solid #c8c8c8; padding: .4rem .7rem; text-align: left; vertical-align: top; }}
th {{ background: #f3f3f3; }}
code {{ background: #f3f3f3; padding: .1rem .3rem; border-radius: 3px; }}
pre {{ background: #f3f3f3; padding: 1rem; overflow-x: auto; border-radius: 4px; }}
pre code {{ padding: 0; background: none; }}
blockquote {{ margin-left: 0; padding-left: 1rem; border-left: 4px solid #c8c8c8; color: #444; }}
.admonition {{ border-left: 4px solid #0078d4; background: #eef6fc; padding: .5rem 1rem; margin: 1rem 0; }}
.admonition-title {{ font-weight: 600; margin: 0 0 .25rem; }}
nav {{ margin-bottom: 1.5rem; }}
</style>
</head>
<body>
<nav><a href="index.html">All pages</a></nav>
{body}
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs";
document.querySelectorAll("pre > code.language-mermaid").forEach((code) => {{
  const div = document.createElement("div");
  div.className = "mermaid";
  div.textContent = code.textContent;
  code.parentElement.replaceWith(div);
}});
mermaid.initialize({{ startOnLoad: true }});
</script>
</body>
</html>
"""


def title_of(text, fallback):
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else fallback


def render(text):
    body = markdown.markdown(
        text, extensions=["fenced_code", "tables", "admonition", "sane_lists"]
    )
    return LINK_PATTERN.sub(lambda m: f'href="{m.group(1)}.html{m.group(2) or ""}"', body)


def main():
    pages = sorted(p for p in SOURCE.glob("*.md") if PAGE_PATTERN.match(p.name))
    if not pages:
        sys.exit(f"No numbered pages found in {SOURCE}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for stale in OUTPUT.glob("*.html"):
        stale.unlink()

    index_items = []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        title = title_of(text, page.stem)
        (OUTPUT / f"{page.stem}.html").write_text(
            TEMPLATE.format(title=html.escape(title), body=render(text)),
            encoding="utf-8",
        )
        index_items.append(f'<li><a href="{page.stem}.html">{html.escape(title)}</a></li>')

    index_body = "<h1>Workshop Instructions</h1>\n<ol>\n" + "\n".join(index_items) + "\n</ol>"
    (OUTPUT / "index.html").write_text(
        TEMPLATE.format(title="Workshop Instructions", body=index_body), encoding="utf-8"
    )
    (OUTPUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    print(f"Built {len(pages)} pages into {OUTPUT}")


if __name__ == "__main__":
    main()
