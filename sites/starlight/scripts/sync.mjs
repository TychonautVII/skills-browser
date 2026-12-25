// Copies the repo's README and skills into Starlight's content folder before each build.
// The markdown files stay where they are in the repo; this only makes build copies.
// No dependencies: Node's standard library only.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const site = join(here, '..');
const repo = join(site, '..', '..');
const skillsDir = join(repo, 'skills');
const out = join(site, 'src', 'content', 'docs');
const generated = join(site, 'src', 'generated');

const repoSlug = process.env.GITHUB_REPOSITORY || 'TychonautVII/skills-browser';
const branch = process.env.GITHUB_REF_NAME || 'main';
const repoUrl = `https://github.com/${repoSlug}`;
const editUrl = (path) => `${repoUrl}/edit/${branch}/${path}`;

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
mkdirSync(generated, { recursive: true });

// Split a markdown file into its frontmatter text and body.
function split(text) {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/);
  return m ? { fm: m[1], body: text.slice(m[0].length) } : { fm: '', body: text };
}

// Take the first "# Heading" out of the body, since Starlight shows the title itself.
function takeH1(body) {
  const m = body.match(/^\s*#\s+(.+?)\s*#*\s*$/m);
  if (!m || body.slice(0, m.index).trim() !== '') return { h1: null, body };
  return { h1: m[1], body: body.slice(m.index + m[0].length).replace(/^\s*\n/, '') };
}

// Turn GitHub-style callouts (> [!NOTE]) into Starlight asides (:::note), so they render
// as callout boxes on the site while the source stays readable on GitHub and in Confluence.
const ASIDES = { NOTE: 'note', TIP: 'tip', IMPORTANT: 'note[Important]', WARNING: 'caution', CAUTION: 'danger' };
function convertCallouts(body) {
  const lines = body.split('\n');
  const result = [];
  let inFence = false;
  for (let i = 0; i < lines.length; i++) {
    if (/^\s*(```|~~~)/.test(lines[i])) inFence = !inFence;
    const m = !inFence && lines[i].match(/^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$/i);
    if (!m) { result.push(lines[i]); continue; }
    result.push(`:::${ASIDES[m[1].toUpperCase()]}`);
    while (i + 1 < lines.length && /^>/.test(lines[i + 1])) result.push(lines[++i].replace(/^>\s?/, ''));
    result.push(':::');
  }
  return result.join('\n');
}

// Point relative links at the built pages: skills/x/SKILL.md -> skills/x/, notes.md -> notes/.
// Every page is served as a folder, so a page that isn't an index sits one level deeper.
function rewriteLinks(body, isIndex, isReadme = false) {
  let inFence = false;
  return body.split('\n').map((line) => {
    if (/^\s*(```|~~~)/.test(line)) inFence = !inFence;
    if (inFence) return line;
    // In the README, links to anything outside skills/ (like sites/) go to GitHub instead.
    if (isReadme) {
      line = line.replace(/\]\((?![a-z]+:|\/|#|skills\/)([^)\s]+)\)/gi, (all, href) => `](${repoUrl}/tree/${branch}/${href})`);
    }
    return line.replace(/\]\(([^)\s]+?\.md)(#[^)\s]*)?\)/g, (all, href, hash = '') => {
      if (/^[a-z]+:|^\//i.test(href)) return all;
      const name = basename(href);
      let target = /^(SKILL|README|index)\.md$/i.test(name)
        ? href.slice(0, -name.length)
        : href.replace(/\.md$/, '/');
      if (target === '') target = './';
      if (!isIndex) target = '../' + target;
      return `](${target}${hash})`;
    });
  }).join('\n');
}


function writePage(dest, extra, fm, body) {
  mkdirSync(dirname(dest), { recursive: true });
  // Keep any title or editUrl the file already sets.
  const added = Object.entries(extra).filter(([k]) => !new RegExp(`^${k}:`, 'm').test(fm)).map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join('\n');
  writeFileSync(dest, `---\n${added}${fm ? '\n' + fm : ''}\n---\n\n${body}`);
}

// README -> home page.
{
  const { fm, body } = split(readFileSync(join(repo, 'README.md'), 'utf8'));
  const t = takeH1(body);
  writePage(join(out, 'index.md'), { title: t.h1 || 'Agent skills', editUrl: editUrl('README.md') }, fm,
    rewriteLinks(convertCallouts(t.body), true, true));
}

// Each skill folder -> skills/<folder>/index.md, plus any other markdown inside it.
const sidebar = [];
for (const folder of readdirSync(skillsDir).sort()) {
  const dir = join(skillsDir, folder);
  if (!statSync(dir).isDirectory() || !existsSync(join(dir, 'SKILL.md'))) continue;

  const walk = (d) => readdirSync(d).flatMap((f) => {
    const p = join(d, f);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });

  for (const file of walk(dir)) {
    const rel = relative(dir, file);
    const repoPath = relative(repo, file).split('\\').join('/');
    if (!file.endsWith('.md')) {
      // Copy scripts, images and other files so links to them still work.
      const dest = join(out, 'skills', folder, rel);
      mkdirSync(dirname(dest), { recursive: true });
      cpSync(file, dest);
      continue;
    }
    const { fm, body } = split(readFileSync(file, 'utf8'));
    const t = takeH1(body);
    if (rel === 'SKILL.md') {
      const name = (fm.match(/^name:\s*["']?(.+?)["']?\s*$/m) || [])[1] || folder;
      writePage(join(out, 'skills', folder, 'index.md'), { title: name, editUrl: editUrl(repoPath) }, fm,
        rewriteLinks(convertCallouts(t.body), true));
      sidebar.push({ label: name, link: `/skills/${folder}/` });
    } else {
      const isIndex = /^(README|index)\.md$/i.test(basename(rel));
      const dest = join(out, 'skills', folder, isIndex ? join(dirname(rel), 'index.md') : rel);
      writePage(dest, { title: t.h1 || basename(rel, '.md'), editUrl: editUrl(repoPath) }, fm,
        rewriteLinks(convertCallouts(t.body), isIndex));
    }
  }
}
writeFileSync(join(generated, 'sidebar.json'), JSON.stringify(sidebar, null, 2) + '\n');

// The catalog's script and styles are shared with the Zensical site.
mkdirSync(join(site, 'public'), { recursive: true });
for (const f of ['catalog.js', 'catalog.css']) cpSync(join(repo, 'sites', 'shared', f), join(site, 'public', f));

console.log(`Synced README and ${sidebar.length} skills into ${relative(site, out)}`);
