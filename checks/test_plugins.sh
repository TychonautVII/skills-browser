#!/usr/bin/env bash
# Installs every plugin in .claude-plugin/marketplace.json with the Claude Code,
# GitHub Copilot and Codex command-line tools, and checks that each plugin's
# skills load in each one. Needs no sign-ins: it uses a throwaway home folder
# and never starts a model session.
#
# Usage: checks/test_plugins.sh [claude|copilot|codex ...]   (default: all three)
# Needs the tools on PATH, for example:
#   npm install -g @anthropic-ai/claude-code @github/copilot @openai/codex
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
MARKETPLACE_FILE="$REPO/.claude-plugin/marketplace.json"
TOOLS=("$@")
[ ${#TOOLS[@]} -eq 0 ] && TOOLS=(claude copilot codex)

marketplace=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["name"])' "$MARKETPLACE_FILE")
# Each line: plugin name, then the names its skills give in their frontmatter.
mapfile -t PLUGINS < <(python3 - "$MARKETPLACE_FILE" "$REPO" <<'PY'
import json, sys, pathlib
data = json.load(open(sys.argv[1]))
for entry in data["plugins"]:
    root = pathlib.Path(sys.argv[2]) / entry["source"]
    skills = []
    for skill_md in sorted(root.glob("skills/*/SKILL.md")):
        name = skill_md.parent.name
        for line in skill_md.read_text(encoding="utf-8").splitlines()[1:]:
            if line.strip() == "---":
                break
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip().strip("\"'")
        skills.append(name)
    print(entry["name"], *skills)
PY
)

failures=0
pass() { echo "  PASS $*"; }
fail() { echo "  FAIL $*"; failures=$((failures + 1)); }

for tool in "${TOOLS[@]}"; do
  echo "== $tool"
  if ! command -v "$tool" >/dev/null; then fail "$tool isn't installed"; continue; fi
  # Codex won't set up a home under /tmp, so keep the throwaway homes in the cache folder.
  scratch="${XDG_CACHE_HOME:-$HOME/.cache}/skills-plugin-test"
  mkdir -p "$scratch"
  home=$(mktemp -d "$scratch/$tool.XXXXXX")
  (
    export HOME="$home"
    cd "$home"
    case "$tool" in
      claude)
        claude plugin validate "$REPO" >/dev/null && echo "  marketplace validates"
        claude plugin marketplace add "$REPO" >/dev/null ;;
      copilot) copilot plugin marketplace add "$REPO" >/dev/null ;;
      codex)   codex plugin marketplace add "$REPO" >/dev/null ;;
    esac
  ) || { fail "$tool couldn't add the marketplace"; rm -rf "$home"; continue; }

  for line in "${PLUGINS[@]}"; do
    read -r plugin skills <<<"$line"
    if [ -z "$skills" ]; then fail "$plugin has no skills/*/SKILL.md to check"; continue; fi
    id="$plugin@$marketplace"
    out=$(
      export HOME="$home"
      cd "$home"
      case "$tool" in
        claude)  claude plugin install "$id" >/dev/null && claude plugin details "$plugin" ;;
        copilot) copilot plugin install "$id" >/dev/null && copilot skill list ;;
        codex)   codex plugin add "$id" >/dev/null && codex debug prompt-input "hello" ;;
      esac 2>&1
    ) || { fail "$tool couldn't install $id"; continue; }
    for skill in $skills; do
      # Match the way each tool lists a loaded skill, not just the name anywhere.
      case "$tool" in
        claude)  pattern="^ *Skills \([0-9]+\).*\b$skill\b" ;;
        copilot) pattern="^ +$skill - " ;;
        codex)   pattern="- $plugin:$skill: \(file:" ;;
      esac
      if grep -Eq -- "$pattern" <<<"$out"; then pass "$tool loads $plugin's $skill skill"
      else fail "$tool installed $plugin but doesn't list its $skill skill"; fi
    done
  done
  rm -rf "$home"
done

echo
if [ "$failures" -gt 0 ]; then echo "$failures check(s) failed"; exit 1; fi
echo "All plugin checks passed"
