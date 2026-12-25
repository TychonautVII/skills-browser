# Confluence pages: header and styling

The skills are published to Confluence Cloud by [confluence-sync](https://github.com/TychonautVII/confluence-sync), which uses [md2conf](https://github.com/hunyadi/md2conf). [`sync.toml`](sync.toml) holds its settings for this repo: which files are pages, the header, and how imported pages are written. This page covers the header that goes on every page, and the styling you can add to a single page from its markdown.

## The header on every page

Each page starts with the contents of [`header.md`](header.md), placed under the page title, because `sync.toml` names it as the header. Edit that file to change it for every page, or empty it to have no header.

It's plain markdown, and these placeholders are filled in for each page:

| Placeholder | Becomes |
| --- | --- |
| `{path}` | The file's path in the repo, like `skills/summarize-csv/SKILL.md` |
| `{source_url}` | A link to that file on GitHub |
| `{edit_url}` | A link that opens that file for editing on GitHub |
| `{repo_url}` | A link to the repo |
| `{site_url}` | The GitHub Pages site, ending in `/` |

Some headers you could use:

```markdown
> [!NOTE]
> This page is published from GitHub, so changes made here are overwritten. To change it, edit [{path}]({source_url}).
```

```markdown
<span style="color: rgb(101,84,192);">Maintained in GitHub.</span> [Edit this page]({edit_url}) · [All skills]({site_url}skills/)
```

The header only goes on Confluence pages. GitHub and the site don't show it.

## Styling one page

Confluence Cloud keeps styling simple, and so does this. These all work in a skill's markdown and show in Confluence. The last column says how GitHub and the site show them.

### Text color

```markdown
<span style="color: rgb(191,38,0);">Never run this against production.</span>
```

Use one of Confluence's own colors, so the text matches what people can pick in the editor:

| Color | Value | Color | Value |
| --- | --- | --- | --- |
| Bold blue | `rgb(7,71,166)` | Bold red | `rgb(191,38,0)` |
| Blue | `rgb(76,154,255)` | Red | `rgb(255,86,48)` |
| Bold teal | `rgb(0,141,166)` | Bold purple | `rgb(64,50,148)` |
| Teal | `rgb(0,184,217)` | Purple | `rgb(101,84,192)` |
| Bold green | `rgb(0,102,68)` | Bold orange | `rgb(255,153,31)` |
| Green | `rgb(54,179,126)` | Yellow | `rgb(255,196,0)` |

The site shows the color too. GitHub shows the text without it.

### Highlight

```markdown
<span style="background-color: rgb(211,241,167);">Recommended</span>
```

Highlight colors: teal `rgb(198,237,251)`, lime `rgb(211,241,167)`, yellow `rgb(254,222,200)`, magenta `rgb(253,208,236)` and purple `rgb(223,216,253)`. The site shows the highlight, and GitHub shows plain text.

### Status labels

```markdown
![Stable][STATUS-GREEN] ![Beta][STATUS-YELLOW] ![Deprecated][STATUS-RED]
```

Colors: `GRAY`, `PURPLE`, `BLUE`, `RED`, `YELLOW` and `GREEN`. Confluence shows them as status lozenges, and the site as small colored labels. GitHub shows them as plain text, like `![Stable][STATUS-GREEN]`.

### Callout boxes

```markdown
> [!TIP]
> Run the checklist before every release.
```

`NOTE`, `TIP`, `IMPORTANT`, `WARNING` and `CAUTION` become Confluence's info, tip, note and warning boxes. GitHub and the site show them as callouts too.

### A panel in any color

For a box in a color of your own, write it in Confluence's own format in a `csf` code block:

````markdown
```csf
<ac:structured-macro ac:name="panel" ac:schema-version="1">
  <ac:parameter ac:name="bgColor">#E3FCEF</ac:parameter>
  <ac:rich-text-body>
    <p>This skill was reviewed by the data team in December.</p>
  </ac:rich-text-body>
</ac:structured-macro>
```
````

The inside of the block is Confluence's XHTML, not markdown. Only Confluence shows these panels: the site leaves them out, and GitHub shows the code.

### Page width and image alignment

These go under `metadata` in the page's frontmatter, beside its tags:

```yaml
---
name: summarize-csv
description: ...
metadata:
  tags: "data, python"
  confluence-width: full-width   # or fixed-width
  confluence-alignment: left     # images: left, center or right
---
```

To set the width for every page instead, make a YAML file with the line `content-appearance-published: full-width` and add `--md2conf-args "--global-properties that-file.yaml"` to the `confluence-sync` commands in the workflow. A page's own setting wins over the shared file.

### Fonts

Confluence Cloud doesn't let pages choose a font family or font size: every page uses Confluence's own font, and text size comes from heading levels (`#`, `##`, `###`). Custom CSS isn't available in Confluence Cloud either. So the skills stay readable everywhere, use headings, **bold**, *italics* and the colors above, and leave fonts to Confluence.

## Checking your changes

Every push runs the Confluence conversion as a check, and it fails if a page can't convert. To see the result before you push:

```sh
pip install -r confluence/requirements.txt
confluence-sync -c confluence/sync.toml check --build confluence/build
```

That writes a `.csf` file next to each page in `confluence/build`, in the format Confluence stores.
