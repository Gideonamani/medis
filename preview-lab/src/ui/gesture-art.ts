/** Small drawings of each gesture: what you touch (a part, or empty space) and how. */

const svg = (body: string) =>
  `<svg class="guide-art" viewBox="0 0 80 56" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

/** A part, as a little block; dashed when it has been hidden. */
const part = (x: number, y: number, dashed = false) =>
  `<path d="M${x} ${y - 14}l12 7v14l-12 7-12-7v-14Zm-12 7 12 7 12-7m-12 7v14"${dashed ? ' stroke-dasharray="3 4" opacity="0.6"' : ''}/>`;

/** A fingertip. */
const finger = (x: number, y: number) => `<circle class="guide-hot" cx="${x}" cy="${y}" r="6" />`;

/** One ring for a tap, two for a double tap. */
const rings = (x: number, y: number, count: 1 | 2) =>
  `<circle class="guide-ring" cx="${x}" cy="${y}" r="10" />` +
  (count === 2 ? `<circle class="guide-ring" cx="${x}" cy="${y}" r="14.5" />` : '');

/** A line with a head at the far end. */
const arrow = (x1: number, y1: number, x2: number, y2: number) => {
  const angle = Math.atan2(y2 - y1, x2 - x1);
  const head = (turn: number) =>
    `${(x2 - 6 * Math.cos(angle + turn)).toFixed(1)} ${(y2 - 6 * Math.sin(angle + turn)).toFixed(1)}`;
  return `<path d="M${x1} ${y1}L${x2} ${y2}M${head(0.6)}L${x2} ${y2}L${head(-0.6)}" />`;
};

/** The screen with its controls, for hiding and showing them. */
const screen =
  '<rect x="24" y="4" width="32" height="48" rx="5" /><path d="M24 13h32M24 42h32" stroke-dasharray="3 3" />';

/** A mouse with one button or the wheel picked out. */
const mouse = (x: number, hot: 'left' | 'right' | 'wheel') => {
  const fill = {
    left: `<path class="guide-hot" d="M${x} 9a12 12 0 0 0-12 12v3h12Z" />`,
    right: `<path class="guide-hot" d="M${x} 9a12 12 0 0 1 12 12v3h-12Z" />`,
    wheel: `<rect class="guide-hot" x="${x - 3}" y="15" width="6" height="11" rx="3" />`,
  }[hot];
  return `${fill}<rect x="${x - 12}" y="9" width="24" height="38" rx="12" /><path d="M${x - 12} 24h24M${x} 9v15" />`;
};

export const touchArt = {
  rotate: svg(`${finger(40, 36)}<path d="M18 30a22 18 0 0 1 44 0" />${arrow(61, 24, 62, 32)}${arrow(19, 24, 18, 32)}`),
  zoom: svg(`${finger(31, 34)}${finger(49, 22)}${arrow(25, 39, 13, 48)}${arrow(55, 17, 67, 8)}`),
  pan: svg(`${finger(20, 22)}${finger(20, 40)}${arrow(32, 22, 62, 22)}${arrow(32, 40, 62, 40)}`),
  select: svg(`${part(32, 24)}${rings(49, 37, 1)}${finger(49, 37)}`),
  hide: svg(`${part(29, 22, true)}${rings(50, 37, 2)}${finger(50, 37)}`),
  restore: svg(`${rings(22, 30, 2)}${finger(22, 30)}${arrow(38, 30, 46, 30)}${part(62, 28)}`),
  clear: svg(`${screen}${rings(40, 28, 1)}${finger(40, 28)}`),
  options: svg(`${part(20, 22)}${finger(33, 36)}<path class="guide-ring" d="M33 26a10 10 0 1 1-10 10" /><path d="M52 16h20M52 28h20M52 40h13" />`),
};

/** A touchpad with fingertips on it. */
const pad = (x: number, fingers: number[]) =>
  `<rect x="${x - 17}" y="11" width="34" height="34" rx="6" />` +
  fingers.map((dx) => `<circle class="guide-hot" cx="${x + dx}" cy="28" r="4" />`).join('');

/** One ring round a fingertip for a tap, two for a double tap. */
const padRings = (x: number, count: 1 | 2) =>
  `<circle class="guide-ring" cx="${x}" cy="28" r="7.5" />` +
  (count === 2 ? `<circle class="guide-ring" cx="${x}" cy="28" r="11" />` : '');

/** The Shift key. */
const shiftKey = '<rect x="3" y="18" width="20" height="20" rx="4" /><path d="M13 23l-6 6h3.5v5h5v-5h3.5Z" />';

export const touchpadArt = {
  rotate: svg(`${pad(40, [0])}<path d="M18 30a22 18 0 0 1 8-17M62 30a22 18 0 0 0-8-17" />${arrow(19, 25, 18, 33)}${arrow(61, 25, 62, 33)}`),
  zoom: svg(`${pad(30, [-6, 6])}${arrow(60, 26, 60, 10)}${arrow(60, 30, 60, 46)}`),
  pan: svg(`${shiftKey}${pad(44, [0])}${arrow(65, 28, 77, 28)}`),
  select: svg(`${pad(22, [0])}${padRings(22, 1)}${part(58, 28)}`),
  hide: svg(`${pad(22, [0])}${padRings(22, 2)}${part(58, 28, true)}`),
  restore: svg(`${pad(22, [0])}${padRings(22, 2)}${arrow(42, 28, 48, 28)}${part(64, 28)}`),
  clear: svg(`${pad(20, [0])}${padRings(20, 1)}<g transform="translate(20 0)">${screen}</g>`),
  options: svg(`${pad(22, [-5, 5])}<rect x="44" y="12" width="28" height="32" rx="4" /><path d="M50 20h16M50 28h16M50 36h10" />`),
};

export const mouseArt = {
  rotate: svg(`${mouse(40, 'left')}<path d="M18 30a22 18 0 0 1 8-17M62 30a22 18 0 0 0-8-17" />${arrow(19, 25, 18, 33)}${arrow(61, 25, 62, 33)}`),
  zoom: svg(`${mouse(34, 'wheel')}${arrow(58, 26, 58, 10)}${arrow(58, 30, 58, 46)}`),
  pan: svg(`${mouse(28, 'right')}${arrow(48, 28, 70, 28)}`),
  select: svg(`${mouse(22, 'left')}${part(58, 28)}`),
  hide: svg(`${mouse(22, 'left')}${part(58, 28, true)}<path class="guide-ring" d="M6 12l-3-4M10 8 9 3" />`),
  restore: svg(`${mouse(22, 'left')}<path class="guide-ring" d="M6 12l-3-4M10 8 9 3" />${arrow(40, 28, 46, 28)}${part(64, 28)}`),
  clear: svg(`${mouse(20, 'left')}<g transform="translate(20 0)">${screen}</g>`),
  options: svg(`${mouse(22, 'right')}<rect x="44" y="12" width="28" height="32" rx="4" /><path d="M50 20h16M50 28h16M50 36h10" />`),
};
