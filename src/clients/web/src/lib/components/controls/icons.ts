/** SVG path data for every Altar icon, drawn on a 24 × 24 grid. Render one with `Icon`. */

const circle = (cx: number, cy: number, r: number): string =>
  `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;

const box = (x: number, y: number, width: number, height: number, r: number): string =>
  `M${x + r} ${y}h${width - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${height - 2 * r}a${r} ${r} 0 0 1 ${-r} ${r}` +
  `h${2 * r - width}a${r} ${r} 0 0 1 ${-r} ${-r}v${2 * r - height}a${r} ${r} 0 0 1 ${r} ${-r}Z`;

export const icons = {
  arrow: "M5 12h14 M12 5l7 7-7 7",
  atelier: "M12 19l7-7 3 3-7 7-3-3z M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z",
  atlas: "M12 2 2 7l10 5 10-5-10-5z M2 17l10 5 10-5 M2 12l10 5 10-5",
  bell: "M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9 M13.7 21a2 2 0 0 1-3.4 0",
  bridge: "M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z",
  browser: `${circle(12, 12, 10)} M2 12h20 M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z`,
  check: "M20 6 9 17l-5-5",
  chevron: "M9 18l6-6-6-6",
  clock: `${circle(12, 12, 10)} M12 6v6l4 2`,
  close: "M18 6 6 18 M6 6l12 12",
  collapse: "M11 17l-5-5 5-5 M18 17l-5-5 5-5",
  execution: `${box(3, 4, 18, 16, 2)} M7 9l3 3-3 3 M13 15h4`,
  expand: "M13 17l5-5-5-5 M6 17l5-5-5-5",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6",
  folder: "M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z",
  folderManaged: `M10.5 21H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2v3 ${circle(17.5, 16.5, 2.5)} M17.5 12v1.5 M17.5 19.5V21 M21.5 16.5H20 M15 16.5h-1.5`,
  grid: `${box(3, 3, 7, 7, 1)} ${box(14, 3, 7, 7, 1)} ${box(14, 14, 7, 7, 1)} ${box(3, 14, 7, 7, 1)}`,
  info: `${circle(12, 12, 10)} M12 16v-4 M12 8h.01`,
  inspector: `${box(3, 3, 18, 18, 2)} M15 3v18`,
  laptop: `${box(4, 4, 16, 11, 1.5)} M2 19h20`,
  lock: `${box(3, 11, 18, 11, 2)} M7 11V7a5 5 0 0 1 10 0v4`,
  loom: `${circle(18, 5, 3)} ${circle(6, 12, 3)} ${circle(18, 19, 3)} M8.6 13.5l6.8 4 M15.4 6.5l-6.8 4`,
  nexus: `${circle(12, 5, 2.5)} ${circle(5, 19, 2.5)} ${circle(19, 19, 2.5)} M11 7.3 6.2 16.7 M13 7.3l4.8 9.4 M7.5 19h9`,
  orb: `${circle(12, 12, 9)} ${circle(12, 12, 4)}`,
  phone: `${box(7, 2, 10, 20, 2)} M12 18h.01`,
  plus: "M12 5v14 M5 12h14",
  portal: "M18 10h-1.3A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z",
  scavenger: `${circle(11, 11, 7)} M21 21l-4.4-4.4`,
  settings: `${circle(12, 12, 3)} M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 0 1-4 0v-.1A1.7 1.7 0 0 0 9 19.4a1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 0 1 0-4h.1A1.7 1.7 0 0 0 4.6 9a1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 0 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 0 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z`,
  sigil: `${circle(7.5, 15.5, 4.5)} M10.7 12.3 21 2 M16 7l3 3 M18.5 4.5l2 2`,
  soulstone: "M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7z M3.3 7l8.7 5 8.7-5 M12 22V12",
  terminal: "M4 17l6-6-6-6 M12 19h8",
  up: "M15 18l-6-6 6-6",
  user: `M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 ${circle(12, 7, 4)}`,
  users: `M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 ${circle(9, 7, 4)} M23 21v-2a4 4 0 0 0-3-3.9 M16 3.1a4 4 0 0 1 0 7.8`,
  warning: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z M12 9v4 M12 17h.01",
} as const;

export type IconName = keyof typeof icons;
