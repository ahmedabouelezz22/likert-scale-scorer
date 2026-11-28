# Likert scale scorer

Score a Likert questionnaire in plain Python: reverse-code the negative items, get the item and subscale means, and see Cronbach's alpha.

This is the small scoring step between "the responses are in a spreadsheet" and "I can report the result". It works for Arabic or English questionnaires alike, because the item names are just the CSV column names. Everything is plain standard library, so a score can be checked by reading one file.

## What it does

- reads a CSV of responses, one row per participant, one column per item
- `recode_reverse()`: flips the items you list (scale 1–5 becomes 6 − x, and the same for any scale length)
- `item_stats()`: n, missing count, mean and standard deviation per item
- `subscale_mean()`: mean of a named group of items
- `cronbach_alpha()`: internal consistency, or `None` when it cannot be computed (fewer than two items, or no variance)
- empty cells count as missing and are left out of the maths instead of being read as zero

## Install

```bash
pip install -e .
```

No dependencies; Python 3.9+.

## Use

```python
from likert_scale_scorer import (
    read_responses, recode_reverse, item_stats, subscale_mean, cronbach_alpha,
)

items = ["q1", "q2", "q3", "q4"]
rows = read_responses("responses.csv", items)

for row in rows:                       # reverse-code the negative item
    row["q4"] = recode_reverse([row["q4"]], scale=5)[0]

item_stats([row["q1"] for row in rows])   # n, missing, mean, sd
subscale_mean(rows, ["q1", "q2"])          # mean of a subscale
cronbach_alpha(rows, items)                # 0.927 on the example file
```

Command line:

```bash
likert-score responses.csv --items q1,q2,q3,q4 --reverse q4
likert-score responses.csv --items "وضوح الإجراءات,سهولة المتابعة" --scale 7
likert-score responses.csv --items q1,q2,q3,q4 \
    --subscale "الوضوح=q1,q2" --subscale "الثقة=q3,q4"
```

The item names are whatever your CSV headers are, Arabic included. `examples/questionnaire.csv` is a made-up six-person questionnaire.

## Tests

```bash
python -m unittest discover -s tests -t .
```

19 tests: reverse coding, missing values, standard deviation, alpha on a known matrix, and the cases where alpha must come back as `None`.

## Scope

- Descriptive statistics and Cronbach's alpha only. No factor analysis, no significance tests, no weighting.
- Missing values are dropped per calculation rather than imputed. If you need imputation, do it before this step and say so in your methods section.
- Alpha assumes the items are continuous enough for it, which is the usual practice for Likert scales but still an assumption worth stating.
- It does not read Excel files. Save the sheet as CSV first.

## License

MIT © 2026 Ahmed Abou Elezz
