"""Copy the repo's README and skills into Zensical's docs folder before each build.

The markdown files stay where they are in the repo; this only makes build copies.
No dependencies: Python's standard library only.
"""

import html
import os
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
REPO = SITE.parent.parent
SKILLS = REPO / "skills"
DOCS = SITE / "docs"
SHARED = REPO / "sites" / "shared"

REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "TychonautVII/skills-browser")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
REPO_URL = f"https://github.com/{REPO_SLUG}"

FRONTMATTER = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", re.S)
FENCE = re.compile(r"^\s*(```|~~~)")
CALLOUT = re.compile(r"^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
ADMONITIONS = {"NOTE": "note", "TIP": "tip", "IMPORTANT": 'info "Important"', "WARNING": "warning", "CAUTION": "danger"}


def split(text):
    m = FRONTMATTER.match(text)
    return (m.group(1), text[m.end():]) if m else ("", text)


def field(fm, key):
    m = re.search(rf"^{key}:\s*[\"']?(.+?)[\"']?\s*$", fm, re.M)
    return m.group(1) if m else None


def tags_of(fm):
    """Read `tags: [a, b]` or a `tags:` block list, without a YAML library."""
    m = re.search(r"^tags:\s*\[(.*?)\]\s*$", fm, re.M)
    if m:
        return [t.strip().strip("\"'") for t in m.group(1).split(",") if t.strip()]
    m = re.search(r"^tags:\s*\n((?:\s*-\s*.+\n?)+)", fm, re.M)
    return [t.strip().strip("\"'") for t in re.findall(r"-\s*(.+)", m.group(1))] if m else []


def take_h1(body):
    """Take the first '# Heading' out of the body; the frontmatter title replaces it."""
    m = re.match(r"\s*#\s+(.+?)\s*#*\s*\n", body)
    return (m.group(1), body[m.end():].lstrip("\n")) if m else (None, body)


def convert(body, is_readme=False):
    """GitHub callouts -> admonitions, SKILL.md links -> index.md, README links outside skills/ -> GitHub."""
    out, in_fence, lines, i = [], False, body.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if FENCE.match(line):
            in_fence = not in_fence
        m = None if in_fence else CALLOUT.match(line)
        if m:
            out.append(f"!!! {ADMONITIONS[m.group(1).upper()]}")
            out.append("")
            while i + 1 < len(lines) and lines[i + 1].startswith(">"):
                i += 1
                out.append("    " + re.sub(r"^>\s?", "", lines[i]))
            out.append("")
        elif in_fence:
            out.append(line)
        else:
            if is_readme:
                line = re.sub(r"\]\(skills/\)", "](skills/index.md)", line)
                line = re.sub(r"\]\((?![a-z]+:|/|#|skills/)([^)\s]+)\)",
                              lambda m: f"]({REPO_URL}/tree/{BRANCH}/{m.group(1)})", line, flags=re.I)
            line = re.sub(r"\]\(([^)\s]*?)SKILL\.md(#[^)\s]*)?\)", lambda m: f"]({m.group(1)}index.md{m.group(2) or ''})", line)
            out.append(line)
        i += 1
    return "\n".join(out)


def write(dest, title, fm, body):
    dest.parent.mkdir(parents=True, exist_ok=True)
    head = fm if re.search(r"^title:", fm, re.M) else f'title: "{title}"' + (f"\n{fm}" if fm else "")
    dest.write_text(f"---\n{head}\n---\n\n{body}", encoding="utf-8")


def main():
    shutil.rmtree(DOCS, ignore_errors=True)
    DOCS.mkdir(parents=True)

    # README -> home page.
    fm, body = split((REPO / "README.md").read_text(encoding="utf-8"))
    h1, body = take_h1(body)
    write(DOCS / "index.md", h1 or "Agent skills", fm, convert(body, is_readme=True))

    # Each skill folder -> skills/<folder>/index.md, plus any other files inside it.
    skills = []
    for folder in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        for file in sorted(folder.rglob("*")):
            if file.is_dir():
                continue
            rel = file.relative_to(folder)
            dest = DOCS / "skills" / folder.name / rel
            if file.suffix != ".md":
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file, dest)
                continue
            fm, body = split(file.read_text(encoding="utf-8"))
            h1, body = take_h1(body)
            if rel.as_posix() == "SKILL.md":
                name = field(fm, "name") or folder.name
                skills.append({"name": name, "folder": folder.name,
                               "description": field(fm, "description") or "", "tags": tags_of(fm)})
                write(dest.with_name("index.md"), name, fm, convert(body))
            else:
                write(dest, h1 or file.stem, fm, convert(body))

    # The catalog page: the same markup the Starlight site renders, driven by the shared script.
    all_tags = sorted({t for s in skills for t in s["tags"]})
    e = html.escape
    items = "\n".join(
        f'<li data-tags="{e(" ".join(s["tags"]))}" '
        f'data-text="{e(" ".join([s["name"], s["description"], *s["tags"]]).lower())}">'
        f'<a class="skill-name" href="{e(s["folder"])}/">{e(s["name"])}</a>'
        f'<p class="skill-desc">{e(s["description"])}</p>'
        f'<span class="skill-tags">{e(" · ".join(s["tags"]))}</span></li>'
        for s in skills)
    buttons = "".join(f'<button type="button" data-tag="{e(t)}" aria-pressed="false">{e(t)}</button>' for t in all_tags)
    (DOCS / "skills" / "index.md").write_text(f"""---
title: Browse skills
hide: [toc]
---

# Browse skills

<div class="skill-catalog" data-skill-catalog>
<input type="search" placeholder="Filter by name, description or tag" aria-label="Filter skills">
<div class="tag-filters" role="group" aria-label="Tags">{buttons}</div>
<div class="catalog-meta"><span data-count aria-live="polite"></span><button type="button" data-clear hidden>Clear filters</button></div>
<ul class="skill-list">
{items}
</ul>
</div>
""", encoding="utf-8")

    # A page that lists every tag, from Zensical's built-in tags support.
    (DOCS / "tags.md").write_text("---\ntitle: Tags\n---\n\n# Tags\n\n<!-- material/tags -->\n", encoding="utf-8")

    for name, sub in (("catalog.js", "javascripts"), ("catalog.css", "stylesheets")):
        (DOCS / sub).mkdir(exist_ok=True)
        shutil.copy2(SHARED / name, DOCS / sub / name)

    print(f"Synced README and {len(skills)} skills into {DOCS.relative_to(SITE)}")


if __name__ == "__main__":
    main()
