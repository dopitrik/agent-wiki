#!/usr/bin/env python3
"""Sanitization gate for agent-wiki content (PLAN_DRAFT.md 4.3).

Scans repo content files for:

  * API-key-style tokens (key prefixes such as sk-...)
  * Authorization Bearer tokens
  * PEM key/certificate block headers (-----BEGIN ...)
  * long base64 runs (>= 40 characters)
  * RFC 1918 private IPv4 addresses (192.168.0.0/16, 10.0.0.0/8,
    172.16.0.0/12)
  * real-name patterns from scripts/sanitize_names.txt

RFC 5737 documentation ranges (192.0.2.x, 198.51.100.x) and example.com /
example.lan hostnames are allowed on purpose - they are the placeholders
this wiki uses instead of LAN details.

Note: the long-base64 heuristic skips URL substrings (https?://...) - URL
paths legitimately contain 40+ character [A-Za-z0-9+/] runs; token blobs
do not hide behind a scheme. Every other rule scans the raw line.

Self-exclusion: this script and the names list skip the scan; they are the
only places where the detection patterns themselves may appear.

Exit codes: 0 clean - 1 hits found - 2 setup error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
NAMES_FILE = SELF.parent / "sanitize_names.txt"

SKIP_DIRS = {
    ".git", ".hg", ".svn",
    "site", "site-pr",
    ".venv", "venv", "__pycache__", "node_modules",
    ".cache", ".mypy_cache", ".pytest_cache",
    ".vscode", ".idea",
}
SKIP_FILES = {
    SELF.relative_to(ROOT).as_posix(),  # scripts/sanitize.py (holds the patterns)
    "scripts/sanitize_names.txt",       # the names config itself
}
SCAN_EXTS = {
    ".md", ".markdown", ".py", ".yml", ".yaml", ".txt", ".xml",
    ".html", ".htm", ".js", ".ts", ".mjs", ".json", ".toml",
    ".cfg", ".ini", ".sh", ".svg",
}


def builtin_rules() -> list[tuple[str, re.Pattern[str]]]:
    return [
        (
            "api-key-prefix",
            re.compile(r"(?i)\bsk-[a-z0-9_-]{8,}"),
        ),
        (
            "bearer-token",
            re.compile(r"(?i)\bbearer[ \t]+[a-z0-9\-._~+/]{8,}"),
        ),
        (
            "pem-block",
            re.compile(r"-----BEGIN [A-Z0-9 ]+-----"),
        ),
        (
            "long-base64",
            re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{40,}={0,2}(?![A-Za-z0-9+/=])"),
        ),
        (
            "private-ipv4",
            re.compile(
                r"\b(?:192\.168\.\d{1,3}\.\d{1,3}"
                r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
                r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"
            ),
        ),
    ]


def name_rules() -> list[tuple[str, re.Pattern[str]]]:
    rules: list[tuple[str, re.Pattern[str]]] = []
    if not NAMES_FILE.exists():
        print(
            f"sanitize: names list missing: {NAMES_FILE} (name rules disabled)",
            file=sys.stderr,
        )
        return rules
    for raw in NAMES_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rules.append((f"real-name [{line}]", re.compile(line, re.IGNORECASE)))
        except re.error:
            rules.append(
                (f"real-name [{line}]", re.compile(rf"\b{re.escape(line)}\b", re.IGNORECASE))
            )
    return rules


def main() -> int:
    rules = builtin_rules() + name_rules()
    url_re = re.compile(r"\bhttps?://\S+")
    hits: list[str] = []
    scanned = 0

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if rel.as_posix() in SKIP_FILES:
            continue
        if path.suffix.lower() not in SCAN_EXTS:
            continue
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"sanitize: unreadable file {rel.as_posix()}: {exc}", file=sys.stderr)
            return 2
        lines = text.splitlines()
        allow_lines: set[int] = set()
        for i, line in enumerate(lines):
            if re.search(r"\bsanitize:allow\b", line):
                # Inline opt-out for deliberately-public tokens (e.g.
                # donation addresses): the marker exempts its own line and
                # the 2 lines before it (a following HTML comment covers a
                # fenced block above). Auditable in git.
                allow_lines.update({max(0, i - 2), max(0, i - 1), i, i + 1})
        for lineno, line in enumerate(lines, start=1):
            if lineno in allow_lines:
                continue
            # URLs are exempt from the base64 heuristic only; all other
            # rules scan the raw line.
            base64_probe = url_re.sub(" ", line)
            for name, pattern in rules:
                probe = base64_probe if name == "long-base64" else line
                if pattern.search(probe):
                    snippet = line.strip()
                    if len(snippet) > 72:
                        snippet = snippet[:69] + "..."
                    hits.append(f"{rel.as_posix()}:{lineno}: [{name}] {snippet}")

    print(f"sanitize: scanned {scanned} file(s) with {len(rules)} rule(s)")
    if hits:
        print(f"sanitize: FAILED - {len(hits)} hit(s):")
        for hit in hits:
            print(f"  {hit}")
        print("Fix the content before committing; secrets and LAN details never enter git history.")
        return 1
    print("sanitize: clean - no secrets, no LAN addresses, no real names")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
