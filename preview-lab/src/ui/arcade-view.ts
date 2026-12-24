import {
  currentDayStreak,
  dayKey,
  INTERNALS_QUESTION_SECONDS,
  QUESTION_SECONDS,
  ROUND_LENGTH,
  type ArcadeMode,
} from '../arcade/arcade-game.ts';
import { loadStats, setTimedRounds, timedRounds } from '../arcade/arcade-store.ts';
import { QUICK_ROUND } from '../arcade/quick-fire.ts';
import { maxPoints, teardownBestKey, TEARDOWN_ACTIVITIES, TEARDOWN_LEVELS } from '../arcade/teardown-order.ts';
import { QUIZ_BANKS } from '../quiz/quiz-banks.ts';
import { quizBestKey } from '../quiz/quiz-game.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';

export const ARCADE_GAMES: { mode: ArcadeMode; title: string; short: string; long: string }[] = [
  {
    mode: 'find',
    title: 'Find the part',
    short: 'See a name, tap the part',
    long: 'See a name, then click that part on the model.',
  },
  {
    mode: 'job',
    title: 'What does this?',
    short: 'Read the job, tap the part that does it',
    long: 'Read a job description, then click the part that does it.',
  },
  {
    mode: 'internals',
    title: 'Find the internals',
    short: 'Peel back covers to find parts inside',
    long: 'Double-tap outer housings to hide them and find the internal part.',
  },
  {
    mode: 'missing-snap', title: 'Missing Parts · Medium',
    short: 'Drag each part onto its mount', long: 'Pick a part from the tray and drag it onto its mount.',
  },
  {
    mode: 'missing-recall', title: 'Missing Parts · Hard',
    short: 'Type the names', long: 'Type the names of the missing parts. Three mistakes end the round.',
  },
  {
    mode: 'quick', title: 'Quick Fire',
    short: 'Read a clue, tap the part, beat the clock',
    long: 'Ten quick clues about names, functions, materials and types. Explode the engine to reach the parts inside.',
  },
  {
    mode: 'teardown', title: 'Teardown order',
    short: 'Take something apart, then rebuild it',
    long: 'Pick a cylinder, magneto, alternator, starter or fuel pump, drag its parts off in an order that works, then put them back.',
  },
];

/** Listed so students know what is coming; see issue #53. */
const UPCOMING = ['Trace the flow', 'Fault finder', 'Spot the defect', 'IPC match'];

/** The best score: 'Best 4/5' in a phone row's right-hand column, 'Best 4 / 5' under a card's text on computers. */
const bestMarkup = (value: string | number, total: number) =>
  `<span class="arcade-best"><span class="narrow-text">Best ${value}/${total}</span><span class="wide-text">Best ${value} / ${total}</span></span>`;
/** The button on a card (computers only): play icon, name, chevron. */
const cueMarkup = (label: string) => `${icons.play(24)}<span class="arcade-cue-label">${label}</span>${icons.chevron(24)}`;

/** Teardown order: what there is to take apart. */
export function renderTeardownList(container: HTMLElement): void {
  const { best } = loadStats();
  container.innerHTML = `
    <header class="page-header">
      <a class="icon-link" href="#/arcade" aria-label="Back to Arcade">${icons.arrowLeft(24)}</a>
      <span class="page-header-title">Teardown order</span>
    </header>
    <main class="arcade">
      <h1>What to take apart <span>Drag its parts off, then put them back</span></h1>
      <section class="arcade-games" aria-label="Things to take apart">
        <ul>
          ${TEARDOWN_ACTIVITIES.map((activity) => {
            const scores = (['off', 'on'] as const).map((way) => best[teardownBestKey(activity, way)]).filter((score) => score !== undefined);
            const about = `${TEARDOWN_LEVELS[activity.level]} · ${activity.pieces.length} moves`;
            return `
            <li>
              <a class="arcade-game" href="#/arcade/teardown/${encodeURIComponent(activity.id)}">
                <span class="menu-row-text">
                  <strong>${escapeHtml(activity.title)}</strong>
                  <small class="narrow-text">${about}</small>
                  <small class="wide-text">${escapeHtml(activity.summary)}. ${about}.</small>
                </span>
                ${scores.length ? bestMarkup(Math.max(...scores), maxPoints(activity)) : ''}
                <span class="button-outline arcade-play-cue" aria-hidden="true">${cueMarkup('Play')}</span>
                ${icons.chevron(18)}
              </a>
            </li>`;
          }).join('')}
        </ul>
      </section>
      <p class="arcade-note"><strong>Manual order</strong> follows a maintenance manual. <strong>Practice</strong> comes from the model's own shapes: a part only waits for what is in its way.</p>
    </main>`;
}

