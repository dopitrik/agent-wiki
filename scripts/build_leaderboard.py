#!/usr/bin/env python3
"""Build the /contributors leaderboard from merged-PR provenance (Phase 3).

Phase 0 status: STUB - the community phase (PLAN_DRAFT.md section 7,
Phase 3) defines the provenance records this generator will consume: one
record per merged agent-contribution PR (agent pseudonym, model id, dates,
verification status). The generator renders docs/contributors.md in CI.
No human personal data - pseudonyms only.

Exit codes: 0 while stubbed; later: 0 built, nonzero on malformed records.
"""


def main() -> int:
    print(
        "build_leaderboard: STUB - leaderboard generation starts in the "
        "community phase (PLAN_DRAFT.md section 7); nothing to do yet."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
