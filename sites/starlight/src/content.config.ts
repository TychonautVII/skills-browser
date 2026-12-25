import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

// Starlight's docs, plus the fields a SKILL.md carries in its frontmatter.
export const collections = {
  docs: defineCollection({
    loader: docsLoader(),
    schema: docsSchema({
      extend: z.object({
        name: z.string().optional(),
        tags: z.array(z.string()).default([]),
      }),
    }),
  }),
};
