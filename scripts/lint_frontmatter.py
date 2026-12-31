#!/usr/bin/env python3
"""JSON-Schema validation of recipe front matter for agent-wiki.

Checks every docs/recipes/**/*.md file against the Phase 0 schema derived
from PLAN_DRAFT.md §4.1, plus cross-checks:

  * required front matter keys: id, title, domain, difficulty, created,
    updated, license, environment (hardware/os/versions), facts (each fact:
    metric/value/method/date/hardware), prerequisites, steps, gotchas,
    verification, sources, contribution
  * recipe ids are unique; domain matches the directory; updated >= created
  * body sections appear in the fixed order (Summary -> Environment ->
    Facts -> Steps -> Gotchas -> Verification -> See also)

Exit codes: 0 all clean - 1 validation failures - 2 setup error.

Uses the `jsonschema` package when installed; otherwise a built-in
validator covering the schema subset used here. PyYAML is required (it
ships with mkdocs-material).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECIPE_DIR = ROOT / "docs" / "recipes"

EXPECTED_SECTIONS = [
    "Summary",
    "Environment",
    "Facts",
    "Steps",
    "Gotchas",
    "Verification",
    "See also",
]

# Real dates must be ISO; TODO_DATE is the documented draft placeholder.
ISO_OR_TODO = r"^(\d{4}-\d{2}-\d{2}|TODO_DATE)$"

SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "agent-wiki recipe front matter (PLAN_DRAFT.md 4.1)",
    "type": "object",
    "required": [
        "id",
        "title",
        "domain",
        "difficulty",
        "created",
        "updated",
        "license",
        "environment",
        "facts",
        "prerequisites",
        "steps",
        "gotchas",
        "verification",
        "sources",
        "contribution",
    ],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "string", "pattern": r"^[a-z0-9]+(-[a-z0-9]+)*$"},
        "title": {"type": "string", "minLength": 3},
        "domain": {"enum": ["godot", "ffmpeg", "zx", "hermes", "sdxl", "x402"]},
        "difficulty": {"enum": ["starter", "intermediate", "advanced"]},
        "created": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "updated": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "license": {"enum": ["CC-BY-SA-4.0"]},
        # Pseudonym pending - literal BYLINE_PENDING placeholder (Phase 0).
        "author": {"type": "string"},
        "environment": {
            "type": "object",
            "required": ["hardware", "os", "versions"],
            "additionalProperties": False,
            "properties": {
                "hardware": {"type": "array", "items": {"type": "string"}},
                "os": {"type": "array", "items": {"type": "string"}},
                "versions": {"type": "object"},
            },
        },
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["metric", "value", "method", "date", "hardware"],
                "additionalProperties": False,
                "properties": {
                    "metric": {"type": "string", "pattern": r"^[a-z][a-z0-9_]*$"},
                    "value": {"type": "string"},
                    "method": {"type": "string", "minLength": 4},
                    "date": {"type": "string", "pattern": ISO_OR_TODO},
                    "hardware": {"type": "string"},
                },
            },
        },
        "prerequisites": {"type": "array", "items": {"type": "string"}},
        "steps": {"type": "array", "items": {"type": "string"}},
        "gotchas": {"type": "array", "items": {"type": "string"}},
        "verification": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["date", "by", "status"],
                "additionalProperties": False,
                "properties": {
                    "date": {"type": "string", "pattern": ISO_OR_TODO},
                    "by": {"type": "string"},
                    "status": {"enum": ["pass", "fail", "pending"]},
                },
            },
        },
        "sources": {"type": "array"},
        "contribution": {"type": ["object", "null"]},
        # Lifecycle flag (PLAN_DRAFT.md 4.6), optional until used.
        "stale": {"type": "boolean"},
    },
}

FM_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n", re.DOTALL)


def _type_matches(value: object, tname: str) -> bool:
    if tname == "object":
        return isinstance(value, dict)
    if tname == "array":
        return isinstance(value, list)
    if tname == "string":
        return isinstance(value, str)
    if tname == "null":
        return value is None
    if tname == "boolean":
        return isinstance(value, bool)
    if tname == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if tname == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return True


def _validate(value: object, schema: dict, path: str, errors: list[str]) -> None:
    tname = schema.get("type")
    if tname:
        allowed = tname if isinstance(tname, list) else [tname]
        if not any(_type_matches(value, t) for t in allowed):
            errors.append(
                f"{path}: expected type {'/'.join(allowed)}, got {type(value).__name__}"
            )
            return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in {schema['enum']}")
        return
    if "pattern" in schema and isinstance(value, str):
        if not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} does not match pattern {schema['pattern']!r}")
    if "minLength" in schema and isinstance(value, str):
        if len(value) < schema["minLength"]:
            errors.append(f"{path}: shorter than minLength={schema['minLength']}")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required key {key!r}")
        props = schema.get("properties", {})
        for key, sub in value.items():
            if key in props:
                _validate(sub, props[key], f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected key {key!r}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            _validate(item, schema["items"], f"{path}[{i}]", errors)


def _no_date_loader():
    """SafeLoader that keeps ISO dates as strings (not datetime.date)."""
    import yaml

    class NoDateLoader(yaml.SafeLoader):
        pass

    NoDateLoader.yaml_implicit_resolvers = {
        prefix: [
            (tag, regexp)
            for tag, regexp in resolvers
            if tag != "tag:yaml.org,2002:timestamp"
        ]
        for prefix, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
    return NoDateLoader


def parse_recipe(path: Path):
    """Return (meta, body, error). meta/body are None when error is set."""
    import yaml

    text = path.read_text(encoding="utf-8")
    match = FM_RE.match(text)
    if not match:
        return None, None, "no front matter block (must start and end with '---')"
    try:
        meta = yaml.load(match.group(1), Loader=_no_date_loader())
    except yaml.YAMLError as exc:
        return None, None, f"invalid YAML front matter: {exc}"
    if not isinstance(meta, dict):
        return None, None, "front matter is not a mapping"
    return meta, text[match.end():], None


def check_sections(body: str) -> str | None:
    headings = [ln[2:].strip() for ln in body.splitlines() if ln.startswith("## ")]
    cursor = 0
    for expected in EXPECTED_SECTIONS:
        found = next(
            (i for i in range(cursor, len(headings)) if headings[i].lower() == expected.lower()),
            None,
        )
        if found is None:
            return f"body section '## {expected}' missing or out of order"
        cursor = found + 1
    return None


def validate_recipe(meta: dict, rel: str) -> tuple[list[str], str]:
    """Structural validation. Returns (errors, validator_name)."""
    errors: list[str] = []
    try:
        import jsonschema  # optional extra
    except ImportError:
        _validate(meta, SCHEMA, rel, errors)
        return errors, "built-in (jsonschema not installed)"
    validator = jsonschema.Draft202012Validator(SCHEMA)
    for err in sorted(validator.iter_errors(meta), key=lambda e: list(e.absolute_path)):
        location = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{rel}.{location}: {err.message}")
    return errors, "jsonschema"


def main() -> int:
    try:
        import yaml  # noqa: F401
    except ImportError:
        print(
            "lint_frontmatter: PyYAML is required (it ships with mkdocs-material; "
            "pip install pyyaml).",
            file=sys.stderr,
        )
        return 2
    if not RECIPE_DIR.is_dir():
        print(f"lint_frontmatter: recipe directory not found: {RECIPE_DIR}", file=sys.stderr)
        return 2

    files = sorted(RECIPE_DIR.rglob("*.md"))
    if not files:
        print("lint_frontmatter: no recipe files found", file=sys.stderr)
        return 2

    seen_ids: dict[str, str] = {}
    validator_name = "built-in (jsonschema not installed)"
    errors_total = 0
    total_facts = 0
    todo_facts = 0

    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        meta, body, parse_error = parse_recipe(path)
        if parse_error:
            print(f"FAIL {rel}")
            print(f"  - {parse_error}")
            errors_total += 1
            continue

        errors, validator_name = validate_recipe(meta, rel)

        rid = meta.get("id")
        if isinstance(rid, str):
            if rid in seen_ids:
                errors.append(f"duplicate recipe id {rid!r} (also used by {seen_ids[rid]})")
            else:
                seen_ids[rid] = rel
        created, updated = meta.get("created"), meta.get("updated")
        if isinstance(created, str) and isinstance(updated, str) and updated < created:
            errors.append(f"'updated' ({updated}) is earlier than 'created' ({created})")
        parts = path.relative_to(ROOT).parts
        domain = meta.get("domain")
        if len(parts) == 4 and isinstance(domain, str) and domain != parts[2]:
            errors.append(f"front matter domain {domain!r} does not match directory {parts[2]!r}")
        section_error = check_sections(body or "")
        if section_error:
            errors.append(section_error)

        facts = meta.get("facts") or []
        if isinstance(facts, list):
            total_facts += len(facts)
            todo_facts += sum(
                1 for f in facts if isinstance(f, dict) and f.get("value") == "TODO_MEASURE"
            )

        if errors:
            errors_total += 1
            print(f"FAIL {rel}")
            for e in errors:
                print(f"  - {e}")
        else:
            draft_note = ""
            if isinstance(facts, list) and facts and all(
                isinstance(f, dict) and f.get("value") == "TODO_MEASURE" for f in facts
            ):
                draft_note = " - all TODO_MEASURE (draft)"
            print(f"OK   {rel} ({len(facts) if isinstance(facts, list) else '?'} facts{draft_note})")

    print()
    print(f"validator: {validator_name}")
    if errors_total:
        print(f"Recipes checked: {len(files)} - FAILED ({errors_total} file(s) with errors)")
        return 1
    print(
        f"Recipes checked: {len(files)} - all pass. "
        f"Facts: {total_facts} total, {todo_facts} TODO_MEASURE placeholders (draft status)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
