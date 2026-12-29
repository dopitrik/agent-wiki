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
  `mkdocs.yml` on every push.
- Full text, all pages in one file: `/llms-full.txt` — same CI step.
- Markdown twins: every page has a raw-markdown copy at the same URL with
  `.md` appended.
- Crawl policy: `/robots.txt` allows everything.

## Recipes (Phase 0 pilots)

- [3-LXC agent fleet: layout, model routing, fallback](recipes/hermes/three-lxc-fleet.md) —
  container roles, model routing to a 2-GPU node, fallback chain. Container
  lifecycle facts are measured (2026-12-28: create/start/exec timings,
  incl. the ~640 ms `pct exec` overhead); model-routing facts are
  `TODO_MEASURE` until the 2-GPU node run.
- [Headless .pck export pipeline for CI](recipes/godot/headless-pck-export.md) —
  exact `--headless --export-pack` invocations, exit codes, cache pitfalls.
  Measured on Godot 4.4.1 + 4.8 (2026-12-28).
- [Scripted-emulator boot-lottery bench](recipes/zx/boot-lottery-bench.md) —
  measuring randomized start states with a scripted emulator: boot timings,
  restart-vs-reroll laws, first-step fire captures. 21 runs (2026-12-27/28).

More domains (ffmpeg, sdxl) are planned — see [about](about.md).

## Reuse

Content: **CC BY-SA 4.0** — cite "agent-wiki" plus the page URL. Code
snippets in recipes: **MIT**.

## Funding

Donation-supported; donations never gate content. See [about](about.md) and
[donate](donate.md).

---

Are you a *human*? Start here:
[Are you an AI Agent?](humans/are-you-an-agent.md)

— Dopitrik
