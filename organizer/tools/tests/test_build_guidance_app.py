"""Local, dependency-free packaging tests. No Fabric calls or repository writes."""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

TOOL = Path(__file__).resolve().parents[1] / "build_guidance_app.py"
SPEC = importlib.util.spec_from_file_location("build_guidance_app", TOOL)
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)


class Inspector(HTMLParser):
    def __init__(self, document):
        super().__init__()
        self.ids = []
        self.links = []
        self.elements = []
        self.feed(document)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a":
            self.links.append(attrs["href"])


class GuidanceAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.output = self.root / "out"
        self.source.mkdir()
        for i, (name, _, _) in enumerate(app.PAGES):
            following = app.PAGES[i + 1][0] if i + 1 < len(app.PAGES) else app.PAGES[0][0]
            (self.source / name).write_text(
                f"# Lesson {i + 1}\n\n## Checkpoint\n\n[Next]({following}#checkpoint)\n",
                encoding="utf-8",
            )

    def write(self, text):
        (self.source / app.PAGES[0][0]).write_text(text, encoding="utf-8")

    def lesson(self, artifacts=None):
        artifacts = artifacts if artifacts is not None else app.build(self.source)
        return artifacts[app.page_file(app.PAGES[0][0])].decode()

    def assert_packaged_links(self, artifacts):
        documents = {name: Inspector(data.decode()) for name, data in artifacts.items()
                     if name.endswith(".html")}
        for name, parsed in documents.items():
            self.assertEqual(len(parsed.ids), len(set(parsed.ids)), name)
            for link in parsed.links:
                target = urlsplit(link)
                if target.scheme:
                    continue
                destination = target.path or name
                self.assertIn(destination, documents, (name, link))
                if target.fragment:
                    self.assertIn(target.fragment, documents[destination].ids, (name, link))

    def test_exact_navigation_and_prev_next_and_valid_fragments(self):
        expected = [
            "01_intro.md", "02_environment_check.md", "03_lab1_omop_notebook.md",
            "04_lab2_omop_analytical_tables.md", "05_lab3_omop_notebook_charts.md",
            "06_lab4_omop_data_agent.md", "07_open_hack_kickoff.md",
            "08_open_hack_challenges.md", "09_architecture.md", "10_foundry_stretch.md",
            "11_omop_data_reference.md", "12_cms_reference.md",
        ]
        artifacts = app.build(self.source)
        document = artifacts["index.html"].decode()
        manifest = json.loads(artifacts["manifest.json"])
        self.assertEqual(expected, [page["source"] for page in manifest["pages"]])
        nav = document.split('aria-label="Course navigation">', 1)[1].split("</nav>", 1)[0]
        self.assertEqual([app.page_file(name) for name in expected], Inspector(nav).links)
        parsed = Inspector(document)
        self.assertEqual(len(parsed.ids), len(set(parsed.ids)))
        self.assertTrue(all(link[1:] in parsed.ids for link in parsed.links if link.startswith("#")))
        self.assertEqual(0, document.count("<article"))
        lessons = [artifacts[app.page_file(name)].decode() for name in expected]
        self.assertEqual(11, sum(page.count('rel="prev"') for page in lessons))
        self.assertEqual(11, sum(page.count('rel="next"') for page in lessons))
        self.assert_packaged_links(artifacts)
        self.assertEqual([], manifest["references"])
        self.assertIn('href="#main"', document)
        self.assertIn('lang="en"', document)

    def test_renamed_lesson_files_preserve_release_ids_and_fragments(self):
        self.write(
            "# Introduction\n\n"
            "[Tables](04_lab2_omop_analytical_tables.md#checkpoint)\n\n"
            "[Charts](05_lab3_omop_notebook_charts.md#checkpoint)\n"
        )
        artifacts = app.build(self.source)
        introduction = self.lesson(artifacts)
        for filename, lesson_id in (
            ("04_lab2_omop_analytical_tables", "04_lab2_omop_semantic_model"),
            ("05_lab3_omop_notebook_charts", "05_lab3_omop_report"),
        ):
            with self.subTest(filename=filename):
                self.assertNotIn(lesson_id + ".html", artifacts)
                self.assertIn(
                    f'href="{filename}.html#{lesson_id}--checkpoint"', introduction,
                )
                self.assertIn(
                    f'id="{lesson_id}--checkpoint"',
                    artifacts[filename + ".html"].decode(),
                )
        self.assert_packaged_links(artifacts)

    def test_emphasis_spans_code_links_and_soft_line_breaks(self):
        renderer = app.Renderer()
        source = app.PAGES[0][0]
        rendered = renderer.inline(
            "**Read `cdm.person` and [help](https://example.com).\n"
            "Keep checks.** Code: `**literal** <unsafe>`. *Use `SQL`.*",
            source,
        )
        self.assertIn("<strong>Read <code>cdm.person</code> and <a ", rendered)
        self.assertIn("Keep checks.</strong>", rendered)
        self.assertIn("<code>**literal** &lt;unsafe&gt;</code>", rendered)
        self.assertIn("<em>Use <code>SQL</code>.</em>", rendered)
        self.assertNotIn("\x00", rendered)

    def test_escaped_code_html_tables_admonitions_and_nested_lists(self):
        self.write("""# <Unsafe title>

## Checkpoint

<script>alert("not executable")</script>

Inline `<img src=x onerror=alert(1)>` and **strong** and *emphasis*.

```python
if n < 4 and x > 2:
    print("</script>&")
```

| Value | Meaning |
|---|---|
| `a|b` | X \\| Y |

!!! warning "Review first"
    Do **not** publish.

    ```sql
    SELECT '<x>';
    ```

1. First
   - Nested
2. Second

> Quoted **instruction**.
""")
        document = self.lesson()
        self.assertIn('&lt;script&gt;alert(&quot;not executable&quot;)&lt;/script&gt;', document)
        self.assertIn('<code>&lt;img src=x onerror=alert(1)&gt;</code>', document)
        self.assertIn('print(&quot;&lt;/script&gt;&amp;&quot;)', document)
        self.assertIn('<td><code>a|b</code></td>', document)
        self.assertIn('<td>X | Y</td>', document)
        self.assertIn('<aside class="admonition admonition-warning"><strong>Review first</strong>', document)
        self.assertIn('<strong>not</strong>', document)
        self.assertIn('<ul>', document)
        self.assertIn('<blockquote>', document)
        self.assertEqual(2, document.count("<script>"))
        self.assertNotIn("<img", document)

    def test_determinism_manifest_and_no_physical_binding(self):
        first = app.build(self.source)
        self.assertEqual(first, app.build(self.source))
        manifest = json.loads(first["manifest.json"])
        self.assertEqual(hashlib.sha256(first["index.html"]).hexdigest(), manifest["artifact_sha256"])
        self.assertEqual({name: hashlib.sha256(data).hexdigest() for name, data in first.items()
                          if name.endswith(".html")}, manifest["artifacts"])
        for page in manifest["pages"]:
            self.assertEqual(manifest["artifacts"][page["file"]], page["artifact_sha256"])
        self.assertIsNone(manifest["hosting_url"])
        self.assertIsNone(manifest["workspace_binding"])
        self.assertNotIn(str(self.root), first["manifest.json"].decode())
        self.assertEqual("local-review-only-not-published", manifest["status"])
        self.assertNotIn("generated_at", manifest)

    def test_copilot_callouts_preserve_nested_prompts_and_resource_links(self):
        self.write("""# Lesson 1

[Learning resources and help](#learning-resources)

## Checkpoint

1. Open Copilot.
2. Ask:

    !!! copilot "Notebook Copilot: inspect <tables>"
        Explain `cdm.person` without displaying patient rows.

!!! info "Information"
    One person can have many visits.

!!! caution "Caution"
    Do not write to the source.

## Learning resources

[Learn](https://learn.microsoft.com/en-us/fabric/)
""")
        artifacts = app.build(self.source)
        document = self.lesson(artifacts)
        self.assertIn('href="#01_intro--learning-resources"', document)
        self.assertIn(
            '<aside class="admonition admonition-copilot"><strong>'
            'Notebook Copilot: inspect &lt;tables&gt;</strong>', document,
        )
        self.assertIn("<code>cdm.person</code>", document)
        self.assertIsNotNone(re.search(
            r'<li><p>Ask:</p>\s*<aside class="admonition admonition-copilot">.*?</aside></li>',
            document, re.S,
        ))
        self.assertIn('class="admonition admonition-info"', document)
        self.assertIn('class="admonition admonition-caution"', document)
        self.assert_packaged_links(artifacts)

    def test_reference_details_are_closed_escaped_and_preserve_links_and_code(self):
        self.write("""# Lesson 1

Core activity.

::: details Reference <not executable>
## Checkpoint

```python
print("<safe>")
```

[Next](02_environment_check.md#checkpoint)
:::

Core checkpoint.
""")
        artifacts = app.build(self.source)
        document = self.lesson(artifacts)
        self.assertIn('<details class="course-reference"><summary>Reference &lt;not executable&gt;</summary>', document)
        self.assertIn('print(&quot;&lt;safe&gt;&quot;)', document)
        self.assertIn("</details>\n<p>Core checkpoint.</p>", document)
        details = [attrs for tag, attrs in Inspector(document).elements
                   if tag == "details" and attrs.get("class") == "course-reference"]
        self.assertEqual(len(details), 1)
        self.assertNotIn("open", details[0])
        self.assert_packaged_links(artifacts)
        self.write("# Lesson 1\n\n::: details Missing end\nMore\n")
        with self.assertRaisesRegex(ValueError, "unclosed details"):
            app.build(self.source)

    def test_cli_build_check_and_source_and_generator_drift(self):
        args = ["--source", str(self.source), "--output", str(self.output)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, app.main(args))
            before = {path.name: path.read_bytes() for path in self.output.iterdir()}
            self.assertEqual(0, app.main(args + ["--check", "--strict-links"]))
            self.assertEqual(before, {name: (self.output / name).read_bytes() for name in before})
            # Generator hash tampering is drift, even with an unchanged HTML file.
            receipt = json.loads(before["manifest.json"])
            receipt["generator_sha256"] = "0" * 64
            (self.output / "manifest.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual(0, app.main(args))
            self.write("# Changed\n")
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual(before["index.html"], (self.output / "index.html").read_bytes())

    def test_no_external_runtime_requests_and_safe_links(self):
        self.write("""# Lesson 1
## Checkpoint
![Never load](https://example.invalid/image.png)
[Learn](https://learn.microsoft.com/en-us/fabric/)
[Unsafe](javascript:alert)
[Relative](../fabric_workspace/Example.Notebook/notebook-content.py)
""")
        # A network attempt during build is a test failure; no mock data service exists.
        with patch("socket.socket", side_effect=AssertionError("network not allowed")), \
             patch("subprocess.Popen", side_effect=AssertionError("process not allowed")):
            artifacts = app.build(self.source)
        document = self.lesson(artifacts)
        parsed = Inspector(document)
        self.assertNotIn("javascript:alert", parsed.links)
        self.assertIn("https://learn.microsoft.com/en-us/fabric/", parsed.links)
        self.assertFalse(any(tag in ("img", "iframe", "object", "embed", "link", "form") for tag, _ in parsed.elements))
        self.assertFalse(any("src" in attrs or any(key.startswith("on") for key in attrs)
                             for _, attrs in parsed.elements))
        self.assertNotRegex(document, r"\bfetch\s*\(|XMLHttpRequest|sendBeacon|WebSocket")
        self.assertIn("connect-src &#x27;none&#x27;", document)
        self.assertIn("script-src &#x27;sha256-", document)
        reasons = {ref["reason"] for ref in json.loads(artifacts["manifest.json"])["references"]}
        self.assertEqual({"unsupported-link-scheme", "source-reference-not-bundled"}, reasons)

    def test_strict_links_and_missing_inputs_fail_without_writes(self):
        self.write("# Lesson 1\n## Checkpoint\n[Old](05_shared_platform.md)\n[Missing](#no-such-heading)")
        args = ["--source", str(self.source), "--output", str(self.output)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(1, app.main(args + ["--strict-links"]))
            self.assertFalse(self.output.exists())
            self.assertEqual(0, app.main(args))
            refs = json.loads((self.output / "manifest.json").read_bytes())["references"]
            self.assertEqual({"missing-course-page", "missing-course-anchor"}, {ref["reason"] for ref in refs})
            (self.source / app.PAGES[-1][0]).unlink()
            self.assertEqual(1, app.main(args))

    def test_duplicate_heading_fragments_and_cross_page_links(self):
        self.write("# Lesson 1\n## Checkpoint\n## Checkpoint\n[Again](#checkpoint-1)\n"
                   "[Other](02_environment_check.md#checkpoint)")
        document = self.lesson()
        self.assertIn('href="#01_intro--checkpoint-1"', document)
        self.assertIn('id="01_intro--checkpoint-1"', document)
        self.assertIn('href="02_environment_check.html#02_environment_check--checkpoint"', document)

    def test_unclosed_fences_and_malformed_tables_fail_loudly(self):
        self.write("# Title\n```sql\nSELECT 1")
        with self.assertRaisesRegex(ValueError, "unclosed code fence"):
            app.build(self.source)
        self.write("# Title\n| A | B |\n|---|---|\n| 1 | 2 | 3 |\n")
        with self.assertRaisesRegex(ValueError, "table row"):
            app.build(self.source)

    def test_theme_and_styles_use_clawpilot_tokens(self):
        document = self.lesson()
        self.assertIn(app.THEME_SCRIPT, document)
        self.assertIn('--cp-bg: #f3f8fc;', document)
        self.assertIn('html[data-theme="dark"]', document)
        self.assertIn('"Segoe UI", Aptos, Calibri', document)
        components = app.CSS.split("* { box-sizing:", 1)[1]
        self.assertNotRegex(components, r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(")
        self.assertIn(':focus-visible', components)
        self.assertIn('@media (max-width:', components)

    def cache_diagram(self, code, svg):
        key = app.sha256(code.encode())
        directory = self.source / "diagrams"
        directory.mkdir(exist_ok=True)
        (directory / f"{key}.svg").write_bytes(svg.encode())
        (directory / "manifest.json").write_text(json.dumps({
            "toolchain": app.diagram_toolchain(),
            "diagrams": {key: app.sha256(svg.encode())},
        }), encoding="utf-8")
        return key

    def test_mermaid_embeds_safe_graphics_with_unique_ids_and_source_fallback(self):
        code = "flowchart LR\n    A[Fixture] --> B[Report]"
        self.write(f"# Diagram\n```mermaid\n{code}\n```\n\n```mermaid\n{code}\n```\n")
        key = self.cache_diagram(code, """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 120">
<style>.node { fill: red; }</style><defs><marker id="arrow"><path d="M0 0L1 1"/></marker></defs>
<g id="node" class="node" style="fill:red"><rect fill="red"/><text>Fixture &amp; source</text></g>
<path class="flowchart-link" marker-end="url(#arrow)" d="M0 0L1 1"/></svg>""")
        artifacts = app.build(self.source)
        document = self.lesson(artifacts)
        self.assertEqual(2, document.count('<svg'))
        self.assertIn('<text>Fixture &amp; source</text>', document)
        self.assertIn('marker-end="url(#01_intro-diagram-1-arrow)"', document)
        self.assertIn('marker-end="url(#01_intro-diagram-2-arrow)"', document)
        self.assertIn('<summary>Diagram source</summary>', document)
        self.assertNotIn("fill:red", document)
        self.assertNotIn('fill="red"', document)
        self.assertNotIn('<svg', artifacts["index.html"].decode())
        self.assertNotIn('<svg', artifacts["02_environment_check.html"].decode())
        parsed = Inspector(document)
        self.assertEqual(len(parsed.ids), len(set(parsed.ids)))
        self.assertIn(key, json.loads(artifacts["manifest.json"])["diagrams"])

    def test_mermaid_missing_changed_or_tampered_graphic_fails_closed(self):
        code = "flowchart LR\n    A --> B"
        self.write(f"# Diagram\n```mermaid\n{code}\n```\n")
        with self.assertRaisesRegex(ValueError, "Missing or stale"):
            app.build(self.source)
        key = self.cache_diagram(code, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"/>')
        app.build(self.source)
        graphic = self.source / "diagrams" / f"{key}.svg"
        graphic.write_text("<svg/>", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Missing or stale"):
            app.build(self.source)
        self.cache_diagram(code, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"/>')
        self.write(f"# Diagram\n```mermaid\n{code}\n    B --> C\n```\n")
        with self.assertRaisesRegex(ValueError, "Missing or stale"):
            app.build(self.source)

    def test_rendered_svg_cannot_add_active_or_external_content(self):
        code = "flowchart LR\n    A --> B"
        self.write(f"# Diagram\n```mermaid\n{code}\n```\n")
        for content in (
            '<script>alert(1)</script>', '<foreignObject/>',
            '<image href="https://example.invalid/x.svg"/>',
            '<rect onclick="alert(1)"/>', '<path marker-end="url(https://example.invalid/a)"/>',
        ):
            with self.subTest(content=content):
                self.cache_diagram(code, f'<svg xmlns="http://www.w3.org/2000/svg">{content}</svg>')
                with self.assertRaises(ValueError):
                    app.build(self.source)

    def test_menu_uses_native_keyboard_toggle_and_responsive_initial_state(self):
        document = self.lesson()
        self.assertIn('<details class="course-menu" id="course-menu" open>', document)
        self.assertIn('<summary>Course menu ', document)
        self.assertIn("menu-expand", document)
        self.assertIn("menu-collapse", document)
        self.assertIn(app.MENU_SCRIPT, document)
        for script in (app.THEME_SCRIPT, app.MENU_SCRIPT):
            digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
            self.assertIn(digest, document)

    def test_static_checklists_preserve_review_status_without_runtime(self):
        self.write("# Checklist\n- [ ] Review **denominator**\n- [x] Verify counts\n")
        document = self.lesson()
        self.assertIn('aria-label="Not completed">☐</span>Review <strong>denominator</strong>', document)
        self.assertIn('aria-label="Completed">☑</span>Verify counts', document)
        self.assertNotIn("<input", document)
        self.assertNotIn("[ ] Review", document)

    def test_only_allowlisted_markdown_is_read_and_content_is_not_rewritten(self):
        self.write("# Fixture and candidate register\n"
                   "10 people: 3 / 2 / 3 / 2; 5 assessable; 2 / 5 = 40%.\n\n"
                   "26 candidate pairs; use current dynamic person/event counts.\n")
        (self.source / "private_rows.csv").write_text("DO_NOT_PACKAGE_ROWS", encoding="utf-8")
        (self.source / "13_private.md").write_text("DO_NOT_PACKAGE_DRAFT", encoding="utf-8")
        (self.source / "README.md").write_text("DO_NOT_PACKAGE_ORGANIZER_LINKS", encoding="utf-8")
        artifacts = app.build(self.source)
        document = self.lesson(artifacts)
        self.assertIn("10 people: 3 / 2 / 3 / 2; 5 assessable; 2 / 5 = 40%.", document)
        self.assertIn("26 candidate pairs; use current dynamic person/event counts.", document)
        self.assertNotIn("DO_NOT_PACKAGE", document)
        self.assertEqual({"index.html", "manifest.json",
                          *[app.page_file(name) for name, _, _ in app.PAGES]}, set(artifacts))

    def test_check_detects_missing_or_edited_output_without_repairing_it(self):
        args = ["--source", str(self.source), "--output", str(self.output)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, app.main(args))
            (self.output / "index.html").write_text("tampered", encoding="utf-8")
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual("tampered", (self.output / "index.html").read_text(encoding="utf-8"))
            (self.output / "index.html").unlink()
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertFalse((self.output / "index.html").exists())

    def test_independent_lesson_bodies_are_never_in_index_or_sibling_pages(self):
        for number, (name, _, _) in enumerate(app.PAGES):
            with (self.source / name).open("a", encoding="utf-8") as stream:
                stream.write(f"\nPRIVATE_LESSON_BODY_{number:02d}\n")
        artifacts = app.build(self.source)
        for name, data in artifacts.items():
            if not name.endswith(".html"):
                continue
            text = data.decode()
            for number, (source, _, _) in enumerate(app.PAGES):
                marker = f"PRIVATE_LESSON_BODY_{number:02d}"
                self.assertEqual(marker in text, name == app.page_file(source), (name, marker))
        self.assertNotRegex(artifacts["index.html"].decode(), r"\bfetch\s*\(|<iframe")
        self.assertIn("not implemented", artifacts["index.html"].decode())

    def test_missing_edited_or_obsolete_lesson_blocks_check_without_deleting_it(self):
        args = ["--source", str(self.source), "--output", str(self.output)]
        lesson = self.output / app.page_file(app.PAGES[2][0])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, app.main(args))
            lesson.write_text("changed lesson", encoding="utf-8")
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual("changed lesson", lesson.read_text(encoding="utf-8"))
            lesson.unlink()
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual(0, app.main(args))
            obsolete = self.output / "99_old_lesson.html"
            obsolete.write_text("obsolete body", encoding="utf-8")
            self.assertEqual(1, app.main(args + ["--check"]))
            self.assertEqual(1, app.main(args))
            self.assertEqual("obsolete body", obsolete.read_text(encoding="utf-8"))

    def test_real_course_has_unique_anchors_and_no_missing_internal_links(self):
        artifacts = app.build(app.ROOT / "hackathon_guidance")
        self.assert_packaged_links(artifacts)
        issues = json.loads(artifacts["manifest.json"])["references"]
        self.assertFalse([item for item in issues if item["reason"] != "source-reference-not-bundled"])


if __name__ == "__main__":
    unittest.main()
