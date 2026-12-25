---
name: summarize-csv
description: Profile a CSV file and summarize its shape, column types, missing values and anything unusual, without printing the whole table.
metadata:
  tags: "data, python, analysis"
---

# Summarize a CSV file

Use this skill when you're handed a CSV and need to understand it before doing anything else.

## Steps

1. Print the file size and the first five lines, so you see the delimiter and header.
2. Load it with Python and report:
   - row and column counts
   - each column's inferred type
   - the share of missing values per column
3. Point out anything surprising, like a numeric column stored as text or duplicate IDs.

Or run [`scripts/profile_csv.py`](scripts/profile_csv.py), which prints the same profile:

```sh
python scripts/profile_csv.py data.csv
```

The core of it:

```python
import pandas as pd

df = pd.read_csv(path)
print(df.shape)
print(df.dtypes)
print(df.isna().mean().round(3))
```

> [!NOTE]
> Never print the whole table. Print summaries and a few sample rows instead.
