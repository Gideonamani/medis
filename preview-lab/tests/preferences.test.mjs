import { test } from 'node:test';
import assert from 'node:assert/strict';
import { clearSavedData, selectionDetails, setSelectionDetails } from '../src/ui/preferences.ts';

test('selectionDetails defaults to true, persists across toggles, and clears on reset', () => {
  const prevWindow = globalThis.window;
  const local = {};
  const session = {};
  const makeStorage = (store) =>
    new Proxy(store, {
      get(target, prop) {
        if (prop === 'getItem') return (k) => (k in target ? target[k] : null);
        if (prop === 'setItem') return (k, v) => { target[k] = String(v); };
        if (prop === 'removeItem') return (k) => { delete target[k]; };
        return target[prop];
      },
    });
  globalThis.window = {
    localStorage: makeStorage(local),
    sessionStorage: makeStorage(session),
  };

  try {
    assert.equal(selectionDetails(), true);
    setSelectionDetails(false);
    assert.equal(selectionDetails(), false);
    assert.equal(local['medis.selection-details'], '0');
    setSelectionDetails(true);
    assert.equal(selectionDetails(), true);
    assert.equal(local['medis.selection-details'], '1');
    setSelectionDetails(false);
    clearSavedData();
    assert.equal(selectionDetails(), true);
  } finally {
    globalThis.window = prevWindow;
  }
});

test('tapToHideControls defaults to true, persists, announces each change, and clears on reset', async () => {
  const { tapToHideControls, setTapToHideControls, TAP_TO_HIDE_EVENT } = await import('../src/ui/preferences.ts');
  const prevWindow = globalThis.window;
  const local = {};
  const session = {};
  const makeStorage = (store) =>
    new Proxy(store, {
      get(target, prop) {
        if (prop === 'getItem') return (k) => (k in target ? target[k] : null);
        if (prop === 'setItem') return (k, v) => { target[k] = String(v); };
        if (prop === 'removeItem') return (k) => { delete target[k]; };
        return target[prop];
      },
    });
  const events = new EventTarget();
  const heard = [];
  events.addEventListener(TAP_TO_HIDE_EVENT, (e) => heard.push(e.detail));
  globalThis.window = {
    localStorage: makeStorage(local),
    sessionStorage: makeStorage(session),
    dispatchEvent: (e) => events.dispatchEvent(e),
  };

  try {
    assert.equal(tapToHideControls(), true);
    setTapToHideControls(false);
    assert.equal(tapToHideControls(), false);
    assert.equal(local['medis.tap-to-hide-controls'], '0');
    setTapToHideControls(true);
    assert.equal(tapToHideControls(), true);
    assert.equal(local['medis.tap-to-hide-controls'], '1');
    assert.deepEqual(heard, [false, true]);
    setTapToHideControls(false);
    clearSavedData();
    assert.equal(tapToHideControls(), true);
  } finally {
    globalThis.window = prevWindow;
  }
});
