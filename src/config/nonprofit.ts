// The Nonprofit section of the home page: its name, logo, paragraphs and link.
export interface NonprofitLink {
  label: string;
  href: string;
}

export const NONPROFIT_NAME = 'Nine Lives Ikigai';

export const NONPROFIT_LOGO = { src: '/app/img/nonprofit-logo.webp', alt: 'Nine Lives Ikigai logo' };

export const NONPROFIT_ROLE = 
  'Patrick Petrushonis serves as the President and Founder of Nine Lives Ikigai, Inc. a California nonprofit public benefit corporation, established in April 2026.';

export const NONPROFIT_MISSION = 
  'We promote the health, welfare, and humane treatment of cats in need, including through trap-neuter-return (TNR) programs, foster care, adoption services, and veterinary assistance for stray, feral, rescued, and owner-surrendered cats, and we educate the public on responsible cat ownership and humane population management.';

export const NONPROFIT_LINK: NonprofitLink = {
  label: 'Help Save a Cat',
  href: 'https://ninelivesikigai.org/adopt',
};
