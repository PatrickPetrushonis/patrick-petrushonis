import { getCollection } from 'astro:content';

// Every section of the collection, sorted by volume and then by order.
async function getSortedEntries() {
  const entries = await getCollection('prose');
  // A wrong loader `base` in content.config.ts gives an empty collection and no error, and every
  // chapter is dated ahead, so an empty result would pass for a correct one.
  if (entries.length === 0) {
    throw new Error('The prose collection holds no entries: check `base` in src/content.config.ts.');
  }
  return entries.sort((a, b) => {
    if (a.data.volume !== b.data.volume) return a.data.volume - b.data.volume;
    return a.data.order - b.data.order;
  });
}

// A static build has no server to re-check a date later, so a section dated in the future stays
// unreleased until the site is rebuilt after that date, not the moment it arrives. The dev server
// lists every section as released so that unreleased ones can be read locally.
function isReleased(data, now) {
  return import.meta.env.DEV || data.publishDate <= now;
}

// Only the sections whose publishDate has passed.
export async function getPublishedChaptersSorted() {
  const now = new Date();
  return (await getSortedEntries()).filter(({ data }) => isReleased(data, now));
}

// The released and the unreleased sections of every volume, split by one reading of the clock so
// that a section is in exactly one of the two lists.
export async function getChaptersByRelease() {
  const now = new Date();
  const entries = await getSortedEntries();
  return {
    published: entries.filter(({ data }) => isReleased(data, now)),
    unreleased: entries.filter(({ data }) => !isReleased(data, now)),
  };
}

// A release time as the reader sees it, in the zone the release times are set in:
// "Fri, Jan 8, 2027, 9:00 AM PST".
const RELEASE_ZONE = 'America/Los_Angeles';
const RELEASE_FORMAT = new Intl.DateTimeFormat('en-US', {
  weekday: 'short',
  year: 'numeric',
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  timeZone: RELEASE_ZONE,
  timeZoneName: 'short',
});

export function releaseLabel(date) {
  return RELEASE_FORMAT.format(date);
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
