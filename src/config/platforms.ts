// Where else the volumes are read or supported, shown under every chapter. A link renders only when
// its href is not empty; the Royal Road address is the fiction's page, whose followers, ratings and
// reviews are what the site's readers can add to.
export interface PlatformLink {
  label: string;
  href: string;
}

export const PLATFORM_LINKS: readonly PlatformLink[] = [
  { label: 'Read on Royal Road', href: '' },
  { label: 'Support on Patreon', href: '' },
  { label: 'Support on Ream', href: '' },
];
