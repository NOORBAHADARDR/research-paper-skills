"""Estimate word count for just the abstract text, using whitespace boundaries."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", type=Path, help="UTF-8 plain text containing only the counted fields")
    parser.add_argument("--min-words", type=int, help="journal minimum, replaces house range")
    parser.add_argument("--max-words", type=int, help="journal maximum, replaces house range")
    args = parser.parse_args()
    low, high = args.min_words, args.max_words
    default = low is None and high is None
    if default:
        low, high = 200, 250
    if (low is not None and low < 0) or (high is not None and high <= 0):
        parser.error("Minimum must be nonnegative and maximum must be positive.")
    if low is not None and high is not None and low > high:
        parser.error("Minimum exceeds maximum.")
    try:
        text = args.text.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    if not text.strip() or "\0" in text:
        parser.error("Supply a nonempty plain text abstract.")
    count = len(text.split())
    print(f"Estimated words = {count} (all supplied text, split on whitespace)")
    if low is not None and count < low:
        issue = f"{low - count} below {low}"
    elif high is not None and count > high:
        issue = f"{count - high} above {high}"
    else:
        issue = ""
    if default:
        print("House target 200–250 words (advisory). " + (issue or "Within target."))
    else:
        print("Supplied limits. " + (issue or "Within limits."))
    return int(bool(issue) and not default)


if __name__ == "__main__":
    raise SystemExit(main())
