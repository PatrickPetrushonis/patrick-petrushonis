import { getCollection } from 'astro:content';

// Only chapters whose publishDate has actually passed - a static
// build has no server to re-check this later, so a chapter dated in
// the future stays invisible until the site is rebuilt again after
// that date, not the moment it arrives. The dev server lists every
// chapter so unreleased ones can be read locally.
export async function getPublishedChaptersSorted() {
  const entries = await getCollection('prose');
  // A wrong loader `base` in content.config.ts gives an empty collection and no error, and every
  // chapter is dated ahead, so an empty result would pass for a correct one.
  if (entries.length === 0) {
    throw new Error('The prose collection holds no entries: check `base` in src/content.config.ts.');
  }
  const chapters = entries.filter(
    ({ data }) => import.meta.env.DEV || data.publishDate <= new Date(),
  );
  return chapters.sort((a, b) => {
    if (a.data.volume !== b.data.volume) return a.data.volume - b.data.volume;
    return a.data.order - b.data.order;
  });
}

// Derived from the actual body text, never authored in frontmatter,
// so these can't drift from the real content as a chapter is edited.
export function estimateReadingStats(body) {
  const wordCount = body.trim().split(/\s+/).filter(Boolean).length;
  const readTimeMinutes = Math.max(1, Math.round(wordCount / 200));
  return { wordCount, readTimeMinutes };
}

// The heading a section carries on its page, in the volume's table of
// contents and in the feed. Only a chapter has a number and a point of
// view; a prologue is its own heading.
export function chapterHeading(data) {
  if (data.kind === 'prologue') return 'Prologue';
  if (data.kind === 'chapter') {
    const pov = data.pov ? ` (${data.pov})` : '';
    return `Chapter ${data.chapterNumber} - ${data.title}${pov}`;
  }
  const label = data.kind === 'interlude' ? 'Interlude' : 'Epilogue';
  return `${label} - ${data.title}`;
}

const ACT_NUMERALS = ['I', 'II', 'III'];

// "Act II" for a section inside an act, null before the first act.
export function actLabel(data) {
  return data.act ? `Act ${ACT_NUMERALS[data.act - 1]}` : null;
}

// The last part of a section's id: its file name without the volume folder.
export function chapterSlug(entry) {
  return entry.id.split('/').pop();
}

// The page of a section: /volumes/<volume>/<file name>/.
export function chapterUrl(entry) {
  return `/volumes/${entry.data.volume}/${chapterSlug(entry)}/`;
}
