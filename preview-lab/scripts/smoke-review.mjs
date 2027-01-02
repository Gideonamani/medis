/** Exercise the built viewer against an open review URL. No writes to GitHub or the registry. */
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';

const link = new URL(process.argv[2]);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/chromium',
  args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
});
try {
  for (const [width, height, theme] of [[390, 844, 'teal-dark'], [1366, 820, 'warm-light']]) {
    const page = await browser.newPage({ viewport: { width, height }, hasTouch: width === 390 });
    page.setDefaultTimeout(60000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.addInitScript(t => {
      localStorage.setItem('medis-preview-lab:gesture-guide-seen-v2', '1');
      localStorage.setItem('medis.theme', t);
    }, theme);
    await page.goto(link.href);
    await page.waitForFunction(() => performance.getEntriesByName('review-ready').length > 0);
    const info = await page.evaluate(() => ({
      parts: window.__MEDIS_LAB__.getPartsCount(),
      browserMs: Math.round(performance.getEntriesByName('review-ready')[0].startTime),
      width: document.body.scrollWidth,
    }));
    console.log(width, info);
    assert.equal(info.width, width);
    assert.ok(info.parts > 1);
    if (process.env.REVIEW_EVIDENCE) {
      await page.screenshot({ path: process.env.REVIEW_EVIDENCE + '-' + width + '.png', timeout: 120000 });
    }
    const button = act => page.locator('[data-act="' + act + '"]:visible').first();
    if (link.pathname.includes('/motion/')) {
      await button('motions-tab').click();
      for (const role of ['operating', 'exploded', 'reassembly']) {
        await page.locator('[data-act="motion"][data-id="' + role + '"]:visible').first().waitFor();
      }
      await page.locator('[data-act="motion"][data-id="reassembly"]:visible').first().click();
      await page.waitForFunction(() => window.__MEDIS_LAB__.getShareUrl().includes('exploded'));
    } else {
      assert.equal(await button('motions-tab').count(), 0);
      if (!await button('pick').isVisible()) await button('parts').click();
      await button('pick').click();
      assert.ok(await page.evaluate(() => window.__MEDIS_LAB__.getSelectedId()));
      await button('isolate').click();
      const shared = new URL(await page.evaluate(() => window.__MEDIS_LAB__.getShareUrl()));
      assert.equal(shared.pathname, link.pathname);
      assert.match(shared.hash, /[?&]iso=/);
      await page.evaluate(() => window.__MEDIS_LAB__.undo());
      await button('hide').click();
      assert.equal(await page.evaluate(() => window.__MEDIS_LAB__.getHiddenCount()), 1);
      await page.evaluate(() => window.__MEDIS_LAB__.undo());
      assert.equal(await page.evaluate(() => window.__MEDIS_LAB__.getHiddenCount()), 0);
    }
    assert.deepEqual(errors, []);
    await page.close();
  }
} finally {
  await browser.close();
}
