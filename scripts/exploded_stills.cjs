// Draws one review sheet of a solved exploded layout. Called by scripts/exploded_stills.py:
//   node exploded_stills.cjs <model.glb[.gz]> <scene.json> <out prefix>
const fs = require('fs');
const http = require('http');
const path = require('path');
const zlib = require('zlib');
const { chromium } = require('playwright');

const [glb, spec, out] = process.argv.slice(2);
const three = path.join(__dirname, '..', 'preview-lab', 'node_modules', 'three');
if (!fs.existsSync(three)) throw new Error('three.js is missing: run npm ci --prefix preview-lab');
let model = fs.readFileSync(glb);
if (model[0] === 0x1f && model[1] === 0x8b) model = zlib.gunzipSync(model);

const server = http.createServer((req, res) => {
  const url = decodeURI(req.url.split('?')[0]);
  if (url === '/') return res.writeHead(200, { 'content-type': 'text/html' }).end(fs.readFileSync(path.join(__dirname, 'exploded_stills.html')));
  if (url === '/model.glb') return res.end(model);
  const file = path.join(three, url.replace(/^\/three/, ''));
  if (!url.startsWith('/three/') || !file.startsWith(three) || !fs.existsSync(file)) return res.writeHead(404).end();
  return res.writeHead(200, { 'content-type': 'text/javascript' }).end(fs.readFileSync(file));
});
server.listen(0, '127.0.0.1', async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    const page = await browser.newPage();
    page.on('pageerror', (e) => console.error(String(e)));
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.waitForFunction('window.ready');
    const scene = { ...JSON.parse(fs.readFileSync(spec, 'utf8')), title: path.basename(out) };
    const png = await page.evaluate(([s, k]) => window.sheet(s, k), [scene, 2]);
    fs.writeFileSync(`${out}.png`, Buffer.from(png.split(',')[1], 'base64'));
    console.log(`wrote ${out}.png`);
  } catch (e) {
    console.error(e);
    process.exitCode = 1;
  } finally {
    await browser.close();
    server.close();
  }
});