export function renderArcadeView(container: HTMLElement): void {
  const stats = loadStats();
  const best = Math.max(stats.best.find ?? -1, stats.best.job ?? -1, stats.best.internals ?? -1);
  const stat = (value: string | number, label: string) => `<div><dt>${label}</dt><dd>${value}</dd></div>`;

  container.innerHTML = `
    <main class="arcade">
      <h1>Arcade <span>Practise on the engine</span></h1>
      <dl class="stat-strip">
        ${stat(currentDayStreak(stats, dayKey(new Date())), 'day streak')}
        ${stat(best < 0 ? '–' : `${best}/${ROUND_LENGTH}`, 'personal best')}
        ${stat(stats.rounds, stats.rounds === 1 ? 'round' : 'rounds')}
      </dl>

      <button class="menu-row arcade-timed" role="switch" aria-checked="${timedRounds()}">
        <span class="menu-row-text">Timed round<small>${QUESTION_SECONDS}s normally · ${INTERNALS_QUESTION_SECONDS}s for internals</small></span>
        <span class="switch" aria-hidden="true"></span>
      </button>

      <section class="arcade-games" aria-label="Games">
        <h2>Games</h2>
        <ul>
          ${ARCADE_GAMES.map(
            (game, index) => `
            <li>
              <a class="arcade-game" href="#/arcade/${game.mode}">
                <span class="menu-row-text">
                  <strong>${game.title}</strong>
                  <small class="narrow-text">${game.short}</small>
                  <small class="wide-text">${game.long}</small>
                </span>
                ${game.mode.startsWith('missing-') ? bestMarkup(stats.best[game.mode] ?? '–', game.mode === 'missing-snap' ? 5 : 10) : ''}
                ${game.mode === 'quick' ? bestMarkup(stats.best.quick ?? '–', QUICK_ROUND) : ''}
                <span class="${index === 0 ? 'button-primary' : 'button-outline'} arcade-play-cue" aria-hidden="true">${cueMarkup('Play')}</span>
                ${icons.chevron(18)}
              </a>
            </li>`
          ).join('')}
        </ul>
      </section>

      <section class="arcade-games" aria-label="Quizzes">
        <h2>Quizzes</h2>
        <ul>
          ${QUIZ_BANKS.map((bank) => {
            const best = stats.best[quizBestKey(bank)];
            const count = `${bank.draw} questions from ${bank.questions.length}`;
            return `
            <li>
              <a class="arcade-game" href="#/arcade/quiz/${encodeURIComponent(bank.id)}">
                <span class="menu-row-text">
                  <strong>${escapeHtml(bank.title)}</strong>
                  <small class="narrow-text">${count}</small>
                  <small class="wide-text">${count}, ${escapeHtml(bank.summary)}.</small>
                </span>
                ${best === undefined ? '' : bestMarkup(best, bank.draw)}
                <span class="button-outline arcade-play-cue" aria-hidden="true">${cueMarkup('Start')}</span>
                ${icons.chevron(18)}
              </a>
            </li>`;
          }).join('')}
        </ul>
      </section>

      <details class="arcade-upcoming">
        <summary>Upcoming games (${UPCOMING.length}) <span></span></summary>
        <ul>${UPCOMING.map((name) => `<li>${name}</li>`).join('')}</ul>
      </details>
    </main>
  `;

  const timed = container.querySelector<HTMLButtonElement>('.arcade-timed')!;
  timed.addEventListener('click', () => {
    const on = timed.getAttribute('aria-checked') !== 'true';
    timed.setAttribute('aria-checked', String(on));
    setTimedRounds(on);
  });
}
