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

test('tapTogglesControls defaults to true, persists across toggles, and clears on reset', async () => {
  const { tapTogglesControls, setTapTogglesControls } = await import('../src/ui/preferences.ts');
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
    assert.equal(tapTogglesControls(), true);
    setTapTogglesControls(false);
    assert.equal(tapTogglesControls(), false);
    assert.equal(local['medis.tap-toggles-controls'], '0');
    setTapTogglesControls(true);
    assert.equal(tapTogglesControls(), true);
    assert.equal(local['medis.tap-toggles-controls'], '1');
    setTapTogglesControls(false);
    clearSavedData();
    assert.equal(tapTogglesControls(), true);
  } finally {
    globalThis.window = prevWindow;
  }
});
