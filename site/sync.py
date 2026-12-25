"""Copy the repo's README and skills into Zensical's docs/ folder.

The markdown files stay where they are in the repo; this only makes build copies.
No dependencies: Python's standard library only.

What happens to the files in a skill folder:
- SKILL.md and other markdown become pages, except markdown in scripts/ or assets/.
- Images are copied, so they show on the page.
- Everything else (scripts, templates, data files) stays in the repo, and links
  to it point to the file on GitHub.
- Links to anything outside skills/, other than the README, also point to GitHub.

Publishing to Confluence is done by the skills-confluence package; see confluence/README.md.
"""

import argparse
import html
import json
import os
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
REPO = SITE.parent
SKILLS = REPO / "skills"
DOCS = SITE / "docs"
ASSETS = SITE / "assets"

REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "TychonautVII/skills-browser")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
REPO_URL = f"https://github.com/{REPO_SLUG}"

FRONTMATTER = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", re.S)
FENCE = re.compile(r"^\s*(```|~~~)")
CALLOUT = re.compile(r"^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
STATUS = re.compile(r"!\[([^\]]+)\]\[STATUS-(GRAY|PURPLE|BLUE|RED|YELLOW|GREEN)\]", re.I)
LINK = re.compile(r"(\]\()([^)\s]+)(\))")
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
FILE_FOLDERS = {"scripts", "assets"}
ADMONITIONS = {"NOTE": "note", "TIP": "tip", "IMPORTANT": 'info "Important"', "WARNING": "warning", "CAUTION": "danger"}


def split(text):
    m = FRONTMATTER.match(text)
    return (m.group(1), text[m.end():]) if m else ("", text)


def field(fm, key):
    m = re.search(rf"^{key}:\s*[\"']?(.+?)[\"']?\s*$", fm, re.M)
    return m.group(1) if m else None


def metadata_of(fm):
    """Read the `metadata:` block of frontmatter as plain text values, without a YAML library."""
    m = re.search(r"^metadata:\s*\n((?:[ \t]+.*\n?)+)", fm, re.M)
    if not m:
        return {}
    pairs = re.findall(r"^[ \t]+([\w.-]+):[ \t]*(.*?)[ \t]*$", m.group(1), re.M)
    return {k: v.strip("\"'") for k, v in pairs}


def tags_of(fm):
    """A skill's tags: `metadata.tags` as comma-separated text, like "sql, data".
    An older top-level `tags: [a, b]` list still works."""
    m = re.search(r"^tags:\s*\[(.*?)\]\s*$", fm, re.M)
    if m:
        return [t.strip().strip("\"'") for t in m.group(1).split(",") if t.strip()]
    m = re.search(r"^tags:\s*\n((?:\s*-\s*.+\n?)+)", fm, re.M)
    if m:
        return [t.strip().strip("\"'") for t in re.findall(r"-\s*(.+)", m.group(1))]
    return [t.strip() for t in metadata_of(fm).get("tags", "").split(",") if t.strip()]


def lift(fm):
    """Copy the tags to the top level of the build copy, for Zensical's tags pages."""
    tags = tags_of(fm)
    add = ["tags: " + json.dumps(tags)] if tags and not re.search(r"^tags:", fm, re.M) else []
    return "\n".join([fm, *add]) if fm else "\n".join(add)


def take_h1(body):
    """Take the first '# Heading' out of the body; the frontmatter title replaces it."""
    m = re.match(r"\s*#\s+(.+?)\s*#*\s*\n", body)
    return (m.group(1), body[m.end():].lstrip("\n")) if m else (None, body)


def github_url(rel):
    kind = "tree" if (REPO / rel).is_dir() else "blob"
    return f"{REPO_URL}/{kind}/{BRANCH}/{rel.as_posix()}"


def is_page(rel):
    """A repo path under skills/<skill>/ that becomes a page of its own."""
    inside = rel.parts[2:]
    return rel.suffix == ".md" and bool(inside) and inside[0] not in FILE_FOLDERS


def is_copied(rel):
    """A repo path under skills/<skill>/ that's copied into the site: pages and images."""
    return is_page(rel) or rel.suffix.lower() in IMAGES


def build_path(rel):
    """Where a repo file lands in the build folder."""
    if rel == Path("README.md") or rel.name == "SKILL.md":
        return rel.with_name("index.md")
    return rel


def resolve(source, href):
    """Rewrite one relative link from repo file `source` to work in the build."""
    if re.match(r"^([a-z][a-z0-9+.-]*:|/|#)", href, re.I):
        return href
    path, _, frag = href.partition("#")
    frag = f"#{frag}" if frag else ""
    target = (source.parent / path).resolve()
    try:
        rel = target.relative_to(REPO)
    except ValueError:
        return href
    if not target.exists():
        return href
    skill_file = len(rel.parts) > 2 and rel.parts[0] == "skills" and (SKILLS / rel.parts[1] / "SKILL.md").is_file()
    if rel == Path("README.md") or (skill_file and target.is_file() and is_copied(rel)):
        dest = build_path(rel)
    elif rel == Path("skills"):
        dest = Path("skills/index.md")  # the Browse skills page
    elif len(rel.parts) == 2 and rel.parts[0] == "skills" and (target / "SKILL.md").is_file():
        dest = build_path(rel / "SKILL.md")  # a skill's folder -> its page
    else:
        return github_url(rel) + frag
    here = build_path(source.relative_to(REPO)).parent
    return Path(os.path.relpath(dest, here)).as_posix() + frag


LIST_ITEM = re.compile(r"^( *)([-*+]|\d+[.)])( +)\S")


def normalize_lists(lines):
    """Indent nested lists by 4 spaces per level. GitHub nests a list under an item
    indented 2 or 3 spaces, but Python-Markdown, which Zensical uses, needs 4, and otherwise flattens the nested items into the line above."""
    out, stack, fence_shift = [], [], None  # stack: (indent, content column) per open item
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        if fence_shift is not None:  # inside a fenced block: move it with its list item
            if FENCE.match(line):
                fence_shift, shift = None, fence_shift
            else:
                shift = fence_shift
            out.append(" " * max(indent + shift, 0) + line.lstrip(" ") if line.strip() else line)
            continue
        if not line.strip():
            out.append(line)
            continue
        while stack and indent < stack[-1][1]:
            item_indent, _ = stack[-1]
            if LIST_ITEM.match(line) and indent > item_indent:
                break  # a nested item that sits short of its parent's text
            stack.pop()
        m = LIST_ITEM.match(line)
        if m:
            new = 4 * len(stack)
            stack.append((indent, indent + len(m.group(2)) + len(m.group(3))))
        elif stack:
            new = 4 * len(stack) + (indent - stack[-1][1])
        else:
            new = indent
        if FENCE.match(line):
            fence_shift = new - indent
        out.append(" " * new + line.lstrip(" "))
    return out


def convert(body, source):
    """Rewrite links, turn GitHub callouts into Zensical admonitions and status labels
    into badges, and leave out ```csf blocks, which only Confluence can show."""
    out, in_fence, skip, lines, i = [], False, False, normalize_lists(body.split("\n")), 0
    while i < len(lines):
        line = lines[i]
        if FENCE.match(line):
            in_fence = not in_fence
            if in_fence and re.match(r"^\s*(```|~~~)\s*csf\s*$", line):
                skip = True
            if skip:
                if not in_fence:
                    skip = False
                i += 1
                continue
        if skip:
            i += 1
            continue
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
            line = STATUS.sub(lambda m: f'<span class="status status-{m.group(2).lower()}">{html.escape(m.group(1))}</span>', line)
            out.append(LINK.sub(lambda m: m.group(1) + resolve(source, m.group(2)) + m.group(3), line))
        i += 1
    return "\n".join(out)


def skill_files(folder):
    """The files of one skill that go into the build."""
    return [f for f in sorted(folder.rglob("*")) if f.is_file() and is_copied(f.relative_to(REPO))]


def write(dest, title, fm, body):
    dest.parent.mkdir(parents=True, exist_ok=True)
    fm = lift(fm)
    head = fm if re.search(r"^title:", fm, re.M) else f'title: "{title}"' + (f"\n{fm}" if fm else "")
    dest.write_text(f"---\n{head}\n---\n\n{body}", encoding="utf-8")


def main():
    argparse.ArgumentParser(description=__doc__.split("\n\n")[0]).parse_args()
    shutil.rmtree(DOCS, ignore_errors=True)
    DOCS.mkdir(parents=True)

    # README -> home page.
    fm, body = split((REPO / "README.md").read_text(encoding="utf-8"))
    h1, body = take_h1(body)
    write(DOCS / "index.md", h1 or "Agent skills", fm, convert(body, REPO / "README.md"))

    # Each skill folder -> skills/<folder>/index.md, plus any other files inside it.
    skills = []
    for folder in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        for file in skill_files(folder):
            rel = file.relative_to(folder)
            dest = DOCS / build_path(file.relative_to(REPO))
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
                write(dest, name, fm, convert(body, file))
            else:
                write(dest, h1 or file.stem, fm, convert(body, file))

    # The catalog page: every skill as a card, filtered by assets/catalog.js.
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
        shutil.copy2(ASSETS / name, DOCS / sub / name)

    print(f"Synced README and {len(skills)} skills into {DOCS.relative_to(SITE)}")


if __name__ == "__main__":
    main()
