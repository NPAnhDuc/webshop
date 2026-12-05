"""Scan text and JSON data for common Vietnamese encoding damage."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

QUESTION_MARK_BEFORE_LETTER = re.compile(r"\?(?=[^\W\d_])", re.UNICODE)
URL = re.compile(r"(?:https?://|www\.|\bhttp)\S+", re.IGNORECASE)
QUERY_PARAMETER = re.compile(r"\?(?:id|v)=", re.IGNORECASE)
CP1252_ODD = "\u0080-\u00bf€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ"
MOJIBAKE_PAIR = re.compile(rf"[ÃÂÄÆ][{CP1252_ODD}]|á[»º]|Ä‘")
LOST_ACCENT_TERMS = ("vi?c", "kh?ng")


def _without_urls(text: str) -> str:
    chars = list(text)
    for match in (*URL.finditer(text), *QUERY_PARAMETER.finditer(text)):
        for index in range(match.start(), match.end()):
            if chars[index] != "\n":
                chars[index] = " "
    return "".join(chars)


def find_issues(text: str, question: bool = False) -> list[tuple[str, int, int]]:
    """Return (kind, start, end) for each distinct suspicious text span."""
    issues: list[tuple[str, int, int]] = []
    scan_text = _without_urls(text)
    for match in QUESTION_MARK_BEFORE_LETTER.finditer(scan_text):
        issues.append(("question mark before a letter", match.start(), match.end() + 1))
    for index, char in enumerate(text):
        if char == "\ufffd":
            issues.append(("replacement character U+FFFD", index, index + 1))
    for match in MOJIBAKE_PAIR.finditer(text):
        issues.append(("possible UTF-8/cp1252 mojibake pair", match.start(), match.end()))
    if question and text.isascii():
        lowered = text.lower()
        for term in LOST_ACCENT_TERMS:
            start = 0
            while True:
                index = lowered.find(term, start)
                if index < 0:
                    break
                issues.append(("ASCII question contains a lost-accent word", index, index + len(term)))
                start = index + len(term)
    return sorted(set(issues), key=lambda issue: (issue[1], issue[0]))


def _snippet(text: str, start: int, end: int, radius: int = 32) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    return text[left:right].replace("\n", "\\n")


def _check_string(text: str, location: str, question: bool = False) -> list[str]:
    return [
        f"{location}: {kind}: {_snippet(text, start, end)}"
        for kind, start, end in find_issues(text, question=question)
    ]


def _walk_json(value, location: str, errors: list[str]) -> None:
    if isinstance(value, str):
        errors.extend(_check_string(value, location, question=False))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _walk_json(child, f"{location}[{index}]", errors)
    elif isinstance(value, dict):
        for key, child in value.items():
            child_location = f"{location}.{key}"
            if isinstance(child, str):
                errors.extend(_check_string(child, child_location, question=key == "question"))
            else:
                _walk_json(child, child_location, errors)


def check_file(path: Path, tail: int | None = None) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"{path}: cannot read file: {exc}"]

    suffix = path.suffix.lower()
    errors: list[str] = []
    if suffix == ".json":
        try:
            value = json.loads(text)
        except json.JSONDecodeError as exc:
            return [f"{path}:{exc.lineno}: invalid JSON: {exc.msg}"]
        _walk_json(value, "$", errors)
        return errors

    lines = text.splitlines()
    if tail is not None:
        lines = lines[-tail:]
        line_offset = max(0, len(text.splitlines()) - len(lines))
    else:
        line_offset = 0
    if suffix == ".jsonl":
        for index, line in enumerate(lines, line_offset + 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"{path}:{index}: invalid JSONL: {exc.msg}")
                errors.extend(_check_string(line, f"{path}:{index}"))
                continue
            _walk_json(value, f"{path}:{index}:$", errors)
        return errors

    for index, line in enumerate(lines, line_offset + 1):
        errors.extend(_check_string(line, f"{path}:{index}"))
    return errors


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="UTF-8 text, JSON, or JSONL files")
    parser.add_argument("--tail", type=int, help="inspect only the last N lines of line-oriented files")
    args = parser.parse_args(argv)
    if args.tail is not None and args.tail < 1:
        parser.error("--tail must be at least 1")

    errors: list[str] = []
    for path in args.paths:
        errors.extend(check_file(path, args.tail))
    if errors:
        for error in errors:
            print(error)
        print(f"Found {len(errors)} text issue(s).", file=sys.stderr)
        return 1
    for path in args.paths:
        print(f"OK {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
