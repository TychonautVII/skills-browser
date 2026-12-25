# Contributing a skill

1. Make a folder in `skills/` named after the skill, in lowercase with hyphens. See [Adding a skill](README.md#adding-a-skill) for the layout and frontmatter.
2. Put any keys of your own, like `tags`, under `metadata`, with text values:

   ```yaml
   ---
   name: review-sql-query
   description: Review a SQL query for correctness and performance. Use before a query runs against production data.
   metadata:
     tags: "sql, data, code-review"
   ---
   ```

3. Add `evals/evals.json` with at least 3 test prompts. The format is in [checks/README.md](checks/README.md#evals).
4. Run the checks against your skill, from the repo's top folder, with Python 3.11 or later:

   ```sh
   pip install -r checks/requirements.txt
   python checks/check_skills.py your-skill-name
   ```

   Fix every error. Fix warnings too where you can.
5. Open a pull request. The same checks run on it, and any error fails the run. If Copilot code review is on for the repo, it also reviews the skill against the practices in [`.github/instructions/skills-review.instructions.md`](.github/instructions/skills-review.instructions.md), which need judgment rather than a script.

## When a warning doesn't fit your skill

Add a block to the bottom of [`checks/config.toml`](checks/config.toml) that names your skill, the warning and why:

```toml
[[allow]]
skill = "your-skill-name"
check = "unreferenced-files"
reason = "data/sample.csv is only used by the evals"
```

Errors can't be skipped this way. What each check looks for, and why, is in [checks/README.md](checks/README.md).

## Optional: the GitHub CLI's checks

If your GitHub CLI has the `gh skill` command, `gh skill publish --dry-run` checks the basics our checks leave to it, like the name format and that the name matches the folder.
