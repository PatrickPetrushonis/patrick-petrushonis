// One social link of the footer. The icon names the platform whose icon file the footer draws.
export interface FooterSocial {
  label: string;
  href: string;
  icon: 'github' | 'goodreads' | 'instagram' | 'linkedin';
}

// Footer text. The two lines are separated by a line break on narrow screens
// and by a space on wide screens.
export const FOOTER_LINE_ONE = 'Copyright © Patrick William Petrushonis.';
export const FOOTER_LINE_TWO = 'All rights reserved.';

// Lines shown above the signature, one per line. An empty list shows none.
export const FOOTER_NOTES: readonly string[] = [];

// Social links shown as icons above the notes. Each has a label, an href and an icon
// ('github', 'goodreads', 'instagram' or 'linkedin'), the key of the platform's icon file in
// config/platform_icons.ts. An empty list shows none.
//   { label: 'Instagram', href: 'https://www.instagram.com/name/', icon: 'instagram' }
export const FOOTER_SOCIAL: readonly FooterSocial[] = [
  { label: 'LinkedIn', href: 'https://www.linkedin.com/in/patrick-petrushonis/', icon: 'linkedin' },
  { label: 'GitHub', href: 'https://github.com/PatrickPetrushonis', icon: 'github' },
  { label: 'Instagram', href: 'https://www.instagram.com/pat.w.pet', icon: 'instagram' },
  { label: 'Goodreads', href: 'https://www.goodreads.com/pwpetrushonis', icon: 'goodreads' },
];
