// The About section: the portrait and the paragraphs beside it.
export const ABOUT_PORTRAIT = { src: '/app/img/profile-image.webp', alt: 'Patrick Petrushonis' };

export const ABOUT_PARAGRAPHS: readonly string[] = [
  'Patrick Petrushonis was born in Connecticut as the youngest son to a large family of pet and nature loving artists, readers, and good Samaritans. Following in his family\'s footsteps, he pursued a degree in nursing at the Western Connecticut State University before finding his stride in computer science. Then not long after he graduated, he caught a bit of wanderlust when vacationing in Germany and Czechia which led to the start of a brilliant journey in California.',
  'Across his career, Patrick led and managed teams as a senior software engineer with 10+ years shipping games across PC, console, and mobile at studios ranging from indie to AAA with parallel full-stack web work in multiple JS frameworks along with SDK and platform experience that spans Steamworks, PlayFab, Xbox Live, and Nintendo Switch.',
  'Beyond software, Patrick is the Founder and President of Nine Lives Ikigai, a California nonprofit public benefit corporation that promotes the health, welfare, and humane treatment of cats in need. He also writes serial prose fiction, beginning with Eidetus: Fracture, with new chapters released weekly starting January 1st 2027.',
];

// The closing line, split around its two links: the sign-up page and the contact form, which
// the home page scrolls to (data-scroll) so the fixed header does not cover it.
export const ABOUT_CLOSING = {
  lead: 'Feel free to ',
  subscribe: { label: 'subscribe for updates', href: '/subscribe' },
  middle: ' or ',
  contact: { label: 'reach out', href: '#section-contact' },
  tail: ' below about games, writing, the nonprofit, or anything else.',
} as const;
