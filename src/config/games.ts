import type { TabEntry } from './types';

// The Games section: one tab per game, in tab order. Each image is a thumbnail in public/app/img.
export const GAMES: readonly TabEntry[] = [
  {
    id: 'ashes-of-creation',
    title: 'Ashes of Creation',
    image: '/app/img/project-ashes-of-creation.webp',
    details:
      `<p>Senior Software Engineer at <strong>Intrepid Studios</strong> (2024 - 2026) for <a href='https://store.steampowered.com/app/4124950/Ashes_of_Creation/' target='_blank' rel='noopener noreferrer'>Ashes of Creation</a>, a node-based MMORPG.</p><p>Key contributions:</p><ul><li>Optimized character animation instances with templating and multi-threading</li><li>Created an interfaceable loading screen transition manager subsystem</li><li>Hardened mesh merge components for character creation systems</li><li>Collaborated with VFX artists on replicated gameplay effects</li></ul>`,
  },
  {
    id: 'palia',
    title: 'Palia',
    image: '/app/img/project-palia.webp',
    details:
      `<p>Game Engineer at <strong>Singularity6</strong> (2022 - 2024) for <a href='https://store.steampowered.com/app/2707930/Palia/' target='_blank' rel='noopener noreferrer'>Palia</a>, a cozy community simulation MMO for Switch and PC.</p><p>Key contributions:</p><ul><li>Implemented traversal/climbing system based on player feedback</li><li>Optimized performance for low-end hardware including mobile and Nintendo Switch</li><li>Built mass asset editing system using RPCs through UDP and TCP</li><li>Developed matchmaker working cross-team with back-end services using MQTT</li><li>Created multi-threaded asynchronous transition state machine</li><li>Collaborated on in-editor tools and Python automation with designers and tech artists</li></ul>`,
  },
  {
    id: 'life-is-strange-double-exposure',
    title: 'Life is Strange: Double Exposure',
    image: '/app/img/project-life-is-strange-double-exposure.webp',
    details:
      `<p>Senior Programmer at <strong>Deck Nine Games</strong> (2021 - 2022) for <a href='https://store.steampowered.com/app/1874000/Life_is_Strange_Double_Exposure/' target='_blank' rel='noopener noreferrer'>Life is Strange: Double Exposure</a> across multiple platforms.</p><p>Key contributions:</p><ul><li>Integrated character locomotion while directing required animation for state machines</li><li>Assisted cinematic creation using proprietary in-house tools</li><li>Mentored junior programmers with task delegation and code reviews</li></ul>`,
  },
  {
    id: 'people-of-note',
    title: 'People of Note',
    image: '/app/img/project-people-of-note.webp',
    details:
      `<p>Lead Gameplay Programmer at <strong>Iridium Studios</strong> (2020 - 2021) for <a href='https://store.steampowered.com/app/1626170/People_of_Note/' target='_blank' rel='noopener noreferrer'>People of Note</a> on PC and Switch.</p><p>Key contributions:</p><ul><li>Architected a modular character customization system supporting runtime mesh, material, and skeletal swapping</li><li>Implemented asynchronous level streaming for seamless world traversal and dynamic content loading</li><li>Built a cinematic engine supporting scripted camera sequences and in-engine cutscenes</li><li>Designed a turn-based combat system with action queuing, initiative ordering, and state-driven encounter flow</li></ul>`,
  },
];
