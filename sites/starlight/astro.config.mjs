// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { readFileSync } from 'node:fs';

// Written by scripts/sync.mjs: one sidebar link per skill.
const skills = JSON.parse(readFileSync(new URL('./src/generated/sidebar.json', import.meta.url), 'utf8'));

export default defineConfig({
  // The GitHub Pages address. The workflow sets these; the defaults suit local builds.
  site: process.env.SITE_URL || 'https://tychonautvii.github.io',
  base: process.env.BASE_PATH || '/',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Agent skills',
      description: 'Browse, search and filter the skills in this repository.',
      customCss: ['./src/styles/custom.css'],
      sidebar: [
        { label: 'Overview', link: '/' },
        { label: 'Browse skills', link: '/skills/' },
        { label: 'Skills', items: skills },
      ],
    }),
  ],
});
