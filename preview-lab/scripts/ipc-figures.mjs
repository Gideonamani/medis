/** The catalogue figures as the scripts need them, read from `engines/<engine>/ipc/figures/`. */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ENGINES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'engines');

export function readFigures() {
  return fs.readdirSync(ENGINES).sort().flatMap((engine) => {
    const dir = path.join(ENGINES, engine, 'ipc', 'figures');
    if (!fs.existsSync(dir)) return [];
    return fs.readdirSync(dir).filter((file) => file.endsWith('.json')).sort().map((file) => {
      const text = fs.readFileSync(path.join(dir, file), 'utf8');
      const { engineId, figureId, title, viewType, visibleParts = [], contextParts = [] } = JSON.parse(text);
      return { engineId, figureId, title, viewType, parts: [...visibleParts, ...contextParts], sha256: crypto.createHash('sha256').update(text).digest('hex') };
    });
  });
}
