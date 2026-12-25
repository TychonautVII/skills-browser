# Agent skills

A collection of skills for coding and data agents. Each skill is a folder in [`skills/`](skills/) with a `SKILL.md` file that tells an agent when to use it and what to do.

> [!NOTE]
> These are made-up sample skills, here to show how the browsable site works.

## Skills

| Skill | What it does |
| --- | --- |
| [draft-release-notes](skills/draft-release-notes/SKILL.md) | Release notes from merged pull requests |
| [generate-unit-tests](skills/generate-unit-tests/SKILL.md) | Focused unit tests in the project's style |
| [review-sql-query](skills/review-sql-query/SKILL.md) | Review a query before it hits production |
| [summarize-csv](skills/summarize-csv/SKILL.md) | Profile a CSV without printing it all |
| [triage-bug-report](skills/triage-bug-report/SKILL.md) | Reproduce, find the cause, label severity |
| [write-pr-description](skills/write-pr-description/SKILL.md) | A clear PR description from a diff |

## Adding a skill

1. Make a folder in `skills/` named after the skill, in lowercase with hyphens.
2. Add a `SKILL.md` that starts with frontmatter:

   ```yaml
   ---
   name: review-sql-query
   description: One or two sentences on what the skill does and when to use it.
   tags: [sql, data, code-review]
   ---
   ```

3. Write the instructions below it in plain markdown. Put longer reference material in other `.md` files in the same folder and link to them.

Keep to plain markdown and GitHub-style callouts (`> [!NOTE]`), so the same files read well on GitHub, on the site, and in Confluence.

## The browsable site

**[Browse the skills site](https://tychonautvii.github.io/skills-browser/)**, or go straight to **[Browse skills](https://tychonautvii.github.io/skills-browser/skills/)** to search and filter by tag.

The site is built with [Zensical](https://zensical.org/), the successor to Material for MkDocs, and lives in [`site/`](site/). It rebuilds and publishes to GitHub Pages on every push to `main`.

### Building locally

With Python 3.10 or later:

```sh
cd site
pip install -r requirements.txt
python sync.py && zensical serve     # or: zensical build
```

`sync.py` copies this README and the skills into `site/docs/` before each build, and makes the Browse skills page from each skill's frontmatter. The copies are ignored by git, so the files in `skills/` stay the only source. It uses Python's standard library only, so Zensical is the one dependency.
