---
applyTo: "skills/**,.claude/skills/**"
excludeAgent: "coding-agent"
---

# Reviewing agent skills

These are best practices for skills that need judgment to check. `checks/check_skills.py` already enforces the rules a script can test, so don't repeat its findings. Point out where a skill falls short of the practices below, quote the line, and suggest a concrete rewrite.

## Description

- The description must say both what the skill does and when to use it, with the words people actually use for the task. Claude picks a skill from its description alone.
  - Avoid: `description: Helps with documents`
  - Prefer: `description: Extract text and tables from PDF files and fill PDF forms. Use when working with PDFs or when the user mentions forms.`
- Write it in third person. Flag "I can help you..." or "You can use this to...".
- Put every "when to use this" detail in the description, not in the body. The body is only read after the skill is chosen.
- Lean towards a slightly pushy description that names the situations clearly, because agents tend to under-use skills.

## Name

- Flag vague names like `helper`, `utils`, `tools`, `documents`, `data` or `files`.
- Names in the collection should follow one pattern, such as gerunds (`processing-pdfs`) or noun phrases (`pdf-processing`). Flag a new skill that breaks the pattern the others use.

## Body

- Be concise. Flag explanations of things a capable model already knows, like what a PDF is or how to install a library in general.
- Match how strict the instructions are to how fragile the task is: exact commands for fragile, order-sensitive steps, and general guidance where many approaches work.
- Give one default way to do something, with an escape hatch for the exception, instead of a list of equal options.
- Use one term for each concept throughout. Flag a skill that mixes "endpoint", "URL" and "route" for the same thing.
- Examples should be concrete inputs and outputs, not abstract descriptions.
- Multi-step workflows should be numbered steps, with a checklist for long ones and a validate-then-fix loop for quality-critical output.
- Keep detail that only some tasks need in separate files that SKILL.md links to, and say when to read each one.

## Scripts and files

- Scripts should handle errors themselves with clear messages, rather than failing and leaving the agent to work it out.
- Explain any constant or magic number in a comment.
- List every package a script needs, and don't assume it's installed.
- Say clearly whether the agent should run a script or read it as reference.
- Prefer a script for deterministic steps over asking the agent to write the code each time.
- Name files for what they hold, like `form_validation_rules.md`, not `doc2.md`.
- Refer to MCP tools by their full name, like `GitHub:create_issue`.

## Evals

- Eval prompts in `evals/evals.json` should be realistic, substantive tasks, not one-step requests the agent could do without the skill.
- Expectations should be specific statements a reviewer can check, not "works well".

## Not for this review

- Formatting rules such as frontmatter keys, link targets, file length and eval JSON shape. The checks enforce those.
- Personal style preferences that none of the practices above cover.

Sources: Anthropic's skill authoring best practices, the Agent Skills specification, and Anthropic's skill-creator skill.
