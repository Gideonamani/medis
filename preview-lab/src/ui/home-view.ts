import homePictures from '../../registry/home-pictures.json' with { type: 'json' };
import { QUIZ_BANKS } from '../quiz/quiz-banks.ts';
import type { ModelRegistry, PreviewModelEntry } from '../types/registry.ts';
import { HomeCarousel, VIEW_MS } from './home-carousel.ts';
import { escapeHtml } from './html.ts';
import { icons } from './icons.ts';
import { kindLine, shortName } from './model-text.ts';
import { reduceMotion } from './preferences.ts';
import { STALE_NOTICE_HTML, thumbnailImg, watchForStalePictures } from './thumbnail.ts';

type PictureId = keyof typeof homePictures.pictures;

export const TAGLINES = ['Pop the cowling', 'Tinker in 3D'] as const;
/** Drawn once each time the app opens, so coming back to Home does not change the page's name. */
const tagline = TAGLINES[Math.floor(Math.random() * TAGLINES.length)];

export const HERO_MODEL = 'c172p-o320-d2j-installation';

const heroViews = (parts: string): Array<{ picture: PictureId; label: string; note: string }> => [
  { picture: 'closed', label: 'Closed', note: 'Start with a Cessna 172P nose, cowling on.' },
  { picture: 'open', label: 'Open', note: 'Lift the cowling and poke around.' },
  { picture: 'xray', label: 'X-ray', note: 'See every part in place, through the skin.' },
  { picture: 'cut', label: 'Cut', note: 'Slice the engine anywhere. Cut faces show in red.' },
  { picture: 'exploded', label: 'Exploded', note: `Pull ${parts} parts apart, then watch them go back together.` },
];

/** Each opens the viewer with that motion running, seen through the covers. */
export const SYSTEMS: ReadonlyArray<{ picture: PictureId; title: string; note: string; alt: string; model: string; clip: string }> = [
  {
    picture: 'airflow', title: 'Airflow', note: 'See where the cooling air goes',
    alt: 'Cooling air shown in a see-through engine', model: HERO_MODEL, clip: 'cooling-airflow',
  },
  {
    picture: 'fluids', title: 'Fluids', note: 'Follow oil and fuel, line by line',
    alt: 'Oil shown in a see-through engine', model: HERO_MODEL, clip: 'oil-flow',
  },
  {
    picture: 'ignition', title: 'Ignition', note: 'Trace the spark to every cylinder',
    alt: 'Ignition leads shown in a see-through engine', model: HERO_MODEL, clip: 'ignition-and-spark',
  },
  {
    picture: 'moving', title: 'Moving parts', note: 'Run the engine and watch it turn',
    alt: 'Crankshaft, rods and pistons', model: 'lycoming-o320-d2j', clip: 'operating-cycle',
  },
];

/** A few of each kind; the rest are in Explore. */
export const PICKS = [
  HERO_MODEL, 'pa30-io320-b1a-left', 'lycoming-o320-d2j', 'lycoming-io320-b1a', 'bendix-s20-magneto', 'bendix-psh5bd-carburetor',
];

/** The sample question, from the first quiz bank. Its first two options are the ones worth weighing up here. */
export const SAMPLE_QUESTION = 'crank-rotation';

export const motionHash = (model: string, clip: string) =>
  `#/viewer/${encodeURIComponent(model)}?v=1&viz=xray&anim=${encodeURIComponent(clip)}:0:1:0`;

function picture(id: PictureId, alt: string, eager = false): string {
  const { file, width, height } = homePictures.pictures[id];
  return `<img src="./thumbnails/${file}" width="${width}" height="${height}" alt="${escapeHtml(alt)}"${
    eager ? '' : ' loading="lazy"'
  } onerror="this.style.visibility='hidden'" />`;
}

const more = (href: string, label: string) =>
  `<a class="home-more" href="${href}">${label}${icons.chevron(18)}</a>`;

const feature = (id: PictureId, alt: string, title: string, text: string, href: string, label: string) => `
  <article class="home-card is-${id}">
    <div class="home-card-picture">${picture(id, alt)}</div>
    <div class="home-card-text">
      <h3>${title}</h3>
      <p>${text}</p>
      ${more(href, label)}
    </div>
  </article>`;

const pick = (model: PreviewModelEntry) => `
  <li>
    <a class="home-tile" href="#/model/${encodeURIComponent(model.id)}">
      <span class="thumb-tile">${thumbnailImg(model, '')}</span>
      <strong>${escapeHtml(shortName(model))}</strong>
      <small>${escapeHtml(kindLine(model).split(' · ')[0])}</small>
    </a>
  </li>`;

