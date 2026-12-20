import test from 'node:test';
import assert from 'node:assert/strict';
import { AssetHttpError } from '../src/assets/asset-error.ts';
import { showLoadError } from '../src/ui/load-state.ts';

/** Shows the error card on a fake overlay and returns what it drew and what its button does. */
function show(error, hostname) {
  const calls = { retry: 0, reload: 0 };
  const buttons = {};
  globalThis.window = { location: { hostname, reload: () => calls.reload++ } };
  const overlay = {
    classList: { add() {} },
    innerHTML: '',
    querySelector: (selector) => ({ addEventListener: (_type, handler) => (buttons[selector] = handler) }),
  };
  showLoadError(overlay, { error, repository: 'Gideonamani/medis', onRetry: () => calls.retry++ });
  buttons['[data-retry]']();
  return { html: overlay.innerHTML, calls };
}

const missing = new AssetHttpError(404, '', './assets/models/lycoming-o320-d2j-operating-internals-d075b27.glb.gz');

test('a 404 on the published site says the page is out of date and the button reloads it', () => {
  const { html, calls } = show(missing, 'gideonamani.github.io');
  assert.match(html, /newer version was published/);
  assert.match(html, />Reload</);
  assert.doesNotMatch(html, /Check your connection/);
  assert.deepEqual(calls, { retry: 0, reload: 1 });
  assert.match(html, /404/, 'the details still show the file that was missing');
});

test('other failures still offer a retry', () => {
  for (const error of [new AssetHttpError(500, 'Server Error', './x.glb.gz'), new TypeError('Failed to fetch')]) {
    const { html, calls } = show(error, 'gideonamani.github.io');
    assert.match(html, /Check your connection/);
    assert.match(html, />Try again</);
    assert.deepEqual(calls, { retry: 1, reload: 0 });
  }
});

test('a 404 while developing locally still points at the asset fetch, with a retry', () => {
  const { html, calls } = show(missing, 'localhost');
  assert.match(html, /npm run fetch:assets/);
  assert.match(html, />Try again</);
  assert.deepEqual(calls, { retry: 1, reload: 0 });
});
