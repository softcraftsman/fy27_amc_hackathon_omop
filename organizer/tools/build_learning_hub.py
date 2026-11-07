"""Build protected, server-only lessons and reuse the offline course theme."""
import hashlib
import json
from pathlib import Path
import re

import build_guidance_app as course


ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "learning_hub"


def build():
    artifacts = course.build(ROOT / "hackathon_guidance")
    manifest = json.loads(artifacts["manifest.json"])
    if any(item["reason"] != "source-reference-not-bundled" for item in manifest["references"]):
        raise ValueError("Resolve lesson links before building the protected app.")
    lessons = []
    for page in manifest["pages"]:
        document = artifacts[page["file"]].decode("utf-8")
        body = re.search(r"<article\b[^>]*>(.*?)<nav class=\"paging\"", document, re.S).group(1)
        # Release filtering resolves HTML link targets as internal lesson IDs.
        for target in manifest["pages"]:
            for ending in ('"', '#'):
                body = body.replace(
                    f'href="{target["file"]}{ending}',
                    f'href="{target["anchor"]}.html{ending}',
                )
        lesson = {
            "id": page["anchor"], "label": page["label"], "section": page["section"],
            "revision": hashlib.sha256(body.encode("utf-8")).hexdigest(), "body": body,
        }
        lessons.append(lesson)
    destination = APP / "rayfin" / "functions" / "src" / "lessons.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(lessons, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    theme = APP / "src" / "course.css"
    theme.parent.mkdir(parents=True, exist_ok=True)
    theme.write_text(course.CSS.strip() + "\n", encoding="utf-8")
    print(f"Built {len(lessons)} server-only lessons and shared course theme; no lesson bodies in static assets.")


if __name__ == "__main__":
    build()
