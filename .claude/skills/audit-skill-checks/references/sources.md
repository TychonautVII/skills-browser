# Sources for skill best practices

Last reviewed: 2026-12-25

Primary sources only. Add a source here once the user agrees it belongs.

| Source | Link | What to read it for |
| --- | --- | --- |
| Anthropic, Skill authoring best practices | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices | Name and description rules, conciseness, progressive disclosure, reference depth, tables of contents, paths, time-sensitive wording, scripts, evals, and the checklist at the end |
| Agent Skills specification | https://agentskills.io/specification | Required and optional frontmatter fields and their limits, folder layout, token and line budgets, file references |
| Claude Code docs, Skills | https://code.claude.com/docs/en/skills | Which frontmatter keys claude.ai and the API accept, listing truncation limits, size limits, how to test a skill |
| Anthropic's skill-creator skill | https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md | How Anthropic writes descriptions and evals |
| skill-creator's validator | https://github.com/anthropics/skills/blob/main/skills/skill-creator/scripts/quick_validate.py | The frontmatter rules Anthropic enforces |
| skill-creator's eval format | https://github.com/anthropics/skills/blob/main/skills/skill-creator/references/schemas.md | The `evals/evals.json` format our `evals-format` check follows |
| skills-ref validator | https://github.com/agentskills/agentskills/blob/main/skills-ref/src/skills_ref/validator.py | The spec's own reference validator |
| GitHub CLI, gh skill publish | https://cli.github.com/manual/gh_skill_publish | What `gh skill publish --dry-run` checks, so our checks don't repeat it |
| GitHub CLI source for gh skill publish | https://github.com/cli/cli/blob/trunk/pkg/cmd/skills/publish/publish.go | The exact rules behind that list |
| GitHub Docs, Customizing Copilot code review | https://docs.github.com/en/copilot/tutorials/customize-code-review | How to write `.github/instructions/*.instructions.md` so Copilot follows it |
