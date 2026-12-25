# Deferred checks

Checks we reviewed and chose not to build yet. Each could be added to `check_skills.py` as a warning, with its word list in `config.toml` so it can be tuned. Until then, Copilot code review looks for all three, from [`.github/instructions/skills-review.instructions.md`](../.github/instructions/skills-review.instructions.md).

## Description says when to use the skill

- **Would catch:** a description with no trigger phrase, like "Use when", "Use this when" or "when the user".
- **Why it matters:** Claude picks a skill from its description alone, so the description should say both what the skill does and when to use it.
- **Source:** Anthropic, [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), and the [open spec](https://agentskills.io/specification).
- **Note:** none of the six sample skills would pass today.

## Description is in third person

- **Would catch:** a description that uses "I", "you" or "your", like "I can help you process Excel files".
- **Why it matters:** the description is placed in Claude's instructions, and a mixed point of view makes it harder for Claude to pick the right skill.
- **Source:** Anthropic, [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).

## Skill name isn't vague

- **Would catch:** a name like `helper`, `utils`, `tools`, `documents`, `data` or `files`.
- **Why it matters:** a vague name doesn't tell Claude or people what the skill does.
- **Source:** Anthropic, [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).
