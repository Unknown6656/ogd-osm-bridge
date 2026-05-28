#!/usr/bin/env python3
"""Validate that contracts/osmpid-grammar.ebnf accepts the SPECS §3.3 examples.

Placeholder for the contracts CI job. The real grammar + example list land
with WP-0 (contracts lockdown). For now this script:

  1. Verifies the grammar file exists at contracts/osmpid-grammar.ebnf.
  2. Verifies SPECS.md contains a §3.3 section with examples.
  3. (When the grammar exists) parses each example with `lark` in EBNF mode
     and fails the build if any example is rejected.

Until WP-0 lands, this script exits 0 with a warning so the contracts
workflow stays green on an empty repo. Replace the TODO blocks below with
real assertions once WP-0 produces the artifacts.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GRAMMAR_PATH = REPO_ROOT / "contracts" / "osmpid-grammar.ebnf"
SPECS_PATH = REPO_ROOT / "SPECS.md"


def _extract_section_33_examples(specs_text: str) -> list[str]:
    """Pull fenced-code examples that live under a §3.3 heading.

    Looks for a markdown heading containing "3.3" and gathers every fenced
    code block until the next same-or-higher-level heading.
    """
    lines = specs_text.splitlines()
    in_section = False
    section_level: int | None = None
    in_fence = False
    fence_buf: list[str] = []
    examples: list[str] = []

    heading_re = re.compile(r"^(#{1,6})\s+(.*)$")

    for line in lines:
        m = heading_re.match(line)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            if not in_section and "3.3" in title:
                in_section = True
                section_level = level
                continue
            if in_section and section_level is not None and level <= section_level:
                # Left the §3.3 section.
                break

        if not in_section:
            continue

        if line.strip().startswith("```"):
            if in_fence:
                examples.append("\n".join(fence_buf).strip())
                fence_buf = []
            in_fence = not in_fence
            continue

        if in_fence:
            fence_buf.append(line)

    return [ex for ex in examples if ex]


def main() -> int:
    if not SPECS_PATH.exists():
        print(f"WARN: {SPECS_PATH} not found; skipping EBNF validation.", file=sys.stderr)
        return 0

    specs_text = SPECS_PATH.read_text(encoding="utf-8")
    examples = _extract_section_33_examples(specs_text)
    print(f"Found {len(examples)} candidate example block(s) under §3.3.")

    if not GRAMMAR_PATH.exists():
        # TODO: once WP-0 produces contracts/osmpid-grammar.ebnf, switch this
        # to a hard failure.
        print(
            f"WARN: {GRAMMAR_PATH} does not exist yet (WP-0 pending). "
            "Skipping grammar validation.",
            file=sys.stderr,
        )
        return 0

    # ---- Real validation path (used once WP-0 lands the grammar) ----------
    try:
        from lark import Lark, exceptions  # type: ignore[import-not-found]
    except ImportError:
        print("ERROR: `lark` is not installed; cannot validate grammar.", file=sys.stderr)
        return 2

    grammar_src = GRAMMAR_PATH.read_text(encoding="utf-8")
    # NOTE: the grammar file is EBNF; lark's `ebnf` dialect support is
    # limited. WP-0 owners may instead ship a lark grammar; adjust here.
    parser = Lark(grammar_src, start="osmpid", parser="lalr")

    failures: list[tuple[str, str]] = []
    for example in examples:
        # Heuristic: only validate single-line OSMPID-looking strings.
        for line in example.splitlines():
            candidate = line.strip()
            if not candidate or candidate.startswith("#"):
                continue
            try:
                parser.parse(candidate)
            except exceptions.LarkError as exc:
                failures.append((candidate, str(exc)))

    if failures:
        print(f"FAIL: {len(failures)} example(s) rejected by grammar:", file=sys.stderr)
        for cand, err in failures:
            print(f"  - {cand!r}\n      {err}", file=sys.stderr)
        return 1

    print("OK: all §3.3 examples accepted by the grammar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
