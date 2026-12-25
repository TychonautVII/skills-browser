# Future resources

Skills are the one kind of agent context this repo holds today. This page describes the other kinds a repo like this could hold, where each one lives in Claude Code, GitHub Copilot and Codex, how people find and install it, and what checks we could add for it.

> [!NOTE]
> Researched on 2026-12-25 from each tool's own docs, listed under [Sources](#sources). These formats change quickly, so check a source before building on it.

## Contents

- [At a glance](#at-a-glance)
- [Distribution: one marketplace for three tools](#distribution-one-marketplace-for-three-tools)
- [Plugins and marketplaces](#plugins-and-marketplaces)
- [MCP servers](#mcp-servers)
- [Agents](#agents)
- [Hooks and guardrails](#hooks-and-guardrails)
- [Shared instructions](#shared-instructions)
- [Prompt files and commands](#prompt-files-and-commands)
- [Claude Code only](#claude-code-only)
- [Suggested order](#suggested-order)
- [Sources](#sources)

## At a glance

| Resource | Claude Code | GitHub Copilot | Codex | Works across tools? |
| --- | --- | --- | --- | --- |
| Skills | `.claude/skills/` | `.github/skills/`, `.claude/skills/` or `.agents/skills/` | `.agents/skills/` | Yes, same `SKILL.md` format |
| Plugins | `.claude-plugin/plugin.json` | Agent Plugins 1.0, or Claude's format | `.codex-plugin/plugin.json`, Claude's format or Agent Plugins 1.0 | Mostly, see below |
| MCP servers | `.mcp.json` | `mcp.json`, path varies by editor | `.codex/config.toml` | Same protocol, different config files |
| Agents | `.claude/agents/*.md` | `.github/agents/*.md` | `.codex/agents/*.toml` | No, three formats |
| Hooks | `.claude/settings.json` | `.github/hooks/*.json` | `.codex/hooks.json` | No, similar ideas, different events |
| Instructions | `CLAUDE.md`, reported to fall back to `AGENTS.md` | `.github/copilot-instructions.md`, `AGENTS.md` | `AGENTS.md` | Mostly, through `AGENTS.md` |

## Distribution: one marketplace for three tools

The most useful finding: Claude Code's marketplace file, `.claude-plugin/marketplace.json`, is also read by Copilot CLI and by Codex's import from GitHub. So one marketplace file in this repo could serve all three tools:

- **Claude Code:** `claude plugin marketplace add TychonautVII/skills-browser`, then `claude plugin install <plugin>@<marketplace>`.
- **Copilot CLI:** `copilot plugin marketplace add TychonautVII/skills-browser`, then `copilot plugin install <plugin>@<marketplace>`.
- **Codex:** a workspace admin imports the repo under Admin > Plugins > Import marketplace. It then syncs daily, and the admin chooses which roles get each plugin.

Skills alone keep their current route: `gh skill install TychonautVII/skills-browser` installs into Claude Code, Copilot, Codex, Cursor and many other agents, and `gh skill search` finds skills across GitHub.

[Agent Plugins 1.0](#agent-plugins-10) is a second, vendor-neutral plugin format. Claude Code isn't listed as supporting it yet, so for now each plugin would carry both manifests over the same `skills/` folder.

## Plugins and marketplaces

**What it is:** one installable package that bundles skills with MCP servers, agents, hooks and other resources. A marketplace is a file that lists plugins and where to fetch each one.

**Where it lives:**

- **Claude Code:** `.claude-plugin/plugin.json` in the plugin folder, with `skills/`, `agents/`, `hooks/hooks.json`, `.mcp.json` and the [Claude Code only](#claude-code-only) folders beside it. The marketplace is `.claude-plugin/marketplace.json` at the repo root. A plugin doesn't load a `CLAUDE.md`, so instructions have to be written as skills.
- **Copilot:** an Agent Plugins 1.0 package, with Copilot's own parts under `com.github.copilot/` (`agents/`, `commands/`, `rules/`, `hooks/hooks.json`, `lsp.json`). Its own marketplace goes in `.github/plugin/`, and it also reads Claude's `.claude-plugin/` files.
- **Codex:** `.codex-plugin/plugin.json` for its own plugins. Its marketplace import reads `.agents/plugins/marketplace.json` or `.claude-plugin/marketplace.json`, and entries can point to Codex, Claude or Agent Plugins 1.0 packages.

**Searching:** `/plugin` in Claude Code and Copilot CLI browses added marketplaces, and `copilot plugin marketplace browse <name>` lists one. In Codex, members see the imported plugins an admin has made available to their role.

**Checks we could add:**

- Run `claude plugin validate .` in CI. It checks JSON syntax, required fields, plugin names, `..` in paths, and each plugin's `plugin.json`. It needs the Claude Code CLI installed in the workflow.
- Check each `plugin.json` against the published Agent Plugins schema.
- Check that each marketplace entry's name matches the name in its `plugin.json`, since that mismatch is the most common install failure Anthropic's docs list.
- Check that every plugin folder a marketplace entry points to exists.

### Agent Plugins 1.0

An open package format released on 2026-08-06, developed by Amazon, Cursor, Microsoft, OpenAI and Vercel. ChatGPT and Codex, Cursor, GitHub Copilot, Kiro and VS Code support it.

- A plugin is a folder with `plugin.json` at its root, `skills/` and `mcp.json`.
- Only skills and MCP servers are portable in 1.0. Agents, commands, hooks and rules go in a vendor folder like `com.github.copilot/`, which other tools ignore.
- Marketplaces aren't part of the format. Each tool handles distribution.

## MCP servers

**What it is:** a server that gives an agent tools from another system, like a database, Jira or an internal API. The protocol is the same in every tool. Only the config file differs.

**Where it lives:**

- **Claude Code:** `.mcp.json` in the project, or a plugin's `.mcp.json`. Added with `claude mcp add`.
- **Copilot:** `mcp.json`, whose path depends on the editor, plus MCP settings on the repo in GitHub. Copilot code review can use the repo's MCP servers too.
- **Codex:** `[mcp_servers.<name>]` tables in `~/.codex/config.toml`, or in `.codex/config.toml` for a trusted project. Added with `codex mcp add <name> -- <command>`.
- **Agent Plugins 1.0:** `mcp.json` in the plugin, which makes a plugin the one way to ship the same server config to every tool.

**Searching:** the official MCP Registry is a public catalog of server metadata that marketplaces and tools pull from. It's in preview and holds public servers only, so a team's internal servers would need a private registry that follows the same API.

**Checks we could add:**

- Tokens and passwords come from environment variables, never written into the config.
- Packages run through `npx` or `uvx` are pinned to a version.
- Remote servers use `https://`.
- Every server is on an approved list kept in this repo.

## Agents

**What it is:** a specialist helper with its own instructions and tools that the main agent hands a task to, like a security reviewer or a test runner. Codex and Claude call them subagents. Copilot calls them custom agents.

**Where it lives:**

- **Claude Code:** one markdown file per agent in `.claude/agents/`, or `agents/` in a plugin. Frontmatter holds `name`, `description`, `model`, `tools` and more, and the body is the agent's instructions.
- **Copilot:** one markdown file per agent in `.github/agents/`, or `com.github.copilot/agents/*.agent.md` in a plugin. Works in VS Code, Copilot CLI and the cloud agent.
- **Codex:** one TOML file per agent in `.codex/agents/`, with `name`, `description` and `developer_instructions` required. It can't change sandbox, approval or MCP settings.

**Searching and installing:** through plugins, in all three tools. There's no agent-only installer like `gh skill`.

**Reuse:** the three formats differ, so we'd keep one source file per agent and generate each tool's copy from it. Agent Plugins 1.0 doesn't cover agents yet.

**Checks we could add:**

- Every agent has a name and a description that says when to hand work to it.
- Every agent lists the tools it may use, so none gets everything by default.
- The generated copies match their source.

## Hooks and guardrails

**What it is:** a command that runs automatically at a point in the agent's work, like before a tool runs or after a file is edited. Guardrails are hooks that block something, like edits to secrets files or destructive shell commands.

**Where it lives:**

- **Claude Code:** the `hooks` section of `.claude/settings.json`, or `hooks/hooks.json` in a plugin. Events include `PreToolUse`, `PostToolUse` and `SessionStart`. Plugin hooks run from the moment the plugin loads, not only when one of its skills runs.
- **Copilot:** `.github/hooks/*.json`, supported in Copilot CLI and the cloud agent and in preview in VS Code. In a plugin, `com.github.copilot/hooks/hooks.json`.
- **Codex:** `.codex/hooks.json` for a trusted project, or `hooks/hooks.json` in a plugin. Events include `PreToolUse`, `PermissionRequest`, `PostToolUse` and `SessionStart`. Codex asks people to review and trust a hook before it runs.

**Searching and installing:** through plugins. A hook changes what the agent can do on someone's machine, so it should get the closest review of anything in this repo.

**Reuse:** the hook files differ, but a guardrail's logic can live in one script that each tool's hook file calls.

**Checks we could add:**

- Every script a hook calls exists and is executable.
- Every hook has a test that feeds it a sample event and checks that it allows or blocks as intended.
- Matchers are valid patterns, and blocking hooks exit with the code each tool expects.

## Shared instructions

**What it is:** standing rules for a repo, like coding standards or how to run tests.

**Where it lives:** `AGENTS.md` at the repo root works in Codex and Copilot, and Claude Code is reported to fall back to it when there's no `CLAUDE.md`. Copilot also reads `.github/copilot-instructions.md` and `.github/instructions/*.instructions.md`, which this repo uses for skill reviews.

**Distribution:** these files live in each repo that uses them, so a central repo can't install them. To share rules across many repos, write them as a skill, or as a template that teams copy into their own `AGENTS.md`.

## Prompt files and commands

**What it is:** a saved prompt someone runs by name, like `/write-release-notes`.

- **Claude Code:** commands are the older format. Skills run by name the same way and replace them for new work.
- **Copilot:** `.github/prompts/*.prompt.md`, in VS Code only.

Since a skill does the same job everywhere, this repo would write these as skills.

## Claude Code only

Claude Code plugins can also ship these. Other tools ignore them.

| Resource | What it does | Lives in the plugin at |
| --- | --- | --- |
| Executables | Puts a command-line tool on the agent's path while the plugin is on, so a skill can call it without anyone installing it. Plugins with this folder don't install on claude.ai or in Cowork. | `bin/` |
| Language servers | Code navigation and errors for a language, like an in-house config format. The server program itself must already be installed. | `.lsp.json` |
| Monitors | Background commands, like tailing a log, whose output reaches Claude as notifications. | `monitors/monitors.json` |
| Workflows | JavaScript scripts that run several agents in a set pattern, like auditing every route in parallel. | `workflows/` |
| Output styles | Change how Claude writes its replies, like a terse or a teaching style. | `output-styles/` |
| Channels | Let an outside chat app send messages into a session, through one of the plugin's MCP servers. | `channels` in `plugin.json` |
| Install-time settings | Ask each user for values like an API URL or token when they install, with tokens kept in a secure store. | `userConfig` in `plugin.json` |
| Themes | Color schemes for the Claude Code interface. | `themes/` |

Executables and language servers would help a team the most. The rest are worth adding when a specific need comes up.

## Suggested order

1. **Plugins and a marketplace** around the existing skills, since one marketplace file reaches Claude Code, Copilot and Codex.
2. **MCP server configs** inside those plugins, since Agent Plugins 1.0 makes them portable.
3. **Agents**, generated from one source per agent.
4. **Hooks and guardrails** last, since they're the least portable and need the most review.

The [audit-skill-checks](.claude/skills/audit-skill-checks/SKILL.md) skill could take on these sources too, once we add checks for them.

## Sources

- Claude Code: [Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces), [Add components to a plugin](https://code.claude.com/docs/en/plugins/components), [Skills](https://code.claude.com/docs/en/skills)
- GitHub Copilot: [Customization cheat sheet](https://docs.github.com/en/copilot/reference/customization-cheat-sheet), [Plugin and marketplace reference](https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference), [CLI plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference), [Adding agent skills](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills)
- GitHub CLI: [gh skill install](https://cli.github.com/manual/gh_skill_install), and the list of supported agents in the [CLI source](https://github.com/cli/cli/blob/trunk/internal/skills/registry/registry.go)
- Codex: [Customization](https://learn.chatgpt.com/docs/customization/overview), [Subagents](https://learn.chatgpt.com/codex/agent-configuration/subagents), [Hooks](https://learn.chatgpt.com/codex/hooks), [MCP](https://learn.chatgpt.com/codex/extend/mcp), [Import and sync plugins from GitHub](https://learn.chatgpt.com/docs/enterprise/plugin-management)
- Agent Plugins 1.0: [announcement](https://aaif.io/blog/from-skills-and-tools-to-portable-agent-plugins), [Vercel changelog](https://vercel.com/changelog/introducing-agent-plugins-1-0-0)
- MCP: [The MCP Registry](https://modelcontextprotocol.io/registry/about)
- Claude Code and `AGENTS.md`: [InfoWorld report](https://infoworld.com/article/4224410/claude-code-now-also-accepts-instructions-in-openais-agents-md-format.html)
