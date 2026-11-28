"""Descriptive statistics for Likert scales, in plain Python.

Everything here works on lists of numbers: no numpy, no pandas. Missing
answers are dropped per item, and alpha is computed on the rows where every
item of the scale has an answer (listwise), which is what SPSS does by
default.
"""

from __future__ import annotations

import csv
import math
import statistics

_ARABIC_DIGITS = str.maketrans(
    "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
    "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9",
    "01234567890123456789",
)

LIKERT_WORDS = {
    "أوافق بشدة": 5, "أوافق": 4, "محايد": 3, "لا أوافق": 2, "لا أوافق بشدة": 1,
    "موافق بشدة": 5, "موافق": 4, "غير موافق": 2, "غير موافق بشدة": 1,
    "strongly agree": 5, "agree": 4, "neutral": 3, "disagree": 2, "strongly disagree": 1,
}


def to_number(value: str, scale: int = 5) -> float | None:
    """Read a cell as a number, or as a Likert word mapped onto `scale`."""
    text = (value or "").translate(_ARABIC_DIGITS).strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        word = LIKERT_WORDS.get(text.lower()) or LIKERT_WORDS.get(text)
        if word is None:
            return None
        return float(word) if scale == 5 else float(round((word - 1) * (scale - 1) / 4 + 1, 2))
    return number if 1 <= number <= scale else None


def read_responses(path: str, items: list[str], scale: int = 5) -> list[dict[str, float | None]]:
    """Read the item columns of a CSV into rows of numbers (None when missing)."""
    rows: list[dict[str, float | None]] = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = list(reader.fieldnames or [])
        missing = [item for item in items if item not in headers]
        if missing:
            raise ValueError("these item columns are not in the CSV: " + ", ".join(missing))
        for row in reader:
            rows.append({item: to_number(row.get(item, ""), scale) for item in items})
    return rows


def recode_reverse(values: list[float | None], scale: int = 5) -> list[float | None]:
    """Flip an item that is worded the other way: 1 <-> scale, 2 <-> scale - 1, ..."""
    return [None if value is None else (scale + 1 - value) for value in values]


def _clean(values: list[float | None]) -> list[float]:
    return [value for value in values if value is not None]


def item_stats(values: list[float | None]) -> dict[str, float]:
    """Answers, missing, mean and standard deviation for one item."""
    clean = _clean(values)
    if not clean:
        return {"n": 0, "missing": len(values), "mean": 0.0, "sd": 0.0}
    return {
        "n": len(clean),
        "missing": len(values) - len(clean),
        "mean": round(statistics.fmean(clean), 3),
        "sd": round(statistics.stdev(clean), 3) if len(clean) > 1 else 0.0,
    }


def subscale_mean(rows: list[dict[str, float | None]], items: list[str]) -> dict[str, float]:
    """Average of the items for each respondent who answered them all."""
    scores: list[float] = []
    for row in rows:
        answers = [row.get(item) for item in items]
        if all(answer is not None for answer in answers):
            scores.append(sum(answers) / len(answers))
    if not scores:
        return {"n": 0, "mean": 0.0, "sd": 0.0}
    return {
        "n": len(scores),
        "mean": round(statistics.fmean(scores), 3),
        "sd": round(statistics.stdev(scores), 3) if len(scores) > 1 else 0.0,
    }


def cronbach_alpha(rows: list[dict[str, float | None]], items: list[str]) -> float | None:
    """Cronbach's alpha for one set of items (listwise deletion).

    Returns None when fewer than two items have data or when the total score
    has no variance.
    """
    complete = [
        [row[item] for item in items]
        for row in rows
        if all(row.get(item) is not None for item in items)
    ]
    if len(items) < 2 or len(complete) < 2:
        return None
    item_variances = []
    for position in range(len(items)):
        column = [row[position] for row in complete]
        item_variances.append(statistics.variance(column))
    totals = [sum(row) for row in complete]
    total_variance = statistics.variance(totals)
    if total_variance == 0:
        return None
    k = len(items)
    alpha = (k / (k - 1)) * (1 - (sum(item_variances) / total_variance))
    if math.isnan(alpha):
        return None
    return round(alpha, 3)
