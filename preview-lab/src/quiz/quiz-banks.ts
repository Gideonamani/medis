/** The quiz banks the Arcade offers. Add a bank: put its JSON in `banks/` and list it here. */
import powerplantInternals from './banks/powerplant-internals.json' with { type: 'json' };
import type { QuizBank } from './quiz-game.ts';

export const QUIZ_BANKS: QuizBank[] = [powerplantInternals as QuizBank];

export function findBank(id: string | undefined): QuizBank | undefined {
  return QUIZ_BANKS.find((bank) => bank.id === id);
}
