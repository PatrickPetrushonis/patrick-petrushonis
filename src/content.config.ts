import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { glob } from 'astro/loaders';

// Lives at src/content.config.ts (src/ root, no subfolder): the
// current Astro 5+ location for this file.
//
// One Markdown file per prologue, chapter, interlude and epilogue under
// src/prose/volume-N/. order is the reading order within a volume;
// chapterNumber and pov belong to chapters only, and act is left out before
// the first act.
// wordCount/readTimeMinutes are deliberately not schema fields - both
// are derived from the actual body text at render time (see
// src/lib/prose.js), never hand-authored, so they can't drift from
// the real content.
const prose = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/prose' }),
  schema: z.object({
    volume: z.number(),
    order: z.number(),
    kind: z.enum(['prologue', 'chapter', 'interlude', 'epilogue']),
    act: z.number().int().min(1).max(3).optional(),
    chapterNumber: z.number().optional(),
    pov: z.string().optional(),
    title: z.string(),
    publishDate: z.date(),
    description: z.string().optional(),
  }),
});

export const collections = { prose };