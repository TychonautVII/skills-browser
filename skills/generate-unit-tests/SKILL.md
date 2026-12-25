---
name: generate-unit-tests
description: Write focused unit tests for a function or module, covering the normal case, edge cases and failures, in the project's existing test style.
metadata:
  tags: "testing, python, code-review"
---

# Generate unit tests

Use this skill when code needs tests, or before changing code that has none.

## Steps

1. Find the project's existing tests and copy their style, framework and naming.
2. List the cases before writing code: the normal path, edge cases, and expected failures.
3. Write one test per case, with a name that says what it checks.
4. For code that builds SQL, also run the [SQL review steps](../review-sql-query/SKILL.md#steps).
5. Run the tests and make sure each one fails if you break the code it covers.
