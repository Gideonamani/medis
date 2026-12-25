const svg = (paths: string, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`;

export const icons = {
  book: (s = 18) =>
    svg('<path d="M12 6C10 4.5 7 4 3 4.5v14c4-.5 7 0 9 1.5 2-1.5 5-2 9-1.5v-14c-4-.5-7 0-9 1.5Z"/><path d="M12 6v14"/>', s),
  chevron: (s = 18) => svg('<path d="m9 5 7 7-7 7"/>', s),
  /** How much of a catalogue figure is modelled: all, some, none. */
  coverageFull: (s = 18) =>
    svg('<circle cx="12" cy="12" r="9" fill="currentColor"/><path d="m8 12 3 3 5-6" stroke="var(--surface-base)"/>', s),
  coveragePartial: (s = 18) =>
    svg('<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18Z" fill="currentColor"/>', s),
  coverageNone: (s = 18) =>
    svg('<circle cx="12" cy="12" r="9" stroke-dasharray="3 3"/>', s),
  search: (s = 18) => svg('<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>', s),
  download: (s = 18) => svg('<path d="M12 4v11"/><path d="m7 11 5 5 5-5"/><path d="M5 20h14"/>', s),
  menu: (s = 18) => svg('<path d="M4 9h16"/><path d="M10 15h10"/>', s),
  home: (s = 18) =>
    svg('<path d="m3 11 9-8 9 8"/><path d="M5 9.5V21h5v-6h4v6h5V9.5"/>', s),
  gamepad: (s = 18) =>
    svg('<rect x="2" y="7" width="20" height="11" rx="5.5"/><path d="M6 12.5h4"/><path d="M8 10.5v4"/><path d="M15.5 11.5h.01"/><path d="M18 13.5h.01"/>', s),
  cube: (s = 18) =>
    svg('<path d="M12 2 3 7v10l9 5 9-5V7l-9-5Z"/><path d="M12 22V12"/><path d="m21 7-9 5-9-5"/>', s),
  grid: (s = 18) =>
    svg('<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>', s),
  timeline: (s = 18) =>
    svg('<path d="M3 12h4l3-7 4 14 3-7h4"/>', s),
  arrowLeft: (s = 18) =>
    svg('<path d="m15 18-6-6 6-6"/>', s),
  undo: (s = 18) =>
    svg('<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>', s),
  redo: (s = 18) =>
    svg('<path d="m15 14 5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>', s),
  eye: (s = 18) =>
    svg('<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>', s),
  eyeOff: (s = 18) =>
    svg('<path d="M9.9 4.2A10.9 10.9 0 0 1 12 4c6.5 0 10 8 10 8a18.5 18.5 0 0 1-2.2 3.2"/><path d="M6.6 6.6A18.3 18.3 0 0 0 2 12s3.5 8 10 8a10.4 10.4 0 0 0 5.4-1.6"/><path d="M14.1 14.1a3 3 0 0 1-4.2-4.2"/><path d="m2 2 20 20"/>', s),
  /** Some of a group shows: the upper lid whole, the lower one broken. */
  eyeHalf: (s = 18) =>
    svg('<path d="M2 12s3.5-7 10-7 10 7 10 7"/><path d="M2 12s3.5 7 10 7 10-7 10-7" stroke-dasharray="2.4 2.6"/><circle cx="12" cy="12" r="3"/>', s),
  settings: (s = 18) =>
    svg('<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>', s),
  isolate: (s = 18) =>
    svg('<circle cx="12" cy="12" r="3"/><path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/>', s),
  ghost: (s = 18) =>
    svg('<circle cx="12" cy="12" r="9" stroke-dasharray="3 3"/><circle cx="12" cy="12" r="4"/>', s),
  focus: (s = 18) =>
    svg('<circle cx="12" cy="12" r="3"/><path d="M12 2v4"/><path d="M12 18v4"/><path d="M2 12h4"/><path d="M18 12h4"/>', s),
  reset: (s = 18) =>
    svg('<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>', s),
  share: (s = 18) =>
    svg('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4"/><path d="m15.4 6.5-6.8 4"/>', s),
  ping: (s = 18) => svg('<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/>', s),
  qr: (s = 18) =>
    svg('<path d="M4 4h6v6H4z"/><path d="M14 4h6v6h-6z"/><path d="M4 14h6v6H4z"/><path d="M14 14h2v2h-2z"/><path d="M18 14h2v2h-2z"/><path d="M14 18h2v2h-2z"/><path d="M18 18h2v2h-2z"/>', s),
  camera: (s = 18) =>
    svg('<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3Z"/><circle cx="12" cy="13" r="3"/>', s),
  flag: (s = 18) =>
    svg('<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/>', s),
  layers: (s = 18) =>
    svg('<path d="m12 2 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5"/><path d="m3 17 9 5 9-5"/>', s),
  sliders: (s = 18) =>
    svg('<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="18" y1="16" x2="22" y2="16"/>', s),
  scissors: (s = 18) =>
    svg('<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.12 15.88"/><path d="M14.47 14.48 20 20"/><path d="M8.12 8.12 12 12"/>', s),
  play: (s = 18) =>
    svg('<polygon points="6 4 20 12 6 20 6 4"/>', s),
  /** A point on a part with its label: a part's features. */
  callout: (s = 18) => svg('<circle cx="6" cy="17.5" r="2.5"/><path d="m8 15.5 4-5.5"/><rect x="10" y="3.5" width="11" height="6.5" rx="2"/>', s),
  grip: (s = 18) => svg('<path d="M5 8h14"/><path d="M5 12h14"/><path d="M5 16h14"/>', s),
  bars: (s = 18) => svg('<path d="M5 20v-9"/><path d="M12 20V4"/><path d="M19 20v-6"/>', s),
  pause: (s = 18) =>
    svg('<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>', s),
  fullscreen: (s = 18) =>
    svg('<path d="M8 3H5a2 2 0 0 0-2 2v3"/><path d="M21 8V5a2 2 0 0 0-2-2h-3"/><path d="M3 16v3a2 2 0 0 0 2 2h3"/><path d="M16 21h3a2 2 0 0 0 2-2v-3"/>', s),
  help: (s = 18) =>
    svg('<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>', s),
  panelRight: (s = 18) =>
    svg('<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="15" y1="3" x2="15" y2="21"/>', s),
  sunMoon: (s = 18) =>
    svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.9 4.9 1.4 1.4"/><path d="m17.7 17.7 1.4 1.4"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.3 17.7-1.4 1.4"/><path d="m19.1 4.9-1.4 1.4"/>', s),
  activity: (s = 18) =>
    svg('<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>', s),
  check: (s = 16) =>
    svg('<polyline points="20 6 9 17 4 12"/>', s),
  clock: (s = 16) =>
    svg('<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/>', s),
  alert: (s = 16) =>
    svg('<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>', s),
  close: (s = 18) =>
    svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>', s),
  externalLink: (s = 15) =>
    svg('<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>', s),
};
