// The icon files saved for each platform under public/app/img, written by
// scripts/list_platform_icons.sh. PLATFORM_ICONS lists platform-<key> files and
// PLATFORM_ICONS_WHITE lists platform-<key>-white files, drawn on a dark background.
// A platform without a file has no entry.
export const PLATFORM_ICONS: Readonly<Record<string, string>> = {
  goodreads: '/app/img/platform-goodreads.ico',
  patreon: '/app/img/platform-patreon.svg',
  ream: '/app/img/platform-ream.png',
  royalroad: '/app/img/platform-royalroad.png',
  rss: '/app/img/platform-rss.png',
};

export const PLATFORM_ICONS_WHITE: Readonly<Record<string, string>> = {
  github: '/app/img/platform-github-white.svg',
  instagram: '/app/img/platform-instagram-white.svg',
  linkedin: '/app/img/platform-linkedin-white.png',
  patreon: '/app/img/platform-patreon-white.svg',
};
