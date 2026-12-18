import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'vite';
import { GestureRecognizer } from '../src/interaction/gesture-controller.ts';

// Use the app's TS/JSON loader so these tests exercise the actual viewer handlers.
const vite = await createServer({
  configFile: false, server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
});
const { ViewerShell } = await vite.ssrLoadModule('/src/ui/viewer-shell.ts');
await vite.close();

for (const pointerType of ['mouse', 'touch']) {
  test(pointerType + ': peel, restore, change mark, clear, then explicitly select', t => {
    let now = 1000;
    let pending;
    const timers = {
      now: () => now,
      setTimeout(fn) { pending = fn; return 1; },
      clearTimeout() { pending = null; },
    };
    const original = globalThis.window;
    globalThis.window = timers;
    t.after(() => { globalThis.window = original; });
    const name = {};
    const chip = { hidden: true, querySelector: () => name };
    const hidden = [];
    const shell = Object.assign(Object.create(ViewerShell.prototype), {
      immersive: false, selectedAnchorPartId: null, selectionLevel: 'part', wide: { matches: false },
      contextMenu: { hide() {}, dismissedAt: -10000 },
      root: { querySelector: sel => sel === '[data-pick]' ? chip : shell.partDetailsForced },
      hierarchy: {
        meshToPartId: new Map([[1, 'outer'], [2, 'inner']]),
        parts: new Map(['outer', 'inner'].map(id => [id, { id, label: id }])),
      },
      sceneManager: { pickMeshAt: x => x, requestRender() {} },
      visualManager: { setSelection() {}, isPartVisible: id => !hidden.includes(id) },
      history: { hide: ids => hidden.push(...ids), restoreLastHidden: () => { hidden.pop(); } },
      syncChrome() {},
    });
    const gesture = new GestureRecognizer({
      onSingleTap: pt => shell.handlePickSelect(pt.clientX, pt.clientY),
      onDoubleTap: () => shell.handleDoubleTap(),
    }, { multiTapWindowMs: 300 }, timers);
    const tap = x => {
      const event = { pointerId: 1, pointerType, button: 0, clientX: x, clientY: 10 };
      gesture.handlePointerDown(event);
      gesture.handlePointerUp(event);
      now += 60;
    };
    function settle() {
      now += 500;
      const fn = pending;
      pending = null;
      fn?.();
    }
    tap(1); tap(1); settle();
    assert.deepEqual(hidden, ['outer']);
    assert.equal(chip.hidden, true);
    tap(0); tap(0); settle();
    assert.deepEqual(hidden, []);
    tap(1); settle();
    assert.equal(name.textContent, 'outer');
    assert.equal(chip.hidden, false);
    tap(2); settle();
    assert.equal(name.textContent, 'inner');
    assert.equal(shell.selectedAnchorPartId, null);
    tap(0); settle();
    assert.equal(chip.hidden, true);
    tap(2); settle();
    shell.act('confirm-pick');
    assert.equal(shell.selectedAnchorPartId, 'inner');
    assert.equal(shell.partDetailsForced, true);
    assert.equal(chip.hidden, true);
    tap(1); settle();
    assert.equal(shell.selectedAnchorPartId, 'outer');
  });
}
