"""Stage the README and skills for publishing to Confluence with md2conf.

md2conf makes a parent page from each folder's README.md, so each skill's
SKILL.md is copied in as README.md. Its other files become child pages.
Links to anything outside skills/ (like site/) point to GitHub instead.
No dependencies: Python's standard library only.
"""

import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "build"

REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "TychonautVII/skills-browser")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
REPO_URL = f"https://github.com/{REPO_SLUG}"

FENCE = re.compile(r"^\s*(```|~~~)")


def rewrite(text, is_readme):
    out, in_fence = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
        if not in_fence:
            if is_readme:
                # Anything outside skills/, and the skills/ folder itself, goes to GitHub.
                line = re.sub(r"\]\((?![a-z]+:|/|#|skills/[^)])([^)\s]+)\)",
                              lambda m: f"]({REPO_URL}/tree/{BRANCH}/{m.group(1)})", line, flags=re.I)
            line = re.sub(r"\]\(([^)\s]*?)SKILL\.md(#[^)\s]*)?\)",
                          lambda m: f"]({m.group(1)}README.md{m.group(2) or ''})", line)
        out.append(line)
    return "\n".join(out)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    (OUT / "README.md").write_text(rewrite((REPO / "README.md").read_text(encoding="utf-8"), True), encoding="utf-8")

    count = 0
    for folder in sorted(p for p in (REPO / "skills").iterdir() if (p / "SKILL.md").is_file()):
        count += 1
        for file in sorted(folder.rglob("*")):
            if file.is_dir():
                continue
            rel = file.relative_to(folder)
            dest = OUT / "skills" / folder.name / ("README.md" if rel.as_posix() == "SKILL.md" else rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if file.suffix == ".md":
                dest.write_text(rewrite(file.read_text(encoding="utf-8"), False), encoding="utf-8")
            else:
                shutil.copy2(file, dest)
    print(f"Staged README and {count} skills in {OUT}")


if __name__ == "__main__":
    main()
