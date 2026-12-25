---
name: draft-release-notes
description: Draft release notes from merged pull requests, grouped into features, fixes and breaking changes, in plain language for users.
metadata:
  tags: "git, writing, release"
---

# Draft release notes

Use this skill when a release is being cut and someone needs notes for users.

![Pull requests flow into New, Fixed and Breaking changes](assets/release-flow.png)

## Steps

1. List the pull requests merged since the last release tag.
2. Group them under **New**, **Fixed** and **Breaking changes**.
3. Write one line per change, from the user's point of view.
4. Move anything internal, like refactors or CI changes, to a short **Under the hood** list at the end.
