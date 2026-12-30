// Where else the volumes are read or supported. The Writing panel of volume 1 shows an icon for
// each, after the start link: a link when its href is set, a plain icon when it is empty. The
// latest released chapter shows each `support` link whose href is set in place of its next-chapter
// link. `image` is the platform's own icon file under public/ (for example
// '/app/img/platform-patreon.svg'); while it is empty the icon is a generic outline drawn from
// `icon`, the SVG shapes of a 24 x 24 icon. Each href is the platform's home page until the page
// of the series is known.
export interface PlatformLink {
  name: string;
  href: string;
  support: boolean;
  image: string;
  icon: string;
}

export const PLATFORM_LINKS: readonly PlatformLink[] = [
  { name: 'Royal Road', href: 'https://www.royalroad.com', support: false, image: '', icon: `<path d='M12 6c-2-1.5-5-2-8-2v14c3 0 6 .5 8 2 2-1.5 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14' />` },
  { name: 'Patreon', href: 'https://www.patreon.com', support: true, image: '', icon: `<path d='M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z' />` },
  { name: 'Ream', href: 'https://reamstories.com', support: true, image: '', icon: `<path d='M7 4h10v16l-5-4-5 4z' />` },
];

// The links whose href is set.
export function platformLinks(): PlatformLink[] {
  return PLATFORM_LINKS.filter(({ href }) => href !== '');
}

// The links a reader can pay through, whose href is set.
export function supportLinks(): PlatformLink[] {
  return platformLinks().filter(({ support }) => support);
}

// HTML for a set:html fragment: one icon per platform, each " <a>" when its href is set and
// " <span>" when it is not, so the string follows an existing link. The panel__feed class gives
// the icon the feed icon's styling.
export function platformAnchors(): string {
  return PLATFORM_LINKS.map(({ name, href, support, image, icon }) => {
    const label = `${support ? 'Support on' : 'Read on'} ${name}`;
    const svg = image !== ''
      ? `<img src='${image}' alt='' width='24' height='24'>`
      : `<svg viewBox='0 0 24 24' aria-hidden='true' focusable='false' fill='none' stroke='currentColor' stroke-linecap='round' stroke-linejoin='round' stroke-width='2'>${icon}</svg>`;
    if (href === '') {
      return ` <span class='panel__feed' title='${label}' role='img' aria-label='${label}'>${svg}</span>`;
    }
    const safe = href.replace(/&/g, '&amp;').replace(/'/g, '&#39;');
    return ` <a class='panel__feed' href='${safe}' target='_blank' rel='noopener noreferrer' aria-label='${label}' title='${label}'>${svg}</a>`;
  }).join('');
}
