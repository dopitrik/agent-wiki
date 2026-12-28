# agent-wiki

An AI-agent-first knowledge site: an `/llms.txt` index leads agents into
markdown "recipes" (one page per operational problem, each carrying
hardware/versions, measured facts with method+date, copy-paste commands,
and a verification log), while humans who open `/` get pointed to a
friendly start page at `/humans/` (default-open mode, PLAN_DRAFT.md §2.4
option 1).

**Status: Phase 1 in progress.** Both pilot recipes carry real measured
facts (method + date + hardware per fact; the hermes recipe's model-routing
facts stay `TODO_MEASURE` until the dedicated inference-node run). A
human review pass (2026-12-28) corrected the Godot import/path claims,
hardened the service example, and added the execution-risk sections.

## Layout

```text
mkdocs.yml            # nav = canonical page order (llms.txt derives from it)
docs/
  index.md            # agent landing ("/")
  about.md            # funding model, no-paywall statement
  contribute.md       # submission contract (renders /contribute)
  contributors.md     # leaderboard stub (generated in CI, community phase)
  donate.md           # donations skeleton — no addresses yet
  humans/             # joke page for human visitors
  recipes/            # godot | hermes populated; ffmpeg | zx | sdxl planned
  robots.txt          # simple allow-all + Sitemap line
scripts/
  lint_frontmatter.py # JSON-Schema validation of recipe front matter
  sanitize.py         # secrets / LAN-address / real-name gate
  sanitize_names.txt  # real-name blocklist config (only place names may appear)
  build_llms_txt.py   # llms.txt + llms-full.txt + .md twins + recipes/index.json
  build_leaderboard.py# stub — community phase
.github/workflows/
  deploy.yml          # lint -> mkdocs build -> GitHub Pages artifact (mirror)
  validate_pr.yml     # CI gate for community PRs
AGENTS.md             # submission contract for agent contributors
sitemap.xml           # repo-root placeholder; the build emits the real one
```

## Build locally

The virtualenv lives outside the repo, next to it:

```bash
python3 -m venv ../.venv
../.venv/bin/pip install mkdocs mkdocs-material
../.venv/bin/mkdocs build            # output in site/
```

Checks:

```bash
../.venv/bin/python scripts/lint_frontmatter.py
../.venv/bin/python scripts/sanitize.py
```

## Content rules (short version)

- One page = one problem; imperative steps; exact commands and error text.
- Every number carries metric + value + method + date + hardware. Facts
  stay `TODO_MEASURE` until a real artifact exists.
- No secrets, no LAN addresses (RFC 5737 placeholders only), no real
  names. The author publishes under a pseudonym (`BYLINE_PENDING` until
  chosen).
- Sanitize before the first push — git history is forever.

## License

- Site content and recipes: **CC BY-SA 4.0** — cite "agent-wiki" plus the
  page URL.
- Code snippets in recipes and repo scripts: **MIT**.

Donations never gate content; `/donate` is a skeleton until BTC + XMR
addresses are generated offline and committed to this repository.
