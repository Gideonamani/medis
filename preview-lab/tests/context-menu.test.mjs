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

test('the menu rises above a finger, drops below it near the top, and sits at a mouse pointer', () => {
  const prevWindow = globalThis.window;
  const prevDocument = globalThis.document;
  let appended = null;
  globalThis.window = {
    innerWidth: 400,
    innerHeight: 800,
    getSelection: () => ({ removeAllRanges() {} }),
    addEventListener() {},
    removeEventListener() {},
  };
  globalThis.document = {
    createElement: () => ({
      className: '', innerHTML: '', style: {}, setAttribute() {}, addEventListener() {}, contains: () => false,
      getBoundingClientRect: () => ({ width: 200, height: 120 }), remove() {},
    }),
    body: { appendChild: (el) => (appended = el) },
  };
  try {
    const menu = new ComponentContextMenu();
    const at = (x, y, touch) => {
      menu.show(x, y, null, {}, { hidden: false, onToggle() {} }, false, touch);
      return [appended.style.left, appended.style.top];
    };
    assert.deepEqual(at(200, 400, true), ['100px', '252px']);
    assert.deepEqual(at(200, 60, true), ['100px', '96px']);
    assert.deepEqual(at(10, 400, true), ['8px', '252px']);
    assert.deepEqual(at(150, 400, false), ['150px', '400px']);
    assert.deepEqual(at(390, 790, false), ['192px', '672px']);
    menu.hide();
  } finally {
    globalThis.window = prevWindow;
    globalThis.document = prevDocument;
  }
});

test('the menu says when the reader has closed it, by a command or otherwise, but not when taken away', () => {
  const prevWindow = globalThis.window;
  const prevDocument = globalThis.document;
  let click = null;
  globalThis.window = {
    innerWidth: 400,
    innerHeight: 800,
    getSelection: () => ({ removeAllRanges() {} }),
    addEventListener() {},
    removeEventListener() {},
  };
  globalThis.document = {
    createElement: () => ({
      className: '', innerHTML: '', style: {}, setAttribute() {}, contains: () => false, remove() {},
      addEventListener(type, fn) { if (type === 'click') click = fn; },
      getBoundingClientRect: () => ({ width: 200, height: 120 }),
    }),
    body: { appendChild() {} },
  };
  try {
    const menu = new ComponentContextMenu();
    const seen = [];
    const handlers = { onHide: () => seen.push('hide'), onClose: () => seen.push('closed') };
    const open = () => menu.show(10, 10, null, handlers, { hidden: false, onToggle() {} });
    open();
    click({ target: { closest: () => ({ dataset: { act: 'hide' } }) } });
    assert.deepEqual(seen.splice(0), ['hide', 'closed']);
    open();
    menu.dismiss();
    menu.dismiss();
    assert.deepEqual(seen.splice(0), ['closed']);
    open();
    menu.hide();
    assert.deepEqual(seen, []);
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
    assert.equal(appended.className, 'context-menu is-pill');
    assert.doesNotMatch(appended.innerHTML, /Details|Report an issue|Restore all/);
    clickHandler({ target: { closest: () => ({ dataset: { act: 'controls' } }) } });
    assert.equal(toggled, 1);

    menu.show(
      50,
      50,
      { label: 'Magneto', id: 'magneto', levelLabel: 'part', isTranslucent: false, hasHiddenOrIsolated: false },
      handlers,
      { hidden: false, onToggle: noop }
    );
    // A part has its name, the report flag and five commands, and nothing that does not apply.
    const acts = () => [...appended.innerHTML.matchAll(/data-act="([a-z]+)"/g)].map((m) => m[1]);
    assert.deepEqual(acts(), ['report', 'details', 'hide', 'isolate', 'translucent', 'focus']);
    assert.match(appended.innerHTML, /Part</);
    assert.match(appended.innerHTML, />Fade</);
    assert.doesNotMatch(appended.innerHTML, /Hide controls|Restore all/);

    // The features button comes only with hasFeatures, ahead of the report flag.
    const part = { label: 'Crankshaft', id: 'c', levelLabel: 'part', isTranslucent: false, hasHiddenOrIsolated: false };
    menu.show(50, 50, { ...part, hasFeatures: true }, handlers, { hidden: false, onToggle: noop });
    assert.deepEqual(acts().slice(0, 2), ['features', 'report']);
    menu.show(50, 50, { ...part, hasFeatures: false }, handlers, { hidden: false, onToggle: noop });
    assert.doesNotMatch(appended.innerHTML, /data-act="features"/);

    // Something hidden and the controls away add their row; a faded part offers to be solid.
    menu.show(
      50,
      50,
      { label: 'Cover', id: 'c', levelLabel: 'subassembly', detail: '4 parts', isTranslucent: true, hasHiddenOrIsolated: true },
      handlers,
      { hidden: true, onToggle: noop }
    );
    assert.deepEqual(acts().slice(-2), ['restore', 'controls']);
    assert.match(appended.innerHTML, /Assembly · 4 parts/);
    assert.match(appended.innerHTML, />Solid</);

    // Over empty space the controls can be hidden.
    menu.show(50, 50, null, handlers, { hidden: false, onToggle: noop }, true);
    assert.deepEqual(acts(), ['restore', 'controls']);
    assert.match(appended.innerHTML, /Hide controls/);
    menu.hide();
  } finally {
    globalThis.window = prevWindow;
    globalThis.document = prevDocument;
  }
});
