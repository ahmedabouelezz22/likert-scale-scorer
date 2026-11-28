"""Command line: score a Likert questionnaire from a CSV export."""

from __future__ import annotations

import argparse
import sys

from .scoring import cronbach_alpha, item_stats, read_responses, recode_reverse, subscale_mean


def _short(text: str, limit: int = 30) -> str:
    """Trim a long item name at a word boundary so it stays readable in a table."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0] or text[: limit - 1]
    return cut + "…"


def _split(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="likert-score",
        description="Score Likert items: reverse coding, item means, subscale means and Cronbach's alpha.",
    )
    parser.add_argument("csv_file")
    parser.add_argument("--items", required=True, help="comma separated item columns, in order")
    parser.add_argument("--reverse", default="", help="comma separated items to reverse-code")
    parser.add_argument("--scale", type=int, default=5, help="number of scale points (default 5)")
    parser.add_argument("--subscale", action="append", default=[],
                        help='name=item1,item2 (repeat for several subscales)')
    args = parser.parse_args(argv)

    items = _split(args.items)
    reverse = _split(args.reverse)
    unknown = [item for item in reverse if item not in items]
    if unknown:
        print("error: --reverse items are not in --items: " + ", ".join(unknown), file=sys.stderr)
        return 2

    try:
        rows = read_responses(args.csv_file, items, args.scale)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not rows:
        print("error: the CSV has no responses", file=sys.stderr)
        return 2

    for item in reverse:
        column = [row[item] for row in rows]
        for row, value in zip(rows, recode_reverse(column, args.scale)):
            row[item] = value

    print(f"{len(rows)} responses, {len(items)} items, scale 1-{args.scale}")
    if reverse:
        print("reverse coded: " + ", ".join(reverse))
    print()
    print(f"{'item':30} {'n':>4} {'missing':>8} {'mean':>7} {'sd':>7}")
    for item in items:
        stats = item_stats([row[item] for row in rows])
        print(f"{_short(item):30} {stats['n']:>4} {stats['missing']:>8} "
              f"{stats['mean']:>7} {stats['sd']:>7}")

    alpha = cronbach_alpha(rows, items)
    print()
    print(f"Cronbach's alpha: {'n/a' if alpha is None else alpha}")

    for spec in args.subscale:
        if "=" not in spec:
            print(f"warning: ignoring --subscale {spec!r}, expected name=item1,item2")
            continue
        name, raw_items = spec.split("=", 1)
        sub_items = _split(raw_items)
        missing = [item for item in sub_items if item not in items]
        if missing:
            print(f"warning: subscale {name} uses unknown items: " + ", ".join(missing))
            continue
        stats = subscale_mean(rows, sub_items)
        sub_alpha = cronbach_alpha(rows, sub_items)
        print(f"{name}: mean {stats['mean']} (n={stats['n']}, sd={stats['sd']}), "
              f"alpha {'n/a' if sub_alpha is None else sub_alpha}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
