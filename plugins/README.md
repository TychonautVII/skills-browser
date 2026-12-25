# Plugins

A plugin packages skills, and later MCP servers, agents and hooks, so people can install them in one step. This folder holds the plugins, and [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) at the repo's top lists them.

Claude Code, GitHub Copilot CLI and Codex all read that one marketplace file, so the same plugins install in all three. For now there's one plugin, [`skills-browser-smoke-test`](skills-browser-smoke-test/), with one skill that replies with a fixed line. It's here to prove the path works before we add real plugins.

## Layout

```text
.claude-plugin/marketplace.json             # the catalog all three tools read
plugins/<plugin>/
├── .claude-plugin/plugin.json              # Claude Code's manifest
├── plugin.json                             # Agent Plugins 1.0 manifest, read first by Copilot
└── skills/<skill>/SKILL.md                 # the skills, checked by checks/check_skills.py
```

Keep `name`, `version` and `description` the same in both manifests, and the plugin's `name` the same as its entry in `marketplace.json`.

## Installing

From GitHub, once a plugin is on `main`:

| Tool | Add the marketplace | Install the plugin |
| --- | --- | --- |
| Claude Code | `claude plugin marketplace add TychonautVII/skills-browser` | `claude plugin install skills-browser-smoke-test@skills-browser` |
| Copilot CLI | `copilot plugin marketplace add TychonautVII/skills-browser` | `copilot plugin install skills-browser-smoke-test@skills-browser` |
| Codex CLI | `codex plugin marketplace add TychonautVII/skills-browser` | `codex plugin add skills-browser-smoke-test@skills-browser` |

To try a branch, add `#branch-name` to the repo for Claude Code and Copilot, like `TychonautVII/skills-browser#test-plugin`, and `@branch-name` for Codex. To try your own changes, give the path to your clone instead. In ChatGPT's Codex for a whole workspace, an admin imports the repo under **Admin > Plugins > Import marketplace** instead.

## Testing

### Automatically, with no sign-in

[`checks/test_plugins.sh`](../checks/test_plugins.sh) adds the marketplace to each tool in a throwaway home folder, installs every plugin, and checks that each skill shows up the way that tool lists loaded skills. It never starts a model session, so it needs no account or API key.

```sh
npm install -g @anthropic-ai/claude-code @github/copilot @openai/codex
checks/test_plugins.sh                # all three tools
checks/test_plugins.sh copilot        # one tool
```

| Tool | What the script runs | What counts as loaded |
| --- | --- | --- |
| Claude Code | `claude plugin validate`, then `claude plugin details` | The skill is in the plugin's Skills line |
| Copilot CLI | `copilot skill list` | The skill is under Plugin skills |
| Codex CLI | `codex debug prompt-input` | The skill is in the list of skills Codex gives the model |

The [Check plugins](../.github/workflows/plugin-checks.yml) workflow runs the script for each tool on every change to `plugins/` or the marketplace, with pinned tool versions. It also runs weekly with the latest versions, so a tool update that breaks a plugin shows up before people hit it.

The tools don't all react to a broken skill the same way. With unreadable frontmatter, Claude Code still loads the skill under its folder name, while Copilot and Codex drop it. That's why the script checks each tool separately, and why `checks/check_skills.py` treats unreadable frontmatter as an error.

### By hand, in a real session

The script proves a skill loads, not that an agent picks it. To check that, sign in to each tool, install the plugin as above, start a session and ask:

> Run the plugin smoke test.

The reply should be exactly `skills-browser plugin smoke test: OK`. In Claude Code you can also run it directly as `/skills-browser-smoke-test:plugin-smoke-test`.

## What we found

Tested on 2026-12-25 with Claude Code 2.1.358, Copilot CLI 1.0.129 and Codex CLI 0.180.0:

- All three added the marketplace from a local folder and from this GitHub repo's branch, and installed the plugin, without signing in.
- Copilot and Codex loaded the plugin even with only Claude's `.claude-plugin/plugin.json`. We keep the root `plugin.json` too, because Copilot reads it first and it's the vendor-neutral format.
- From a local marketplace, Claude Code and Copilot read the plugin in place, so edits show up in the next session. Codex copies it into its own cache on install, so reinstall it after an edit.
- Codex names plugin skills `<plugin>:<skill>`, so this one is `skills-browser-smoke-test:plugin-smoke-test` there.

Only skills are tested so far. Before adding MCP servers, agents or hooks to a plugin, add a check for each to `checks/test_plugins.sh`, since [future_resources.md](../future_resources.md) explains that those carry over between tools less reliably.
