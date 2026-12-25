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

Keep to plain markdown and GitHub-style callouts (`> [!NOTE]`), so the same files read well on GitHub, on both sites, and in Confluence.

## The browsable site

The same markdown is published two ways, so you can compare them:

- **[Starlight site](https://tychonautvii.github.io/skills-browser/starlight/)**: built with Astro Starlight, using Node. Source in [`sites/starlight`](sites/starlight/).
- **[Zensical site](https://tychonautvii.github.io/skills-browser/zensical/)**: built with Zensical, the successor to Material for MkDocs, using Python. Source in [`sites/zensical`](sites/zensical/).

To jump straight to the search and tag filters, open **Browse skills** on either site: [Starlight](https://tychonautvii.github.io/skills-browser/starlight/skills/) or [Zensical](https://tychonautvii.github.io/skills-browser/zensical/skills/).

Each has a "Browse skills" page with a search box and tag filters, plus full-text search across every page. Both sites rebuild and publish to GitHub Pages on every push to `main`.

### Building locally

Starlight, with Node 22 or later:

```sh
cd sites/starlight
npm ci
npm run dev      # or: npm run build
```

Zensical, with Python 3.10 or later:

```sh
cd sites/zensical
pip install -r requirements.txt
python sync.py && zensical serve     # or: zensical build
```

Each site has a small sync script that copies this README and the skills into the site's own content folder before it builds. The copies are ignored by git, so the files in `skills/` stay the only source.
