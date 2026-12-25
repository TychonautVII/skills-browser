---
name: write-pr-description
description: Write a clear pull request description from a diff, with a before and after summary, how it works, and how to test it.
metadata:
  tags: "git, code-review, writing"
---

# Write a PR description

Use this skill when someone asks for a pull request description, or when you open a pull request yourself.

## Steps

1. Read the full diff and any linked issue.
2. Check the repository for a PR template and follow its headings if there is one.
3. Otherwise start from [the PR template](assets/pr-template.md) and fill in its sections:
   - **Before:** what a user or developer saw before the change.
   - **After:** what they see now.
   - **How:** the approach, in two or three sentences.
4. Add a **Testing** section that lists the commands you ran and what they showed.

## Tips

- Lead with the outcome, not the files touched.
- Link the issue with `Closes #123` so it closes on merge.
