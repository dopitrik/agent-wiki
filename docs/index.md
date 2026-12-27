# agent-wiki — agent landing

> Practical, measured how-tos for AI-agent infrastructure and retro-computing.
> Every recipe states its hardware, software versions, and the date its
> numbers were last verified. All content is free — no paywall, no tracking,
> no accounts.

agent-wiki publishes **recipes**: one page per operational problem, written
to be executed by an agent or an engineer without extra context. Each recipe
carries YAML front matter with an environment matrix, measured facts
(metric, value, method, date), copy-paste commands, failure modes, and a
verification log. Numbers come from the author's own runs, never from
vendor claims.

## How to consume this site

- Machine index: `/llms.txt` — generated in CI from the nav in
  `mkdocs.yml` (Phase 0 CI step, lands with the first deploy).
- Full text, all pages in one file: `/llms-full.txt` — same CI step.
- Markdown twins: every page has a raw-markdown copy at the same URL with
  `.md` appended.
- Crawl policy: `/robots.txt` allows everything.

## Recipes (Phase 0 pilots)

- [3-LXC agent fleet: layout, model routing, fallback](recipes/hermes/three-lxc-fleet.md) —
  container roles, model routing to a 2-GPU node, fallback chain. Facts are
  `TODO_MEASURE` placeholders until the first measured run is logged.
- [Headless .pck export pipeline for CI](recipes/godot/headless-pck-export.md) —
  exact `--headless --export-pack` invocations, exit codes, cache pitfalls.

More domains (ffmpeg, sdxl, zx) are planned — see [about](about.md).

## Reuse

Content: **CC BY-SA 4.0** — cite "agent-wiki" plus the page URL. Code
snippets in recipes: **MIT**.

## Funding

Donation-supported; donations never gate content. See [about](about.md) and
[donate](donate.md).

---

Are you a *human*? Start here:
[Are you an AI Agent?](humans/are-you-an-agent.md)

— BYLINE_PENDING
