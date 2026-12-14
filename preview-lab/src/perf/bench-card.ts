import type { BenchResult } from './benchmark.ts';

/**
 * Screenshot-friendly benchmark result card (issue #29). Solid background (no backdrop blur)
 * so the card itself does not cost compositor time. Keeps the last runs per model in
 * localStorage so A/B comparisons sit side by side on one screen.
 */

const HISTORY_KEY = 'medis-bench-history-v1';

interface HistoryRow {
  at: string;
  modelId: string;
  flags: string;
  orbitFps: number;
  closeFps: number;
  /** Frame rates with parts moving; absent in runs recorded before they were measured. */
  runFps?: number;
  explodeFps?: number;
  cpu: number;
  gpu: number | null;
  calls: number;
  build: string;
}

function readHistory(): HistoryRow[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    return raw ? (JSON.parse(raw) as HistoryRow[]) : [];
  } catch {
    return [];
  }
}

function writeHistory(rows: HistoryRow[]): void {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(rows.slice(-40)));
  } catch {
    /* storage unavailable: history is a convenience only */
  }
}

function esc(s: string): string {
  return s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c] ?? c);
}

export function toHistoryRow(r: BenchResult): HistoryRow {
  const orbit = r.phases.find((p) => p.name === 'orbit');
  const close = r.phases.find((p) => p.name === 'closeup');
  return {
    at: r.at,
    modelId: r.modelId,
    flags: r.flags.join(' ') || 'default',
    orbitFps: orbit?.fps ?? 0,
    closeFps: close?.fps ?? 0,
    runFps: r.phases.find((p) => p.name === 'running')?.fps,
    explodeFps: r.phases.find((p) => p.name === 'exploding')?.fps,
    cpu: orbit?.cpuMs.median ?? 0,
    gpu: orbit?.gpuMs?.median ?? null,
    calls: orbit?.drawCalls ?? 0,
    build: r.build,
  };
}

export function showBenchCard(result: BenchResult, actions: { rerun: () => void }): void {
  document.querySelector('[data-bench-card]')?.remove();
  const history = readHistory();
  history.push(toHistoryRow(result));
  writeHistory(history);
  const recent = history.filter((h) => h.modelId === result.modelId).slice(-6).reverse();

  const d = result.device;
  const phaseRows = result.phases
    .map(
      (p) => `<tr><td>${p.name}</td><td><b>${p.fps}</b></td><td>${p.intervalMs.median} / ${p.intervalMs.p90}</td>
        <td>${p.cpuMs.median}</td><td>${p.gpuMs ? p.gpuMs.median : '–'}</td><td>${p.over50ms}/${p.frames}</td>
        <td>${p.drawCalls}</td><td>${(p.triangles / 1e6).toFixed(2)}M</td></tr>`
    )
    .join('');
  const histRows = recent
    .map(
      (h, i) => `<tr${i === 0 ? ' style="font-weight:700"' : ''}><td>${esc(h.flags)}</td><td>${h.orbitFps}</td>
        <td>${h.closeFps}</td><td>${h.runFps ?? '–'}</td><td>${h.explodeFps ?? '–'}</td><td>${h.cpu}</td><td>${h.gpu ?? '–'}</td><td>${h.calls}</td></tr>`
    )
    .join('');

  const card = document.createElement('div');
  card.setAttribute('data-bench-card', '1');
  card.style.cssText =
    'position:fixed;left:8px;right:8px;top:8px;z-index:9999;max-height:calc(100vh - 16px);overflow:auto;' +
    'background:#fff;color:#0f172a;border:1px solid #cbd5e1;border-radius:12px;padding:12px;' +
    'font:11px/1.35 ui-monospace,Menlo,Consolas,monospace;box-shadow:0 8px 24px rgba(15,23,42,.25)';
  card.innerHTML = `
    <style>
      [data-bench-card] table{border-collapse:collapse;width:100%;margin:6px 0 10px}
      [data-bench-card] td,[data-bench-card] th{border-bottom:1px solid #e2e8f0;padding:3px 4px;text-align:right;white-space:nowrap}
      [data-bench-card] td:first-child,[data-bench-card] th:first-child{text-align:left;white-space:normal}
      [data-bench-card] th{color:#475569;font-weight:600}
      [data-bench-card] button{font:inherit;color:inherit;padding:7px 12px;border-radius:8px;border:1px solid #94a3b8;background:#f8fafc;margin-right:6px}
    </style>
    <div style="font-weight:700;font-size:14px">MEDIS bench · ${esc(result.modelId)}</div>
    <div>build ${esc(result.build)} · flags: <b>${esc(result.flags.join(' ') || 'default')}</b></div>
    <div>${esc(String(d.gpu))} · buffer ${esc(String(d.drawingBuffer))} @${d.rendererPixelRatio}× · MSAA ${d.msaaSamples} · ${esc(String(d.shaderPrecision))} · cores ${d.cores ?? '?'} · mem ${d.deviceMemoryGb ?? '?'} GB · timer ${d.timerQuery ? 'yes' : 'no'} · multi-draw ${d.multiDraw ? 'yes' : 'no'}</div>
    <div style="overflow-x:auto"><table><tr><th>phase</th><th>fps</th><th>ms p50/p90</th><th>cpu ms</th><th>gpu ms</th><th>&gt;50ms</th><th>calls</th><th>tris</th></tr>${phaseRows}</table></div>
    <div style="font-weight:700">Recent runs on this model, fps (newest first)</div>
    <div style="overflow-x:auto"><table><tr><th>flags</th><th>orbit</th><th>close</th><th>run</th><th>explode</th><th>cpu</th><th>gpu</th><th>calls</th></tr>${histRows}</table></div>
    <div><button data-b="copy">Copy JSON</button><button data-b="rerun">Run again</button><button data-b="close">Close</button>
    <span data-b="msg" style="color:#047857"></span></div>`;
  document.body.appendChild(card);

  const msg = card.querySelector<HTMLElement>('[data-b="msg"]');
  card.querySelector('[data-b="copy"]')?.addEventListener('click', async () => {
    const text = JSON.stringify(result, null, 1);
    try {
      await navigator.clipboard.writeText(text);
      if (msg) msg.textContent = 'copied';
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      card.appendChild(ta);
      ta.select();
      if (msg) msg.textContent = 'select & copy the text below';
    }
  });
  card.querySelector('[data-b="rerun"]')?.addEventListener('click', () => {
    card.remove();
    actions.rerun();
  });
  card.querySelector('[data-b="close"]')?.addEventListener('click', () => card.remove());
}

export function showBenchStatus(text: string | null): void {
  let el = document.querySelector<HTMLElement>('[data-bench-status]');
  if (text === null) {
    el?.remove();
    return;
  }
  if (!el) {
    el = document.createElement('div');
    el.setAttribute('data-bench-status', '1');
    el.style.cssText =
      'position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:9999;background:#0f172a;color:#fff;' +
      'padding:6px 12px;border-radius:999px;font:12px ui-monospace,monospace;pointer-events:none';
    document.body.appendChild(el);
  }
  el.textContent = text;
}
