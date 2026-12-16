// The Writing section: one tab per volume, in tab order. A volume's tab appears once the volume
// has a published chapter. Each image is the volume's cover in public/app/img.
export interface Volume {
  volume: number;
  title: string;
  image: string;
  details: string;
}

export const VOLUMES: readonly Volume[] = [
  {
    volume: 1,
    title: 'Eidetus: Fracture',
    image: '/app/img/project-volume-1.webp',
    details:
      `<p>Lily and Luce, psypher twins raised in the ruins of Rutsubo, enroll in the Atelier, an academy in the floating city of Arkadia. They train in the twelve affinities, each a way of turning memory into power, but what they truly seek is to understand the bond they've shared since childhood, a link that lets each feel what the other feels.</p><p>Arkadia's beauty is a trap. The Atelier pits students against one another while it measures their limits and the bond between the twins, for purposes neither twin can yet imagine.</p><p>Years later, Luce is alone on the surface, in the Illum ward of Rutsubo. He grasps at the fragments of a memory that was cut away, haunted by someone he cannot recall.</p><p>What became of the twins and of the bond between them in a world that darkens the deeper each of them delves?</p><p><a href='/volumes/1/'>Start reading Eidetus: Fracture</a></p>`,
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
