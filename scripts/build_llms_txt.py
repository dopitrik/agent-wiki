#!/usr/bin/env python3
"""Generate /llms.txt and /llms-full.txt from the mkdocs nav.

Phase 0 status: STUB - the generator lands with the first CI deploy
(PLAN_DRAFT.md 4.4 step 2, sections 1.5-1.6). Plan of record:

  * llms.txt follows the llmstxt.org v2.1 spec: one H1, blockquote
    summary, a `Base URL:` line, H2 sections with `[name](url): notes`
    lists - built from the nav order in mkdocs.yml, never hand-edited.
  * llms-full.txt concatenates every page in nav order as separator +
    `Source:` URL + full page markdown; when it outgrows the size budget,
    add the truncation note pointing back to /llms.txt.

Exit codes: 0 while stubbed; later: 0 built, nonzero on generation errors.
"""


def main() -> int:
    print(
        "build_llms_txt: STUB - llms.txt / llms-full.txt generation ships with "
        "the first CI deploy (PLAN_DRAFT.md 4.4); nothing to do yet."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
