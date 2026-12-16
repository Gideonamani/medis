import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { ComponentContextMenu } from '../src/ui/context-menu.ts';

test('ComponentContextMenu clears selection and suppresses native contextmenu/selectstart events', () => {
  const prevWindow = globalThis.window;
  const prevDocument = globalThis.document;
  let removedRanges = 0;
  let appendedMenu = null;
  const listeners = new Map();

  const makeEl = () => ({
    className: '',
    innerHTML: '',
    style: {},
    setAttribute() {},
    getBoundingClientRect: () => ({ width: 220, height: 180 }),
    addEventListener(type, fn) {
      const list = listeners.get(type) ?? [];
      list.push(fn);
      listeners.set(type, list);
    },
    contains: () => false,
    remove() {
      appendedMenu = null;
    },
  });

  globalThis.window = {
    innerWidth: 400,
    innerHeight: 800,
    getSelection: () => ({
      removeAllRanges: () => {
        removedRanges += 1;
      },
    }),
    addEventListener() {},
    removeEventListener() {},
  };
  globalThis.document = {
    createElement: () => makeEl(),
    body: {
      appendChild(el) {
        appendedMenu = el;
      },
    },
  };

  try {
    const menu = new ComponentContextMenu();
    const noop = () => {};
    menu.show(
      120,
      200,
      {
        label: 'Delco armature shaft',
        id: 'delco_armature_shaft',
        levelLabel: 'part',
        isTranslucent: false,
        hasHiddenOrIsolated: false,
      },
      {
        onDetails: noop,
        onHide: noop,
        onIsolate: noop,
        onToggleTranslucent: noop,
        onFocus: noop,
        onRestore: noop,
        onReportIssue: noop,
        onClose: noop,
      }
    );

    assert.ok(appendedMenu);
    assert.equal(removedRanges, 1);

    for (const type of ['contextmenu', 'selectstart']) {
      const fns = listeners.get(type) ?? [];
      assert.ok(fns.length > 0, `expected ${type} listener on .context-menu`);
      let prevented = false;
      fns.forEach((fn) => fn({ preventDefault: () => { prevented = true; } }));
      assert.equal(prevented, true, `expected ${type} to call preventDefault()`);
    }

    menu.hide();
  } finally {
    globalThis.window = prevWindow;
    globalThis.document = prevDocument;
  }
});

test('.context-menu CSS disables user selection and touch callout', () => {
  const css = readFileSync(new URL('../src/ui/styles.css', import.meta.url), 'utf8');
  const match = css.match(/\.context-menu\s*\{([^}]+)\}/);
  assert.ok(match, 'expected .context-menu rule in styles.css');
  const block = match[1];
  assert.match(block, /user-select:\s*none/);
  assert.match(block, /-webkit-user-select:\s*none/);
  assert.match(block, /-webkit-touch-callout:\s*none/);
  assert.match(block, /touch-action:\s*manipulation/);
});

test('ComponentContextMenu offers Show or Hide controls, alone when no part is pressed', () => {
  const prevWindow = globalThis.window;
  const prevDocument = globalThis.document;
  let appended = null;
  let clickHandler = null;
  const makeEl = () => ({
    className: '',
    innerHTML: '',
    style: {},
    setAttribute() {},
    getBoundingClientRect: () => ({ width: 200, height: 60 }),
    addEventListener(type, fn) {
      if (type === 'click') clickHandler = fn;
    },
    contains: () => false,
    remove() {
      appended = null;
    },
  });
  globalThis.window = {
    innerWidth: 400,
    innerHeight: 800,
    getSelection: () => ({ removeAllRanges() {} }),
    addEventListener() {},
    removeEventListener() {},
  };
  globalThis.document = { createElement: () => makeEl(), body: { appendChild: (el) => (appended = el) } };
  const noop = () => {};
  const handlers = {
    onDetails: noop,
    onHide: noop,
    onIsolate: noop,
    onToggleTranslucent: noop,
    onFocus: noop,
    onRestore: noop,
    onReportIssue: noop,
    onClose: noop,
  };

  try {
    const menu = new ComponentContextMenu();
    let toggled = 0;
    menu.show(50, 50, null, handlers, { hidden: true, onToggle: () => (toggled += 1) });
    assert.match(appended.innerHTML, /Show controls/);
    assert.doesNotMatch(appended.innerHTML, /Details|Report an issue/);
    clickHandler({ target: { closest: () => ({ dataset: { act: 'controls' } }) } });
    assert.equal(toggled, 1);

    menu.show(
      50,
      50,
      { label: 'Magneto', id: 'magneto', levelLabel: 'part', isTranslucent: false, hasHiddenOrIsolated: false },
      handlers,
      { hidden: false, onToggle: noop }
    );
    assert.match(appended.innerHTML, /Details/);
    assert.match(appended.innerHTML, /Hide controls/);
    menu.hide();
  } finally {
    globalThis.window = prevWindow;
    globalThis.document = prevDocument;
  }
});
