/**
 * The rules of an Arcade quiz: a bank of multiple-choice questions, a few drawn at random for
 * each attempt. No page or 3D code, so it can be tested on its own. Banks are JSON files in
 * `quiz/banks/`; `checkBank` says what a bank must hold.
 */

/** Where an answer was checked: an id in `references/register.json` and a page. */
export interface QuizSource {
  ref: string;
  at: string;
}

export interface QuizQuestion {
  id: string;
  topic: string;
  question: string;
  /** Four choices. They are shuffled for each attempt. */
  options: string[];
  /** Index of the right choice in `options`. */
  answer: number;
  /** Shown after the answer, right or wrong. */
  explain: string;
  /** Model node names that show the answer (a regular expression), or null when no part does. */
  parts: string | null;
  /** Null: general knowledge, not checked against a publication in the register. */
  source: QuizSource | null;
}

export interface QuizBank {
  schema: 'medis.quiz-bank/v1';
  id: string;
  title: string;
  /** Ends the Arcade card's line "15 questions from 40, …", so it starts lower-case and has no full stop. */
  summary: string;
  /** The Preview Lab model the answers are shown on. */
  model: string;
  /** How many questions one attempt asks. */
  draw: number;
  /** Register id → title, for the sources the questions cite. */
  references: Record<string, string>;
  questions: QuizQuestion[];
}

export const OPTION_COUNT = 4;

/** The key a quiz's personal best is kept under in the Arcade stats. */
export function quizBestKey(bank: Pick<QuizBank, 'id'>): `quiz:${string}` {
  return `quiz:${bank.id}`;
}

/** Everything wrong with a bank, as sentences; empty when it is fine. */
export function checkBank(bank: QuizBank): string[] {
  const problems: string[] = [];
  if (bank.schema !== 'medis.quiz-bank/v1') problems.push(`schema is ${bank.schema}`);
  if (!/^[a-z0-9-]+$/.test(bank.id ?? '')) problems.push(`id "${bank.id}" is not lower-case words and hyphens`);
  if (!bank.title || !bank.summary || !bank.model) problems.push('title, summary and model are all needed');
  if (!Array.isArray(bank.questions)) return [...problems, 'questions is not a list'];
  if (!Number.isInteger(bank.draw) || bank.draw < 1 || bank.draw > bank.questions.length) {
    problems.push(`draw ${bank.draw} is not between 1 and the ${bank.questions.length} questions`);
  }
  const seen = new Set<string>();
  for (const [index, q] of bank.questions.entries()) {
    const at = `question ${index + 1} (${q.id})`;
    if (!q.id || seen.has(q.id)) problems.push(`${at}: id missing or repeated`);
    seen.add(q.id);
    for (const field of ['topic', 'question', 'explain'] as const) {
      if (typeof q[field] !== 'string' || !q[field].trim()) problems.push(`${at}: ${field} is empty`);
    }
    if (!Array.isArray(q.options) || q.options.length !== OPTION_COUNT) {
      problems.push(`${at}: needs ${OPTION_COUNT} options`);
    } else {
      if (new Set(q.options.map((o) => o.trim().toLowerCase())).size !== OPTION_COUNT) problems.push(`${at}: two options are the same`);
      if (q.options.some((o) => !o.trim())) problems.push(`${at}: an option is empty`);
      // Options are shuffled, so "all of the above" and the like would point nowhere.
      if (q.options.some((o) => /\b(all|none|both|either|neither) of (the )?(above|below)\b|^(all|none) of these$/i.test(o))) problems.push(`${at}: an option refers to other options`);
    }
    if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer >= OPTION_COUNT) problems.push(`${at}: answer is not 0 to 3`);
    if (q.parts !== null) {
      try {
        new RegExp(q.parts);
      } catch {
        problems.push(`${at}: parts is not a regular expression`);
      }
    }
    if (q.source !== null) {
      if (!q.source?.ref || !q.source.at) problems.push(`${at}: source needs ref and at`);
      else if (!bank.references?.[q.source.ref]) problems.push(`${at}: source ${q.source.ref} is not in references`);
    }
  }
  return problems;
}

/** A random order of `0..length-1`. */
export function shuffled(length: number, random: () => number = Math.random): number[] {
  const order = Array.from({ length }, (_, index) => index);
  for (let i = order.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return order;
}

/** One question as asked: its choices in the order shown. */
export interface DrawnQuestion {
  question: QuizQuestion;
  /** `order[n]` is the index in `question.options` of the n-th choice shown. */
  order: number[];
}

/** `count` different questions, each with its choices shuffled. */
export function drawQuestions(bank: QuizBank, count = bank.draw, random: () => number = Math.random): DrawnQuestion[] {
  return shuffled(bank.questions.length, random)
    .slice(0, Math.min(count, bank.questions.length))
    .map((index) => ({ question: bank.questions[index], order: shuffled(OPTION_COUNT, random) }));
}

export type QuizPhase = 'asking' | 'answered' | 'done';

export class QuizRound {
  readonly drawn: readonly DrawnQuestion[];
  index = 0;
  score = 0;
  streak = 0;
  bestStreak = 0;
  phase: QuizPhase = 'asking';
  /** The choice picked for each question, as shown (0–3), in the order asked. */
  readonly picks: number[] = [];

  constructor(drawn: readonly DrawnQuestion[]) {
    this.drawn = drawn;
    if (drawn.length === 0) this.phase = 'done';
  }

  get current(): DrawnQuestion {
    return this.drawn[Math.min(this.index, this.drawn.length - 1)];
  }

  /** Where the right answer is among the choices shown. */
  rightChoice(drawn: DrawnQuestion = this.current): number {
    return drawn.order.indexOf(drawn.question.answer);
  }

  /** `choice` is the position of the choice tapped, as shown. One answer per question. */
  pick(choice: number): boolean {
    if (this.phase !== 'asking') return false;
    const right = choice === this.rightChoice();
    this.picks.push(choice);
    this.phase = 'answered';
    if (right) {
      this.score += 1;
      this.streak += 1;
      this.bestStreak = Math.max(this.bestStreak, this.streak);
    } else {
      this.streak = 0;
    }
    return right;
  }

  next(): void {
    if (this.phase !== 'answered') return;
    this.index += 1;
    this.phase = this.index >= this.drawn.length ? 'done' : 'asking';
  }

  /** The questions answered wrongly, in the order asked. */
  get missed(): DrawnQuestion[] {
    return this.drawn.filter((drawn, index) => index < this.picks.length && this.picks[index] !== this.rightChoice(drawn));
  }
}