/** Draws Home and returns what stops it when the reader leaves. */
export function renderHomeView(container: HTMLElement, registry: ModelRegistry): () => void {
  const hero = registry.models.find((model) => model.id === HERO_MODEL) ?? registry.models[0];
  const views = heroViews(hero.metrics.partsCount.toLocaleString('en-US'));
  const bank = QUIZ_BANKS[0];
  const question = bank.questions.find((q) => q.id === SAMPLE_QUESTION) ?? bank.questions[0];
  const picks = PICKS.flatMap((id) => registry.models.find((model) => model.id === id) ?? []);

  container.innerHTML = `
    <main class="home" style="--home-view-time: ${VIEW_MS}ms">
      <section class="home-hero" aria-labelledby="home-title">
        <div class="home-intro">
          <h1 id="home-title">${tagline}</h1>
          <p>Open, slice, run and rebuild engines in 3D.</p>
        </div>
        <div class="home-stage">
          ${views.map((view, i) => `<div class="home-shot">${picture(view.picture, `${view.label} view of the ${shortName(hero)}`, i === 0)}</div>`).join('')}
        </div>
        <div class="home-views" role="group" aria-label="Choose a view">
          ${views.map((view, i) => `
            <button class="home-view" type="button" data-view="${i}">
              <strong>${view.label}</strong><small>${view.note}</small><span class="home-view-time" aria-hidden="true"></span>
            </button>`).join('')}
        </div>
        <p class="home-caption"></p>
        <a class="button-primary home-open" href="#/model/${encodeURIComponent(hero.id)}">Explore this model</a>
      </section>

      <section aria-labelledby="home-systems">
        <div class="home-head">
          <div>
            <h2 id="home-systems">Visualize systems and motions</h2>
            <p>See what flows, what sparks and what turns.</p>
          </div>
          <span class="wide-text">${more(motionHash(HERO_MODEL, 'operating-cycle'), 'See it in motion')}</span>
        </div>
        <ul class="home-row home-systems">
          ${SYSTEMS.map((system) => `
            <li>
              <a class="home-tile" href="${motionHash(system.model, system.clip)}">
                <span class="home-system-picture">${picture(system.picture, system.alt)}</span>
                <strong>${system.title}</strong>
                <small>${system.note}</small>
              </a>
            </li>`).join('')}
        </ul>
      </section>

      <section aria-labelledby="home-dive">
        <div class="home-head"><h2 id="home-dive">Dive right into it</h2></div>
        <div class="home-cards">
          ${feature('catalogue', 'Four parts catalogue figures in 3D, with numbered callouts', 'Find part numbers in 3D',
            'Illustrated parts catalogues you can turn, zoom and explode. Every callout leads to its part number.',
            '#/manuals', 'Browse the catalogues')}
          ${feature('dissect', 'An alternator, a starter and a magneto, each taken apart', 'Dissect a component',
            'Go deep on magnetos, starters, alternators, cylinders and more. Strip them down piece by piece, then rebuild them.',
            '#/arcade/teardown', 'Start dissecting')}
          <article class="home-card home-quiz">
            <div class="home-card-picture">${picture('quiz', 'A complete Lycoming engine')}</div>
            <div class="home-card-text">
              <h3 id="home-question">${escapeHtml(question.question.replace(/(\w)-(\w)/g, '$1\u2011$2'))}</h3>
              <div class="home-answers" role="group" aria-labelledby="home-question">
                ${question.options.slice(0, 2).map((option, i) =>
                  `<button class="button-outline" type="button" data-answer="${i}">${escapeHtml(option)}</button>`).join('')}
              </div>
              <p class="home-verdict" aria-live="polite">One of ${bank.questions.length} questions on engine internals.</p>
              ${more('#/arcade', 'Go to the Arcade')}
            </div>
          </article>
        </div>
      </section>

      <section aria-labelledby="home-pick">
        <div class="home-head">
          <h2 id="home-pick">Pick a model</h2>
          ${more('#/library', `<span>All ${registry.models.length}<span class="wide-text"> models</span></span>`)}
        </div>
        ${STALE_NOTICE_HTML}
        <ul class="home-row home-picks">${picks.map(pick).join('')}</ul>
      </section>

      <p class="fine-print">Models are for learning. Do not use them for maintenance or airworthiness decisions.</p>
    </main>
  `;
  watchForStalePictures(container.querySelector<HTMLElement>('.stale-note')!);

  const answers = [...container.querySelectorAll<HTMLButtonElement>('[data-answer]')];
  const verdict = container.querySelector<HTMLElement>('.home-verdict')!;
  answers.forEach((button, chosen) => button.addEventListener('click', () => {
    const right = chosen === question.answer;
    answers.forEach((other, i) => {
      other.classList.toggle('is-right', i === chosen && right);
      other.classList.toggle('is-wrong', i === chosen && !right);
      other.setAttribute('aria-pressed', String(i === chosen));
    });
    verdict.textContent = `${right ? 'Correct.' : 'Not quite.'} ${question.explain}`;
  }));

  const buttons = [...container.querySelectorAll<HTMLButtonElement>('[data-view]')];
  const shots = [...container.querySelectorAll<HTMLElement>('.home-shot')];
  const caption = container.querySelector<HTMLElement>('.home-caption')!;
  const carousel = new HomeCarousel(views.length, reduceMotion, ({ index, held, moving }) => {
    buttons.forEach((button, i) => {
      button.setAttribute('aria-pressed', String(i === index));
      button.classList.toggle('is-timed', i === index && moving);
    });
    shots.forEach((shot, i) => {
      shot.classList.toggle('is-shown', i === index);
      shot.setAttribute('aria-hidden', String(i !== index));
    });
    // Read out a view the reader chose, not every view that goes by.
    caption.setAttribute('aria-live', held ? 'polite' : 'off');
    caption.textContent = views[index].note;
  });

  const leave = new AbortController();
  document.addEventListener('click', (event) => {
    const button = (event.target as Element).closest?.<HTMLElement>('[data-view]');
    if (button) carousel.hold(Number(button.dataset.view));
    else carousel.release();
  }, { signal: leave.signal });
  // A page in the background stops, and gives the view its full time on return.
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) carousel.stop();
    else carousel.start();
  }, { signal: leave.signal });
  carousel.start();

  return () => {
    leave.abort();
    carousel.stop();
  };
}
