"""Build the participant guidance as a Jekyll site using the hacker theme.

Usage: python organizer/tools/build_site.py [output_dir]

Writes hackathon_guidance/NN_*.md with front matter plus an index page into
output_dir. The GitHub Pages Jekyll build applies the theme configured by the
workflow (_config.yml and _includes/ at the site root). README.md is not
published because it links to organizer-only material.
"""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "hackathon_guidance"
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "site"

PAGE_PATTERN = re.compile(r"^\d{2}_.+\.md$")
LINK_PATTERN = re.compile(r"\]\((\d{2}_[^)#\s]+)\.md(#[^)]*)?\)")
ADMONITION = re.compile(r'^!!! (\w+)(?: "([^"]*)")?\s*$')


def title_of(text, fallback):
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else fallback


def convert_admonitions(text):
    """Turn MkDocs-style admonitions into plain blockquotes."""
    out, in_block = [], False
    for line in text.splitlines():
        match = ADMONITION.match(line)
        if match:
            label = match.group(2) or match.group(1).capitalize()
            out.append(f"> **{label}**")
            out.append(">")
            in_block = True
        elif in_block and line.startswith("    "):
            out.append("> " + line[4:])
        else:
            in_block = False
            out.append(line)
    return "\n".join(out) + "\n"


def render(text):
    text = convert_admonitions(text)
    return LINK_PATTERN.sub(lambda m: f"]({m.group(1)}.html{m.group(2) or ''})", text)


def front_matter(title):
    safe = title.replace('"', "'")
    return f'---\nlayout: default\ntitle: "{safe}"\n---\n\n'


def main():
    pages = sorted(p for p in SOURCE.glob("*.md") if PAGE_PATTERN.match(p.name))
    if not pages:
        sys.exit(f"No numbered pages found in {SOURCE}")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for stale in OUTPUT.glob("*.md"):
        stale.unlink()

    index_lines = ["# Workshop Instructions", ""]
    for page in pages:
        text = page.read_text(encoding="utf-8")
        title = title_of(text, page.stem)
        (OUTPUT / page.name).write_text(front_matter(title) + render(text), encoding="utf-8")
        index_lines.append(f"1. [{title}]({page.stem}.html)")

    (OUTPUT / "index.md").write_text(
        front_matter("Workshop Instructions") + "\n".join(index_lines) + "\n", encoding="utf-8"
    )
    print(f"Built {len(pages)} pages into {OUTPUT}")


if __name__ == "__main__":
    main()
