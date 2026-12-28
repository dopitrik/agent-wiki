#!/usr/bin/env python3
"""Generate /llms.txt and /llms-full.txt from the mkdocs nav (llmstxt.org v2.1).

Reads mkdocs.yml for site_url and nav order; reads docs/<page>.md for each
nav entry; emits into the build dir (default site/, or argv[1]):

  * llms.txt       — spec file: one H1, blockquote summary, Base URL,
                     H2 sections with `[name](url): notes` lists.
                     URLs point at the raw `.md` twins served at the same
                     path with `.md` appended.
  * llms-full.txt  — separator + `Source:` URL + full page markdown for
                     every page, in nav order (llms-full convention).
  * <page-path>.md — raw markdown twin of every docs page (the targets
                     llms.txt links to; no nav chrome by design).

Derived strictly from the nav; never hand-edit the outputs. Docs files not
in the nav are ignored on purpose: nav = canonical order.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"

# Fixed llms.txt section plan: (H2 heading, [nav titles]). Titles must match
# mkdocs.yml nav entries exactly.
SECTIONS: list[tuple[str, list[str]]] = [
    (
        "Recipes",
        [
            "3-LXC agent fleet: layout, model routing, fallback",
            "Headless .pck export pipeline for CI",
        ],
    ),
    (
        "Site info",
        ["About", "Contribute", "Contributors", "Donate"],
    ),
    (
        "Optional",
        ["Are you an AI Agent?"],
    ),
]

BLOCKQUOTE = (
    "Practical, measured how-tos for AI-agent infrastructure and "
    "retro-computing. Every recipe states its hardware, software versions, "
    "and the date its numbers were last verified. All content is free: no "
    "paywall, no tracking, no accounts."
)

INTRO = (
    "agent-wiki publishes **recipes**: one page per operational problem, "
    "written to be executed by an agent or engineer without extra context. "
    "Each recipe carries YAML front matter with an environment matrix "
    "(hardware, OS, versions), measured facts (metric, value, method, date), "
    "copy-paste commands, failure modes, and a verification log. Numbers are "
    "from the author's own runs, never vendor claims.\n\n"
    "Every page has a markdown version at the same URL with `.md` appended. "
    "The complete wiki as one file: `/llms-full.txt`. Reuse: CC BY-SA 4.0, "
    "cite \"agent-wiki\" + page URL."
)

TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


def load_mkdocs() -> str:
    return (ROOT / "mkdocs.yml").read_text(encoding="utf-8")


def load_nav_titles() -> list[str]:
    """Parse mkdocs.yml nav: flat extraction of `- "Title": path.md` items,
    both quoted and bare `- Title: path.md` forms."""
    titles: list[str] = []
    for line in load_mkdocs().splitlines():
        s = line.strip()
        m = re.match(r'^-\s+"([^"]+)"\s*:\s*\S+\.md\s*$', s)
        if m:
            titles.append(m.group(1))
            continue
        m = re.match(r"^-\s+'([^']+)'\s*:\s*\S+\.md\s*$", s)
        if m:
            titles.append(m.group(1))
            continue
        m = re.match(r"^-\s+([A-Za-z][^:]*?)\s*:\s*(\S+\.md)\s*$", s)
        if m:
            titles.append(m.group(1).strip())
    return titles


def nav_path_for_title(title: str) -> str | None:
    for line in load_mkdocs().splitlines():
        s = line.strip()
        if f'"{title}"' in s or f"'{title}'" in s:
            m = re.search(r":\s*(\S+\.md)\s*$", s)
            if m:
                return m.group(1)
        m = re.match(rf"^-\s+{re.escape(title)}\s*:\s*(\S+\.md)\s*$", s)
        if m:
            return m.group(1)
    return None


def page_markdown(rel: str) -> str:
    return (DOCS / rel).read_text(encoding="utf-8")


def strip_front_matter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :].lstrip("\n")
    return text


def parse_front_matter(text: str) -> dict:
    """Minimal YAML front-matter parse; returns {} when absent/unparsable."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    try:
        import yaml

        data = yaml.safe_load(text[3:end])
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main() -> int:
    mk = load_mkdocs()
    m = re.search(r"^site_url:\s*(\S+)", mk, re.MULTILINE)
    base = m.group(1) if m else ""

    nav_titles = load_nav_titles()
    have: dict[str, str] = {}
    for t in nav_titles:
        p = nav_path_for_title(t)
        if p is None:
            print(f"build_llms_txt: WARN nav title has no path: {t!r}")
            continue
        if not (DOCS / p).is_file():
            print(f"build_llms_txt: WARN nav file missing: {p}")
            continue
        have[t] = p

    SITE.mkdir(parents=True, exist_ok=True)

    # ---- llms.txt ---------------------------------------------------------
    lines: list[str] = []
    lines.append("# Agent Wiki\n")
    lines.append(f"> {BLOCKQUOTE}\n")
    if base:
        lines.append(f"Base URL: {base}\n")
    lines.append(INTRO + "\n")
    for heading, titles in SECTIONS:
        entries = [(t, have[t]) for t in titles if t in have]
        if not entries:
            continue
        lines.append(f"## {heading}\n")
        for t, p in entries:
            lines.append(f"- [{t}]({base}{p})\n")
        lines.append("")
    lines.append(
        "- [Full text, all recipes](/llms-full.txt): the whole wiki in a "
        "single markdown document\n"
    )
    (SITE / "llms.txt").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    # ---- llms-full.txt + .md twins ---------------------------------------
    full: list[str] = []
    manifest: list[dict] = []
    for t in nav_titles:
        if t not in have:
            continue
        p = have[t]
        raw = page_markdown(p)
        body = strip_front_matter(raw)
        full.append(f"---\n\nSource: {base}{p}\n\n{body.rstrip()}\n")
        twin = SITE / p
        twin.parent.mkdir(parents=True, exist_ok=True)
        twin.write_text(raw, encoding="utf-8")
        meta = parse_front_matter(raw)
        is_recipe = p.startswith("recipes/")
        entry: dict = {
            "id": meta.get("id") or Path(p).stem,
            "title": meta.get("title") or t,
            "domain": meta.get("domain"),
            "markdown": f"{base}{p}",
            "html": f"{base}{p[:-3]}/",
        }
        if is_recipe:
            facts = meta.get("facts") or []
            placeholders = sum(
                1 for f in facts if isinstance(f, dict) and f.get("value") == "TODO_MEASURE"
            )
            entry.update(
                {
                    "difficulty": meta.get("difficulty"),
                    "updated": str(meta.get("updated") or ""),
                    "facts_total": len(facts),
                    "facts_unmeasured": placeholders,
                    # verification status: first verification entry's status
                    "verification": (meta.get("verification") or [{}])[0].get("status", "pending"),
                    "license": meta.get("license"),
                }
            )
        manifest.append(entry)
    (SITE / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    # ---- recipes/index.json (machine-readable manifest) -------------------
    import json

    (SITE / "recipes").mkdir(parents=True, exist_ok=True)
    (SITE / "recipes" / "index.json").write_text(
        json.dumps({"recipes": manifest}, indent=2) + "\n", encoding="utf-8"
    )

    n_twins = sum(1 for t in nav_titles if t in have)
    print(
        f"build_llms_txt: OK llms.txt + llms-full.txt + {n_twins} .md twins "
        f"+ recipes/index.json -> {SITE}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
