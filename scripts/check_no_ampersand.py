#!/usr/bin/env python3
"""Check prose, titles, and commit messages for disallowed ampersands."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FENCED_CODE_RE = re.compile(r"(```.*?```|~~~.*?~~~)", flags=re.DOTALL)
DISPLAY_MATH_RE = re.compile(r"(\$\$.*?\$\$|\\\[.*?\\\])", flags=re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
INLINE_MATH_RE = re.compile(r"(\$[^$\n]+\$|\\\([^)\n]+\\\))")
URL_RE = re.compile(r"https?://\S+")
HTML_ENTITY_RE = re.compile(r"&[A-Za-z0-9#]+;")


def _blank_preserving_newlines(match: re.Match[str]) -> str:
    return "\n" * match.group(0).count("\n")


def strip_non_prose(text: str) -> str:
    """Remove code, LaTeX math, URLs, and HTML entities while keeping line numbers."""
    for pattern in (
        FENCED_CODE_RE,
        DISPLAY_MATH_RE,
        INLINE_CODE_RE,
        INLINE_MATH_RE,
        URL_RE,
        HTML_ENTITY_RE,
    ):
        text = pattern.sub(_blank_preserving_newlines, text)
    return text


def find_ampersands(text: str, *, strict: bool = False) -> list[tuple[int, str]]:
    """Return (1-based line number, line text) for each disallowed ampersand."""
    cleaned = text if strict else strip_non_prose(text)
    original_lines = text.splitlines()
    hits: list[tuple[int, str]] = []
    for idx, line in enumerate(cleaned.splitlines(), start=1):
        if "&" in line:
            raw = original_lines[idx - 1] if idx - 1 < len(original_lines) else line
            hits.append((idx, raw.strip()))
    return hits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail if disallowed '&' characters appear in prose or titles."
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Check raw text without stripping code or math (for titles/subjects).",
    )
    parser.add_argument(
        "--text",
        help="Check an inline text string instead of file paths.",
    )
    parser.add_argument(
        "files",
        nargs="*",
        help="Files to inspect.",
    )
    args = parser.parse_args(argv)

    violations: list[str] = []

    if args.text is not None:
        for line_no, snippet in find_ampersands(args.text, strict=args.strict):
            violations.append(f"text:{line_no}: disallowed '&' -> {snippet}")

    for file_arg in args.files:
        path = Path(file_arg)
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for line_no, snippet in find_ampersands(content, strict=args.strict):
            violations.append(f"{path}:{line_no}: disallowed '&' -> {snippet}")

    if violations:
        print(
            "Disallowed '&' found (write 'and' instead in prose/titles):",
            file=sys.stderr,
        )
        for item in violations:
            print(f"  {item}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
