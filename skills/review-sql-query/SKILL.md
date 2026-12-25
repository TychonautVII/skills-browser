---
name: review-sql-query
description: Review a SQL query for correctness, performance and readability before it runs against production data.
metadata:
  tags: "sql, data, code-review"
---

# Review a SQL query

Use this skill before a query runs against a production database or a large warehouse table.

## Steps

1. Restate in one sentence what the query should return.
2. Walk through the [review checklist](references/checklist.md).
3. Run `EXPLAIN` on a non-production copy and look for full table scans on large tables.
4. Suggest the smallest change that fixes each problem.

> [!WARNING]
> Never run an `UPDATE` or `DELETE` without a `WHERE` clause that you've checked with a `SELECT` first.
