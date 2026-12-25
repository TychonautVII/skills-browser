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
   metadata:
     tags: "sql, data, code-review"
   ---
   ```

   Only the standard keys go at the top level. Anything else, like tags, goes under `metadata` as plain text, and tags are separated by commas.

3. Write the instructions below it in plain markdown, and link to any other files with relative links.

Other files in a skill folder are handled like this, on the site and in Confluence:

| What | Where | Shows up as |
| --- | --- | --- |
| Reference docs | `.md` files anywhere but `scripts/` and `assets/`, like `references/` | Pages of their own, under the skill |
| Images | Any folder | Pictures on the page |
| Scripts, templates and data | `scripts/`, `assets/` and other non-markdown files | Links to the file on GitHub |

Links to other skills, to headings, and back to this README work too. Links to anything else in the repo point to GitHub.

Keep to plain markdown and GitHub-style callouts (`> [!NOTE]`), so the same files read well on GitHub, on the site, and in Confluence.

Before you open a pull request, check your skill with `python checks/check_skills.py your-skill-name`. [Contributing a skill](CONTRIBUTING.md) has the steps, and [checks/README.md](checks/README.md) explains each check.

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

## Publishing to Confluence

The same README and skills can be copied into Confluence Cloud as pages, by [confluence-sync](https://github.com/TychonautVII/confluence-sync), a package in its own private repo that uses [md2conf](https://github.com/hunyadi/md2conf). It works for any markdown; [`confluence/sync.toml`](confluence/sync.toml) sets it up for skills: each `SKILL.md` is its skill's page, `scripts/` and `assets/` stay out, and tags live under `metadata:`. This README becomes the parent page, each skill becomes a page under it, and a skill's other markdown files become pages under that skill. Tags become Confluence labels, and callouts become Confluence info, tip, note and warning boxes.

Every push checks that the pages convert. The workflow needs these settings in the repository's **Settings > Secrets and variables > Actions**. With only the first, it checks the pages; with all of them, it publishes too:

| Name | Kind | Value |
| --- | --- | --- |
| `CONFLUENCE_SYNC_TOKEN` | Secret | A GitHub token that can read the private confluence-sync repo, so the workflow can install it. See [Making the confluence-sync token](#making-the-confluence-sync-token) |
| `CONFLUENCE_API_KEY` | Secret | An Atlassian API token for the account that publishes |
| `CONFLUENCE_DOMAIN` | Variable | Your site, like `yourcompany.atlassian.net` |
| `CONFLUENCE_USER_NAME` | Variable | The email address of that account |
| `CONFLUENCE_SPACE_KEY` | Variable | The key of the space to publish into |
| `CONFLUENCE_ROOT_PAGE` | Variable, optional | The ID of the page to publish under. Without it, pages go under the space's home page |

Then run **Publish to Confluence** from the Actions tab, or push a change to `skills/`.

### Making the confluence-sync token

The workflow installs confluence-sync from its private repo, so it needs a token that can read that repo and nothing else. You make it once, as someone who can read the repo:

1. On GitHub, open your profile picture's menu and choose **Settings**, then **Developer settings** at the bottom of the left-hand list, then **Personal access tokens > Fine-grained tokens**. Or go straight to <https://github.com/settings/personal-access-tokens/new>.
2. Choose **Generate new token**, and fill in:
   - **Token name:** something you'll recognize, like `skills-browser: install confluence-sync`.
   - **Expiration:** up to a year. When it runs out, the workflow stops with a warning that names this secret, and you make a new one the same way.
   - **Resource owner:** the account that owns confluence-sync (TychonautVII).
   - **Repository access:** **Only select repositories**, then pick **confluence-sync** alone.
   - **Permissions:** under **Repositories**, choose **Add permissions**, pick **Contents**, and set it to **Read-only**. GitHub adds **Metadata: Read-only** by itself. Add nothing else.
3. Choose **Generate token**, and copy it. GitHub shows it only once.
4. In this repo, go to **Settings > Secrets and variables > Actions** and choose **New repository secret**. Name it `CONFLUENCE_SYNC_TOKEN`, paste the token, and choose **Add secret**.
5. Go to **Actions > Publish to Confluence** and choose **Run workflow**. The **Install confluence-sync** step should pass, and **Check that every page converts** should run.

The token can only read confluence-sync, so it can't change anything, and GitHub hides it in the workflow's logs. If your organization doesn't allow fine-grained tokens, confluence-sync's [GitHub Actions guide](https://github.com/TychonautVII/confluence-sync/blob/main/docs/github-actions.md) shows how to use a deploy key instead.

Each page starts with a short header that says it's published from GitHub. To change that header, or to add colors and other styling to a page, see [Confluence pages: header and styling](confluence/README.md).

> [!WARNING]
> md2conf matches pages by title, and it overwrites a page whose title matches. Publish into a space or under a parent page set aside for these skills, and keep skill titles unique there.

To try it from your own computer, with the same settings as environment variables, from the root of the repo:

```sh
pip install -r confluence/requirements.txt          # needs read access to the confluence-sync repo
confluence-sync -c confluence/sync.toml check        # converts every page, without connecting
confluence-sync -c confluence/sync.toml publish
```

### Importing pages from Confluence

The same package turns Confluence pages back into markdown, with their child pages, images and attached files:

```sh
confluence-sync -c confluence/sync.toml import https://yourcompany.atlassian.net/wiki/spaces/ENG/pages/123456/Some+page --out skills/
```

The `[import]` part of `confluence/sync.toml` makes each page you name `skills/<name>/SKILL.md`, with a `name` and a `description`, and its child pages pages inside that skill. The description comes from the page's first paragraph, so rewrite it to say when to use the skill. Callouts, status labels, colors and code come back in the forms this repo uses, and other Confluence macros are kept as `csf` blocks. It reads `CONFLUENCE_USER_NAME` and `CONFLUENCE_API_KEY`, and doesn't change anything in Confluence. See [confluence-sync's docs on importing](https://github.com/TychonautVII/confluence-sync/blob/main/docs/importing.md) for the details.

