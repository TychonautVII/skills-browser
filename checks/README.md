# Skill checks

`check_skills.py` checks each skill in [`skills/`](../skills/) against published best practices for Agent Skills. It runs on every push and pull request that touches `skills/` or `checks/`, and you can run it on your own computer for one skill or all of them.

- **Errors** fail the run. Fix them before merging.
- **Warnings** are printed, and show as notes on the files in GitHub. They don't fail the run. A skill can be [allowed to skip a warning](#allowing-a-skill-to-skip-a-warning).

## Running it

With Python 3.11 or later, from the repo's top folder:

```sh
pip install -r checks/requirements.txt

python checks/check_skills.py                  # every skill
python checks/check_skills.py summarize-csv    # one skill, by name
python checks/check_skills.py skills/my-skill  # one skill, by folder
python checks/check_skills.py --strict         # fail on warnings too
python checks/check_skills.py --list           # list the checks
```

Each line of output names the skill, the check and the file:

```text
WARNING summarize-csv [evals-present] skills/summarize-csv/SKILL.md: has no evals/evals.json; add at least 3 test prompts

Checked 1 skill(s): 0 error(s), 1 warning(s)
```

To test the checker itself:

```sh
python -m unittest discover -s checks/tests
```

## What's checked

These checks don't repeat what [`gh skill publish --dry-run`](https://cli.github.com/manual/gh_skill_publish) already covers: SKILL.md exists and its YAML is valid, `name` and `description` are present, the name is lowercase with hyphens, at most 64 characters, and matches its folder, the description is at most 1,024 characters, and the body is under 500 lines. If the frontmatter can't be read at all, the checker stops for that skill and says so.

| Check | Kind | What it catches | Source |
| --- | --- | --- | --- |
| `frontmatter-keys` | Error | Frontmatter keys other than `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools`. claude.ai and the API refuse a skill with any other key, so put your own keys, like `tags`, under `metadata`. | Anthropic's skill-creator validator, Claude Code docs |
| `optional-fields` | Error | `compatibility` over 500 characters, or a `metadata` value that isn't text. Write a list as `"a, b, c"` and quote numbers like `"1.0"`. | Open spec |
| `body-tokens` | Warning | A SKILL.md body over about 5,000 tokens, estimated as characters divided by 4. | Open spec |
| `description-length` | Warning | A description under 80 characters, which is usually too vague for Claude to know when to use the skill. | Our judgment, from Anthropic's examples of vague descriptions |
| `broken-links` | Error | A relative link in SKILL.md to a file that doesn't exist. Web links aren't checked. | Our judgment |
| `nested-references` | Warning | A markdown file linked from SKILL.md that links on to another markdown file in the skill. Claude may only skim files reached that way, so link every reference from SKILL.md. | Anthropic, open spec |
| `table-of-contents` | Warning | A markdown file over 100 lines with no table of contents in its first 20 lines. A `Contents` heading or two links to its own headings counts. | Anthropic |
| `backslash-paths` | Error | File paths written with backslashes, like `scripts\helper.py`, in links or inline code. Code blocks are skipped. | Anthropic |
| `unreferenced-files` | Warning | A file in the skill that SKILL.md, or a file it links to, never mentions, so Claude won't know it's there. Files in `evals/` are skipped. | Our judgment, from Anthropic's advice on unused files |
| `script-compiles` | Error | A Python file under `scripts/` that doesn't compile, or has no docstring at the top saying what it does and how to run it. | Compiling is our judgment; the docstring is from Anthropic's checklist |
| `evals-present` | Warning | No `evals/evals.json`, or fewer than 3 evals in it. | Anthropic |
| `evals-format` | Error | An `evals/evals.json` that doesn't follow the [format below](#evals). | Anthropic's skill-creator |
| `time-sensitive` | Warning | Wording that goes out of date, like "before August 2025" or "as of 2026". Text under an "Old patterns", "Legacy" or "Deprecated" heading, or inside `<details>`, is skipped. | Anthropic |

Sources:

- Anthropic, [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- Open spec, [Agent Skills specification](https://agentskills.io/specification)
- Claude Code docs, [Skills](https://code.claude.com/docs/en/skills)
- Anthropic's skill-creator, in [anthropics/skills](https://github.com/anthropics/skills)

Checks we're holding back for now are in [DEFERRED.md](DEFERRED.md).

## Evals

`evals/evals.json` holds test prompts for a skill, in the format Anthropic's skill-creator uses:

```json
{
  "skill_name": "summarize-csv",
  "evals": [
    {
      "id": 1,
      "prompt": "Summarize evals/files/orders.csv for me",
      "expected_output": "A short profile of the file without printing every row",
      "files": ["evals/files/orders.csv"],
      "expectations": [
        "Reports the row and column counts",
        "Names the columns with missing values"
      ]
    }
  ]
}
```

- `skill_name` matches the skill's `name`.
- Each `id` is a whole number, used once.
- `prompt` and `expected_output` are non-empty text.
- `expectations` is a non-empty list of statements a reviewer can check.
- `files` is optional. Paths are relative to the skill folder and must exist.

## Changing a threshold

Every number and word list is in [`config.toml`](config.toml), under `[settings]`, with a comment on what it does. Change it there and it applies to every skill.

## Allowing a skill to skip a warning

When a warning doesn't make sense for one skill, add a block to the bottom of [`config.toml`](config.toml):

```toml
[[allow]]
skill = "summarize-csv"          # the skill's folder name
check = "unreferenced-files"     # the warning's name, from the table above
reason = "data/sample.csv is only used by the evals"
```

- Add one block per skill and warning.
- `reason` is required, so reviewers can see why.
- Only warnings can be skipped. Errors can't, and the checker stops if you try.
- A misspelled check name stops the checker too, and a skill name that isn't in `skills/` is reported, so the list doesn't go stale quietly.
- Skipped warnings are counted in the summary line, like `2 allowed by config.toml`.
