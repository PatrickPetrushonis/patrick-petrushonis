import { PLATFORM_ICONS, PLATFORM_ICONS_WHITE } from './platform_icons';

// Where else the volumes are read or supported. The Writing panel of volume 1 shows an icon for
// each, after the start link: a link when its href is set, a plain icon when it is empty. The
// latest released chapter shows each `support` link whose href is set in place of its next-chapter
// link. `image` is the platform's icon file under public/app/img, listed in platform_icons.ts by
// scripts/list_platform_icons.sh; `white` is its white version, drawn in the dark theme, or an
// empty string when there is none. While `image` is empty the icon is a generic outline drawn
// from `icon`, the SVG shapes of a 24 x 24 icon. Each href is the address of the series or of the
// author's page on the platform.
export interface PlatformLink {
  name: string;
  href: string;
  support: boolean;
  image: string;
  white: string;
  icon: string;
}

export const PLATFORM_LINKS: readonly PlatformLink[] = [
  { name: 'Royal Road', href: 'https://www.royalroad.com/fiction/215138/eidetus-fracture', support: false, image: PLATFORM_ICONS.royalroad ?? '', white: PLATFORM_ICONS_WHITE.royalroad ?? '', icon: `<path d='M12 6c-2-1.5-5-2-8-2v14c3 0 6 .5 8 2 2-1.5 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14' />` },
  { name: 'Patreon', href: 'https://www.patreon.com/cw/pwpetrushonis', support: true, image: PLATFORM_ICONS.patreon ?? '', white: PLATFORM_ICONS_WHITE.patreon ?? '', icon: `<path d='M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z' />` },
  { name: 'Ream', href: 'https://reamstories.com/pwpetrushonis/public', support: true, image: PLATFORM_ICONS.ream ?? '', white: PLATFORM_ICONS_WHITE.ream ?? '', icon: `<path d='M7 4h10v16l-5-4-5 4z' />` },
];

// The links whose href is set.
export function platformLinks(): PlatformLink[] {
  return PLATFORM_LINKS.filter(({ href }) => href !== '');
}

// The links a reader can pay through, whose href is set.
export function supportLinks(): PlatformLink[] {
  return platformLinks().filter(({ support }) => support);
}

// The file the footer draws for a platform key. The footer bar is dark in both themes, so the
// white version is used when there is one. An empty string when neither file is saved.
export function footerIcon(key: string): string {
  return PLATFORM_ICONS_WHITE[key] ?? PLATFORM_ICONS[key] ?? '';
}

// The markup of one platform's icon: its icon file, both the file and its white version when
// there is one (the stylesheet shows one per theme), or a generic outline when no file is saved.
function iconMarkup({ image, white, icon }: PlatformLink): string {
  if (image === '') {
    return `<svg viewBox='0 0 24 24' aria-hidden='true' focusable='false' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' stroke-width='2'>${icon}</svg>`;
  }
  if (white === '') {
    return `<img class='panel__feed-icon' src='${image}' alt='' height='20'>`;
  }
  return `<img class='panel__feed-icon panel__feed-icon--light' src='${image}' alt='' height='20'>`
    + `<img class='panel__feed-icon panel__feed-icon--dark' src='${white}' alt='' height='20'>`;
}

// The feed link: the feed icon file when one is saved, or a generic outline when none is.
function feedAnchor(): string {
  const image = PLATFORM_ICONS.rss ?? '';
  const icon = image === ''
    ? `<svg viewBox='0 0 24 24' aria-hidden='true' focusable='false'><path d='M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16' fill='none' stroke='currentColor' stroke-linecap='round' stroke-width='2' /><circle cx='5' cy='19' r='1.5' fill='currentColor' /></svg>`
    : `<img class='panel__feed-icon' src='${image}' alt='' height='20'>`;
  return ` <a class='panel__feed' href='/rss.xml' aria-label='RSS feed' title='RSS feed'>${icon}</a>`;
}

// HTML for a set:html fragment: one icon per platform, each " <a>" when its href is set and
// " <span>" when it is not, then the feed link, so the string follows an existing link. The
// panel__feed class gives each icon the row's styling.
export function platformAnchors(): string {
  return PLATFORM_LINKS.map((platform) => {
    const { name, href, support } = platform;
    const label = `${support ? 'Read ahead on' : 'Read on'} ${name}`;
    const icon = iconMarkup(platform);
    if (href === '') {
      return ` <span class='panel__feed' title='${label}' role='img' aria-label='${label}'>${icon}</span>`;
    }
    const safe = href.replace(/&/g, '&amp;').replace(/'/g, '&#39;');
    return ` <a class='panel__feed' href='${safe}' target='_blank' rel='noopener noreferrer' aria-label='${label}' title='${label}'>${icon}</a>`;
  }).join('') + feedAnchor();
}
