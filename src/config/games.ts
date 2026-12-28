import type { TabEntry } from './types';

// The Games section: one tab per game, in tab order. Each image is a thumbnail in public/app/img.
export const GAMES: readonly TabEntry[] = [
  {
    id: 'ashes-of-creation',
    title: 'Ashes of Creation',
    image: '/app/img/project-ashes-of-creation.webp',
    details:
      `<p>Senior Software Engineer - Game Engine at <strong>Intrepid Studios</strong></p><p>Shipped <a href='https://store.steampowered.com/app/4124950/Ashes_of_Creation/' target='_blank' rel='noopener noreferrer'>Ashes of Creation</a> (node-based MMO) to PC Early Access</p><p>Key contributions:</p><ul><li>Mentored an engineer on mesh-merge and appearance code, teaching helper functions, up-front array memory reservation, and engine template utilities</li><li>Organized a cross-discipline extension of the sequencer with art for dynamic shorts driven by character data; resolved held-item component ownership with the combat gameplay team</li><li>Maintained CI/CD pipelines for Windows (Clang/CMake) and Linux (GCC); reduced iteration time</li><li>Deployed Prometheus/Grafana for game server fleet and Loki + Alloy for log aggregation; instrumented tick latency and economy events and correlated metrics with logs during triage</li><li>Optimized character animation, appearance, mesh merge, proxies, replication, and subsystems at scale; extended the Unreal animation system for proxies with Animation Blueprint templates across varying skeletons</li></ul>`,
  },
  {
    id: 'palia',
    title: 'Palia',
    image: '/app/img/project-palia.webp',
    details:
      `<p>Game Engineer at <strong>Singularity6</strong></p><p>Released <a href='https://store.steampowered.com/app/2707930/Palia/' target='_blank' rel='noopener noreferrer'>Palia</a>, live-service MMO, on PC and Switch</p><p>Key contributions:</p><ul><li>Built developer tooling to accelerate live-service iteration; developed Maya and 3ds Max plugin integrations in Python for animators working in Unreal Engine 5</li><li>Designed async transition manager and data persistence system for concurrent PC/Switch play</li><li>Integrated PlayFab and MQTT for matchmaking, persistent account state, and failure recovery; used PlayFab telemetry events to build heatmaps of player cooperation in Palia</li><li>Built mantling animation system</li></ul>`,
  },
  {
    id: 'life-is-strange-double-exposure',
    title: 'Life is Strange: Double Exposure',
    image: '/app/img/project-life-is-strange-double-exposure.webp',
    details:
      `<p>Senior Programmer at <strong>Deck Nine Games</strong></p><p>Developed Life is Strange (<a href='https://store.steampowered.com/app/936790/Life_is_Strange_True_Colors/' target='_blank' rel='noopener noreferrer'>True Colors</a> / <a href='https://store.steampowered.com/app/1874000/Life_is_Strange_Double_Exposure/' target='_blank' rel='noopener noreferrer'>Double Exposure</a>) for PC, PlayStation, Switch, and Xbox</p><p>Key contributions:</p><ul><li>Mentored junior programmers on architecture and code review practices, walking through their reasoning to locate knowledge gaps and teach fixes</li><li>Built designer-facing tools for cinematics, interactive sequences, and character locomotion</li></ul>`,
  },
  {
    id: 'people-of-note',
    title: 'People of Note',
    image: '/app/img/project-people-of-note.webp',
    details:
      `<p>Gameplay Engineer at <strong>Iridium Studios</strong></p><p>Developed <a href='https://store.steampowered.com/app/1626170/People_of_Note/' target='_blank' rel='noopener noreferrer'>People of Note</a>, music-based JRPG, for PC and Switch</p><p>Key contributions:</p><ul><li>Architected character customization, async level streaming, cinematic engine, and turn-based combat</li></ul>`,
  },
];

// The Indie section: one tab per game, in tab order. Each image is a thumbnail in
// public/app/img.
export const INDIE_GAMES: readonly TabEntry[] = [
  {
    id: 'eidetus',
    title: 'Eidetus',
    image: '/app/img/project-eidetus.webp',
    details:
      `<p>Lead Software Engineer at <strong>Expletive Studios</strong></p><p>Released <a href='https://store.steampowered.com/app/681710/Eidetus/' target='_blank' rel='noopener noreferrer'>Eidetus</a>, competitive multiplayer deck builder, on PC to Early Access</p><p>Key contributions:</p><ul><li>Led production through team meetings, tasking, and initiatives; conducted talent outreach for the team</li><li>Built Jenkins CI/CD pipeline for rapid iteration to Steamworks</li></ul>`,
  },
];
