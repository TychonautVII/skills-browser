#!/usr/bin/env python3
"""Check skills in this repo against Agent Skills best practices.

Usage:
    python checks/check_skills.py                 # every skill in skills/, .claude/skills/ and plugins/
    python checks/check_skills.py summarize-csv   # one skill, by name
    python checks/check_skills.py skills/a skills/b
    python checks/check_skills.py --list          # what each check does

Errors fail the run (exit code 1). Warnings are printed and don't fail it,
unless you pass --strict. Thresholds, word lists and the per-skill allowlist
for warnings live in checks/config.toml. See checks/README.md.

`gh skill publish --dry-run` already checks the basics (SKILL.md exists, the
YAML parses, name and description are present and well formed, the name
matches its folder, description length, body under 500 lines), so these
checks don't repeat them.

Needs Python 3.11+ and PyYAML.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DEFAULT_CONFIG = HERE / "config.toml"
# Folders whose subfolders are skills. skills/ is the collection; .claude/skills/
# holds skills for working on this repo, like the one that audits these checks;
# plugins/<plugin>/skills/ holds the skills each plugin ships.
SKILL_ROOTS = [REPO / "skills", REPO / ".claude" / "skills", *sorted(REPO.glob("plugins/*/skills"))]

ERROR, WARNING = "error", "warning"

BP = "https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices"
SPEC = "https://agentskills.io/specification"
SKILL_CREATOR = "https://github.com/anthropics/skills/blob/main/skills/skill-creator"


@dataclass(frozen=True)
class Check:
    severity: str
    summary: str
    fix: str     # one line on how to fix it
    source: str  # where the practice comes from


# Check name -> Check. Names are what the allowlist uses.
CHECKS = {
    "frontmatter-keys": Check(
        ERROR, "Frontmatter uses only the standard keys",
        "Move your own keys, like tags, under metadata as text values",
        f"{SKILL_CREATOR}/scripts/quick_validate.py"),
    "optional-fields": Check(
        ERROR, "compatibility is short enough and metadata values are plain text",
        'Quote metadata values, write lists as "a, b, c", and shorten compatibility',
        f"{SPEC}#metadata-field"),
    "body-tokens": Check(
        WARNING, "SKILL.md body is under the token budget",
        "Move detailed material into reference files and link them from SKILL.md",
        f"{SPEC}#progressive-disclosure"),
    "description-length": Check(
        WARNING, "Description is long enough to say what the skill does",
        "Say what the skill does and when to use it, with the key terms people use",
        f"{BP}#writing-effective-descriptions"),
    "broken-links": Check(
        ERROR, "Relative links in SKILL.md point to files that exist",
        "Fix the path, relative to the skill folder, or add the missing file",
        f"{SPEC}#file-references"),
    "nested-references": Check(
        WARNING, "Files linked from SKILL.md don't link on to more markdown files",
        "Link every reference file straight from SKILL.md",
        f"{BP}#avoid-deeply-nested-references"),
    "table-of-contents": Check(
        WARNING, "Long markdown files start with a table of contents",
        "Add a Contents section near the top that lists the file's sections",
        f"{BP}#structure-longer-reference-files-with-table-of-contents"),
    "backslash-paths": Check(
        ERROR, "File paths use forward slashes",
        "Write paths with forward slashes, like scripts/helper.py",
        f"{BP}#avoid-windows-style-paths"),
    "unreferenced-files": Check(
        WARNING, "Every file in the skill is mentioned by SKILL.md",
        "Say in SKILL.md when to read or run the file, or delete it",
        f"{BP}#observe-how-claude-navigates-skills"),
    "script-compiles": Check(
        ERROR, "Python scripts compile and have a docstring",
        "Fix the syntax error, and start the script with a docstring saying what it does and how to run it",
        f"{BP}#checklist-for-effective-skills"),
    "evals-present": Check(
        WARNING, "evals/evals.json exists with enough evals",
        "Add evals/evals.json with at least 3 realistic prompts; see checks/README.md#evals",
        f"{BP}#build-evaluations-first"),
    "evals-format": Check(
        ERROR, "evals/evals.json follows the skill-creator format",
        "Match the format in checks/README.md#evals",
        f"{SKILL_CREATOR}/references/schemas.md"),
    "time-sensitive": Check(
        WARNING, "No wording that goes out of date",
        "State the current way, and move history under an Old patterns heading",
        f"{BP}#avoid-time-sensitive-information"),
}

DEFAULTS = {
    "allowed_keys": ["name", "description", "license", "compatibility", "metadata", "allowed-tools"],
    "max_compatibility_chars": 500,
    "max_body_tokens": 5000,
    "chars_per_token": 4,
    "min_description_chars": 80,
    "toc_min_lines": 100,
    "toc_search_lines": 20,
    "min_evals": 3,
    "time_sensitive_patterns": [],
    "time_sensitive_skip_headings": "",
}

FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})")
LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)")
REF_LINK = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)", re.M)
HTML_LINK = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""", re.I)
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
BACKSLASH_PATH = re.compile(r"^(?:[A-Za-z]:)?\\?[\w.~-]+(?:\\[\w.~-]+)+\\?$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
TOC_HEADING = re.compile(r"^#{1,6}\s*(table of )?contents\b", re.I)
TOC_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\[[^\]]+\]\(#")
SKIP_PARTS = {"__pycache__"}


@dataclass
class Finding:
    skill: str
    check: str
    severity: str
    message: str
    path: Path


@dataclass
class Skill:
    name: str
    dir: Path
    frontmatter: dict = field(default_factory=dict)
    body: str = ""
    body_line: int = 1  # line number in SKILL.md where the body starts


# ---------- config ----------

def load_config(path: Path) -> tuple[dict, dict[tuple[str, str], str]]:
    """Return (settings, allowlist). The allowlist maps (skill, check) to its reason."""
    settings = dict(DEFAULTS)
    allow: dict[tuple[str, str], str] = {}
    if not path.exists():
        return settings, allow
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    for key, value in data.get("settings", {}).items():
        if key not in DEFAULTS:
            raise SystemExit(f"{path}: unknown setting '{key}'")
        settings[key] = value
    for i, entry in enumerate(data.get("allow", []), 1):
        skill, check, reason = entry.get("skill"), entry.get("check"), str(entry.get("reason", "")).strip()
        where = f"{path}: [[allow]] entry {i}"
        if not skill or not check:
            raise SystemExit(f"{where} needs both skill and check")
        if check not in CHECKS:
            raise SystemExit(f"{where}: unknown check '{check}'. Run with --list to see them")
        if CHECKS[check].severity != WARNING:
            raise SystemExit(f"{where}: '{check}' is an error, and only warnings can be allowed")
        if not reason:
            raise SystemExit(f"{where} needs a reason")
        allow[(skill, check)] = reason
    return settings, allow


# ---------- reading files ----------

def read_skill(skill_dir: Path) -> tuple[Skill | None, str]:
    skill = Skill(name=skill_dir.name, dir=skill_dir)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return None, "has no SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, "SKILL.md doesn't start with --- frontmatter"
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            try:
                fm = yaml.safe_load("".join(lines[1:i])) or {}
            except yaml.YAMLError as e:
                return None, f"frontmatter isn't valid YAML: {e}"
            if not isinstance(fm, dict):
                return None, "frontmatter isn't a YAML mapping"
            skill.frontmatter = fm
            skill.body = "".join(lines[i + 1:])
            skill.body_line = i + 2
            skill.name = str(fm.get("name") or skill_dir.name)
            return skill, ""
    return None, "SKILL.md frontmatter has no closing ---"


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Lines outside fenced code blocks, as (line number from 1, line)."""
    out, fence = [], None
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line)
        if m:
            marker = m.group(2)
            if fence is None:
                fence = marker[0] * 3
            elif marker.startswith(fence):
                fence = None
            continue
        if fence is None:
            out.append((n, line))
    return out


def links_in(text: str) -> list[tuple[int, str]]:
    """Link targets outside code, as (line number, target)."""
    found = []
    for n, line in prose_lines(text):
        line = INLINE_CODE.sub("", line)
        for rx in (LINK, REF_LINK, HTML_LINK):
            found += [(n, m.group(1)) for m in rx.finditer(line)]
    return found


def local_target(target: str, base: Path) -> Path | None:
    """Resolve a relative link to a path, or None for web links and anchors."""
    if not target or target.startswith(("#", "/")) or SCHEME.match(target):
        return None
    target = unquote(target.split("#", 1)[0].split("?", 1)[0])
    return (base / target).resolve() if target else None


def is_inside(path: Path, folder: Path) -> bool:
    try:
        path.relative_to(folder.resolve())
        return True
    except ValueError:
        return False


def skill_files(skill: Skill) -> list[Path]:
    files = []
    for p in sorted(skill.dir.rglob("*")):
        rel = p.relative_to(skill.dir)
        if not p.is_file() or any(part.startswith(".") or part in SKIP_PARTS for part in rel.parts):
            continue
        files.append(p)
    return files


def markdown_files(skill: Skill) -> list[Path]:
    return [p for p in skill_files(skill) if p.suffix.lower() == ".md"]


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def linked_from_skill_md(skill: Skill) -> list[Path]:
    paths = []
    for _, target in links_in(skill.body):
        p = local_target(target, skill.dir)
        if p and p.is_file() and is_inside(p, skill.dir) and p not in paths:
            paths.append(p)
    return paths


# ---------- the checks ----------
# Each takes (skill, settings) and yields (check name, message, path).

def check_frontmatter_keys(s, cfg):
    extra = sorted(set(s.frontmatter) - set(cfg["allowed_keys"]))
    if extra:
        yield ("frontmatter-keys",
               f"frontmatter has key(s) {', '.join(extra)}; only {', '.join(cfg['allowed_keys'])} "
               "are allowed (claude.ai and the API refuse others). Put your own keys under metadata",
               s.dir / "SKILL.md")


def check_optional_fields(s, cfg):
    md = s.dir / "SKILL.md"
    comp = s.frontmatter.get("compatibility")
    if comp is not None:
        if not isinstance(comp, str):
            yield "optional-fields", "compatibility must be text", md
        elif len(comp) > cfg["max_compatibility_chars"]:
            yield ("optional-fields",
                   f"compatibility is {len(comp)} characters; the limit is {cfg['max_compatibility_chars']}", md)
    meta = s.frontmatter.get("metadata")
    if meta is None:
        return
    if not isinstance(meta, dict):
        yield "optional-fields", "metadata must be a mapping of keys to text values", md
        return
    for key, value in meta.items():
        if not isinstance(value, str):
            kind = type(value).__name__
            yield ("optional-fields",
                   f"metadata.{key} is a {kind}; metadata values must be text, so quote it "
                   '(for a list, use "a, b, c")', md)


def check_body_tokens(s, cfg):
    tokens = round(len(s.body) / cfg["chars_per_token"])
    if tokens > cfg["max_body_tokens"]:
        yield ("body-tokens",
               f"body is about {tokens} tokens; keep it under {cfg['max_body_tokens']} "
               "and move detail into reference files", s.dir / "SKILL.md")


def check_description_length(s, cfg):
    desc = str(s.frontmatter.get("description") or "").strip()
    if desc and len(desc) < cfg["min_description_chars"]:
        yield ("description-length",
               f"description is {len(desc)} characters; aim for at least {cfg['min_description_chars']} "
               "so it says what the skill does", s.dir / "SKILL.md")


def check_broken_links(s, cfg):
    for n, target in links_in(s.body):
        p = local_target(target, s.dir)
        if p and not p.exists():
            yield "broken-links", f"line {n + s.body_line - 1}: link to {target} points to a file that doesn't exist", s.dir / "SKILL.md"


def check_nested_references(s, cfg):
    skill_md = (s.dir / "SKILL.md").resolve()
    for doc in linked_from_skill_md(s):
        if doc.suffix.lower() != ".md":
            continue
        for n, target in links_in(doc.read_text(encoding="utf-8")):
            p = local_target(target, doc.parent)
            if (p and p.suffix.lower() == ".md" and p.is_file() and is_inside(p, s.dir)
                    and p not in (skill_md, doc.resolve())):
                yield ("nested-references",
                       f"line {n}: links on to {target}; link it from SKILL.md instead, "
                       "so references stay one level deep", doc)


def check_table_of_contents(s, cfg):
    for doc in markdown_files(s):
        if doc.name == "SKILL.md":
            continue
        lines = doc.read_text(encoding="utf-8").splitlines()
        if len(lines) <= cfg["toc_min_lines"]:
            continue
        head = lines[:cfg["toc_search_lines"]]
        has_toc = any(TOC_HEADING.match(l) or l.strip().lower() == "[toc]" for l in head) or \
            sum(bool(TOC_ITEM.match(l)) for l in head) >= 2
        if not has_toc:
            yield ("table-of-contents",
                   f"{len(lines)} lines with no table of contents in the first {cfg['toc_search_lines']} lines",
                   doc)


def check_backslash_paths(s, cfg):
    for doc in markdown_files(s):
        for n, line in prose_lines(doc.read_text(encoding="utf-8")):
            spans = [m.group(2).strip() for m in INLINE_CODE.finditer(line)]
            targets = [t for _, t in links_in(line)]
            for item in spans + targets:
                if "\\" in item and (BACKSLASH_PATH.match(item) or item in targets):
                    yield "backslash-paths", f"line {n}: {item} uses backslashes; use forward slashes", doc


def check_unreferenced_files(s, cfg):
    skill_md = s.dir / "SKILL.md"
    linked = linked_from_skill_md(s)
    texts = [s.body] + [p.read_text(encoding="utf-8", errors="ignore") for p in linked if p.suffix.lower() == ".md"]
    files = [p for p in skill_files(s) if p != skill_md and p.relative_to(s.dir).parts[0] != "evals"]
    names = [p.name for p in files]
    for p in files:
        rel_path = p.relative_to(s.dir).as_posix()
        if p.resolve() in linked:
            continue
        if any(rel_path in t for t in texts):
            continue
        if names.count(p.name) == 1 and any(re.search(rf"(?<![\w.-]){re.escape(p.name)}(?![\w-])", t) for t in texts):
            continue
        yield "unreferenced-files", f"{rel_path} isn't mentioned in SKILL.md or the files it links to", p


def check_script_compiles(s, cfg):
    scripts = s.dir / "scripts"
    if not scripts.is_dir():
        return
    for p in sorted(scripts.rglob("*.py")):
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        source = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(p))
        except SyntaxError as e:
            yield "script-compiles", f"doesn't compile: line {e.lineno}: {e.msg}", p
            continue
        if not ast.get_docstring(tree):
            yield "script-compiles", "has no docstring at the top saying what it does and how to run it", p


def _evals_path(s):
    return s.dir / "evals" / "evals.json"


def check_evals_present(s, cfg):
    path = _evals_path(s)
    if not path.is_file():
        yield ("evals-present",
               f"has no evals/evals.json; add at least {cfg['min_evals']} test prompts", s.dir / "SKILL.md")
        return
    try:
        evals = json.loads(path.read_text(encoding="utf-8")).get("evals", [])
    except (json.JSONDecodeError, AttributeError):
        return  # evals-format reports this
    if isinstance(evals, list) and len(evals) < cfg["min_evals"]:
        yield "evals-present", f"has {len(evals)} eval(s); aim for at least {cfg['min_evals']}", path


def check_evals_format(s, cfg):
    path = _evals_path(s)
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        yield "evals-format", f"isn't valid JSON: line {e.lineno}: {e.msg}", path
        return
    if not isinstance(data, dict):
        yield "evals-format", "must be a JSON object with skill_name and evals", path
        return
    if data.get("skill_name") != s.name:
        yield "evals-format", f"skill_name is {data.get('skill_name')!r}; it must be {s.name!r}", path
    evals = data.get("evals")
    if not isinstance(evals, list):
        yield "evals-format", "evals must be a list", path
        return
    seen = set()
    for i, ev in enumerate(evals):
        where = f"evals[{i}]"
        if not isinstance(ev, dict):
            yield "evals-format", f"{where} must be an object", path
            continue
        eid = ev.get("id")
        if not isinstance(eid, int) or isinstance(eid, bool):
            yield "evals-format", f"{where}.id must be a whole number", path
        elif eid in seen:
            yield "evals-format", f"{where}.id {eid} is used twice", path
        else:
            seen.add(eid)
        for key in ("prompt", "expected_output"):
            if not isinstance(ev.get(key), str) or not ev[key].strip():
                yield "evals-format", f"{where}.{key} must be non-empty text", path
        exp = ev.get("expectations")
        if not isinstance(exp, list) or not exp or not all(isinstance(x, str) and x.strip() for x in exp):
            yield "evals-format", f"{where}.expectations must be a non-empty list of text", path
        files = ev.get("files", [])
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            yield "evals-format", f"{where}.files must be a list of paths", path
            continue
        for f in files:
            if not (s.dir / f).is_file():
                yield "evals-format", f"{where}.files: {f} doesn't exist (paths are relative to the skill folder)", path


def check_time_sensitive(s, cfg):
    patterns = [re.compile(p, re.I) for p in cfg["time_sensitive_patterns"]]
    skip = re.compile(cfg["time_sensitive_skip_headings"], re.I) if cfg["time_sensitive_skip_headings"] else None
    if not patterns:
        return
    for doc in markdown_files(s):
        text = doc.read_text(encoding="utf-8")
        offset = s.body_line - 1 if doc.name == "SKILL.md" else 0
        if doc.name == "SKILL.md":
            text = s.body
        skip_level, in_details = None, False
        for n, line in prose_lines(text):
            h = HEADING.match(line)
            if h:
                level = len(h.group(1))
                if skip_level is not None and level <= skip_level:
                    skip_level = None
                if skip and skip.search(h.group(2)):
                    skip_level = level
            low = line.lower()
            if "<details" in low:
                in_details = True
            if skip_level is None and not in_details:
                for rx in patterns:
                    m = rx.search(line)
                    if m:
                        yield ("time-sensitive",
                               f"line {n + offset}: \"{m.group(0)}\" will go out of date; "
                               "state the current way, and put history under an Old patterns heading", doc)
                        break
            if "</details>" in low:
                in_details = False


ALL = [
    check_frontmatter_keys, check_optional_fields, check_body_tokens, check_description_length,
    check_broken_links, check_nested_references, check_table_of_contents, check_backslash_paths,
    check_unreferenced_files, check_script_compiles, check_evals_present, check_evals_format,
    check_time_sensitive,
]


# ---------- running ----------

def check_skill(skill_dir: Path, cfg: dict, allow: dict) -> tuple[list[Finding], list[Finding]]:
    """Return (findings, allowed) for one skill folder."""
    skill, problem = read_skill(skill_dir)
    if skill is None:
        return [Finding(skill_dir.name, "frontmatter", ERROR,
                        f"{problem}; fix this first (gh skill publish --dry-run explains it)",
                        skill_dir / "SKILL.md")], []
    findings, allowed = [], []
    for fn in ALL:
        for check, message, path in fn(skill, cfg):
            f = Finding(skill.name, check, CHECKS[check].severity, message, path)
            (allowed if (skill.name, check) in allow and f.severity == WARNING else findings).append(f)
    return findings, allowed


def find_skills(args: list[str]) -> list[Path]:
    if not args:
        return [p.parent for root in SKILL_ROOTS for p in sorted(root.glob("*/SKILL.md"))]
    dirs = []
    for a in args:
        p = Path(a)
        if p.name == "SKILL.md":
            p = p.parent
        for root in SKILL_ROOTS:
            if not p.is_dir() and (root / a).is_dir():
                p = root / a
        if not p.is_dir():
            raise SystemExit(f"No skill folder found for '{a}'. Give a folder path or a skill name in skills/")
        dirs.append(p.resolve())
    return dirs


def report(f: Finding, github: bool) -> str:
    c = CHECKS.get(f.check)
    fix = f"Fix: {c.fix}." if c else ""
    source = f"Why: {c.source}" if c else ""
    if github:
        msg = f"{f.skill}: {f.message}\n{fix}\n{source}".strip()
        msg = msg.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        return f"::{f.severity} file={rel(f.path)},title={f.check}::{msg}"
    lines = [f"{f.severity.upper():7} {f.skill} [{f.check}] {rel(f.path)}: {f.message}"]
    lines += [f"        {x}" for x in (fix, source) if x]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check skills against Agent Skills best practices.")
    ap.add_argument("skills", nargs="*", help="skill folders or names (default: every skill in skills/, .claude/skills/ and plugins/)")
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="settings and allowlist file")
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    ap.add_argument("--list", action="store_true", help="list the checks and exit")
    args = ap.parse_args(argv)

    if args.list:
        for name, c in CHECKS.items():
            print(f"{name:20} {c.severity:8} {c.summary}\n{'':29} source: {c.source}")
        return 0

    cfg, allow = load_config(args.config)
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    dirs = find_skills(args.skills)
    if not dirs:
        print("No skills found.")
        return 0

    errors = warnings = skipped = 0
    for skill_name, check in allow:
        if not any((root / skill_name).is_dir() for root in SKILL_ROOTS):
            print(f"WARNING config.toml allows {check} for '{skill_name}', but there's no skill folder by that name")
            warnings += 1
    for d in dirs:
        findings, allowed = check_skill(d, cfg, allow)
        skipped += len(allowed)
        for f in findings:
            print(report(f, github))
            errors += f.severity == ERROR
            warnings += f.severity == WARNING

    print(f"\nChecked {len(dirs)} skill(s): {errors} error(s), {warnings} warning(s)"
          + (f", {skipped} allowed by config.toml" if skipped else ""))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
