import { platformAnchors } from './platforms';

// The Writing section: one tab per volume, in tab order. A volume's tab appears once the volume
// has a published chapter. Each image is the volume's cover in public/app/img.
// The front matter of a volume's table of contents page: an advance-review notice, the title page lines
// under the volume's title, and the copyright page. A volume without `front` shows none of them.
export interface VolumeFront {
  noticeHeading: string;
  noticeSubheading: string;
  notice: readonly string[];
  format: string;
  byline: string;
  copyright: readonly string[];
  inquiry: string;
  inquiryLink: { label: string; href: string };
}

export interface Volume {
  volume: number;
  title: string;
  image: string;
  details: string;
  front?: VolumeFront;
}

export const VOLUMES: readonly Volume[] = [
  {
    volume: 1,
    title: 'Eidetus: Fracture',
    image: '/app/img/project-volume-1.webp',
    details:
      `<p>Lily and Luce, psypher twins raised in the ruins of Rutsubo, enroll in the Atelier, an academy in the floating city of Arkadia. They train in the twelve affinities, each a way of turning memory into power, but what they truly seek is to understand the bond they've shared since childhood, a link that lets each feel what the other feels.</p><p>Arkadia's beauty is a trap. The Atelier pits students against one another while it measures their limits and the bond between the twins, for purposes neither twin can yet imagine.</p><p>Years later, Luce is alone on the surface, in the Illum ward of Rutsubo. He grasps at the fragments of a memory that was cut away, haunted by someone he cannot recall.</p><p>What became of the twins and of the bond between them in a world that darkens the deeper each of them delves?</p><p><a href='/volumes/1/'>Start reading Eidetus: Fracture</a>${platformAnchors()} <a class='panel__feed' href='/rss.xml' aria-label='RSS feed' title='RSS feed'><svg viewBox='0 0 24 24' aria-hidden='true' focusable='false'><path d='M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16' fill='none' stroke='currentColor' stroke-linecap='round' stroke-width='2' /><circle cx='5' cy='19' r='1.5' fill='currentColor' /></svg></a></p>`,
    front: {
      noticeHeading: 'ADVANCE REVIEW COPY',
      noticeSubheading: 'Uncorrected Proof — Not for Sale',
      notice: [
        'This is an advance uncorrected proof.',
        'This uncorrected proof is published on this website for review. It is not for sale, and it may not be resold.',
        'This proof has not been fully copyedited or proofread. Errors, placeholder text, and temporary images may appear, and the text, pagination, and design may change before publication. Please check all quotations against the finished book before quoting from it in print, online, or in broadcast media.',
      ],
      format: 'A Novel',
      byline: 'P. W. Petrushonis',
      copyright: [
        'Copyright © 2027 by Patrick William Petrushonis',
        'All rights reserved. No part of this book may be reproduced or transmitted in any form or by any means, electronic or mechanical, including photocopying, recording, or any information storage and retrieval system, without written permission from the author, except for brief quotations in a review.',
        `This book is a work of fiction. Names, characters, places, and incidents are the product of the author's imagination or are used fictitiously. Any resemblance to actual events, locales, or persons, living or dead, is coincidental.`,
        'Independently published.',
        'ISBN, publication date, and price to be announced.',
        'Cover art and design by Kimberly Carbonari.',
      ],
      inquiry: 'For review and publicity inquiries, see the',
      inquiryLink: { label: 'contact section', href: '/#section-contact' },
    },
  },
  {
    volume: 2,
    title: 'Volume 2',
    image: '/app/img/project-volume-2.webp',
    details:
      `<p>Placeholder description for Volume 2 - replace with the real series description. New chapters release weekly.</p><p><a href='/volumes/2/'>Start reading Volume 2</a></p>`,
  },
  {
    volume: 3,
    title: 'Volume 3',
    image: '/app/img/project-volume-3.webp',
    details:
      `<p>Placeholder description for Volume 3 - replace with the real series description. New chapters release weekly.</p><p><a href='/volumes/3/'>Start reading Volume 3</a></p>`,
  },
];
