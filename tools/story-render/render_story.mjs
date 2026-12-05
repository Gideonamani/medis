#!/usr/bin/env node
// Render a baked installation-story GLB to an MP4.
//
//   node tools/story-render/render_story.mjs <story.glb> <story.json> <out.mp4>
//        [--fps 30] [--width 1280] [--height 720] [--clips exploded,reassembly] [--frames N]
//
// Plays the named clips one after another in three.js (headless Chromium, software WebGL),
// fades each part of a layer out once it has moved clear of where it was installed (the
// crankshaft and propeller never fade), moves the camera along a fixed path, captions each
// stage from story.json, and pipes the frames to ffmpeg (H.264, yuv420p).
//
// Needs: `npm ci --prefix tools/story-render` (three.js), the pre-installed Playwright
// Chromium, and ffmpeg on PATH. The GLB may be the unoptimized one (no meshopt decoder needed)
// or an optimized one (EXT_meshopt_compression is decoded with three's MeshoptDecoder).

import { createServer } from "node:http";
import { readFileSync, existsSync, statSync } from "node:fs";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

function arg(name, fallback) {
  const i = process.argv.indexOf(`--${name}`);
  return i > 0 ? process.argv[i + 1] : fallback;
}

const [glbPath, storyPath, outPath] = process.argv.slice(2, 5);
if (!glbPath || !storyPath || !outPath) {
  console.error("usage: render_story.mjs <story.glb> <story.json> <out.mp4> [--fps 30] [--width 1280] [--height 720]");
  process.exit(2);
}
const FPS = Number(arg("fps", 30));
const W = Number(arg("width", 1280));
const H = Number(arg("height", 720));
const CLIPS = arg("clips", "exploded,reassembly").split(",");
const MAX_FRAMES = Number(arg("frames", 0));
const STILLS = arg("stills", ""); // comma list of clip:time for QA stills (PNG to <out>-<clip>-<t>.png)

const files = {
  "/model.glb": [path.resolve(glbPath), "model/gltf-binary"],
  "/story.json": [path.resolve(storyPath), "application/json"],
  "/page.html": [path.join(HERE, "page.html"), "text/html"],
};
const threeRoot = path.join(HERE, "node_modules", "three");
const server = createServer((req, res) => {
  const url = decodeURIComponent(req.url.split("?")[0]);
  let entry = files[url];
  if (!entry && url.startsWith("/three/")) {
    const p = path.join(threeRoot, url.slice("/three/".length));
    if (p.startsWith(threeRoot) && existsSync(p) && statSync(p).isFile()) entry = [p, "text/javascript"];
  }
  if (!entry) {
    res.writeHead(404);
    res.end();
    return;
  }
  res.writeHead(200, { "Content-Type": entry[1] });
  res.end(readFileSync(entry[0]));
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

const browser = await chromium.launch({
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.on("console", (m) => {
  if (m.type() === "error" || m.type() === "warning") console.error("[page]", m.text());
});
await page.goto(`http://127.0.0.1:${port}/page.html?w=${W}&h=${H}`);
await page.waitForFunction(() => window.storyReady === true || window.storyError, null, { timeout: 600000 });
const err = await page.evaluate(() => window.storyError);
if (err) throw new Error(err);
const info = await page.evaluate((clips) => window.plan(clips), CLIPS);
console.error(`loaded: ${info.meshes} meshes, clips ${JSON.stringify(info.durations)}`);

async function frameJpeg(clip, t) {
  const dataUrl = await page.evaluate(([c, tt]) => window.renderAt(c, tt), [clip, t]);
  return Buffer.from(dataUrl.split(",")[1], "base64");
}

if (STILLS) {
  for (const spec of STILLS.split(",")) {
    const [clip, t] = spec.split(":");
    const dataUrl = await page.evaluate(([c, tt]) => window.renderAt(c, tt, "image/png"), [clip, Number(t)]);
    const file = outPath.replace(/\.mp4$/, "") + `-${clip}-${Number(t).toFixed(1)}s.png`;
    (await import("node:fs")).writeFileSync(file, Buffer.from(dataUrl.split(",")[1], "base64"));
    console.error("still", file);
  }
  await browser.close();
  server.close();
  process.exit(0);
}

const ff = spawn("ffmpeg", [
  "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
  "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", outPath,
], { stdio: ["pipe", "inherit", "inherit"] });

let n = 0;
const started = Date.now();
outer: for (const clip of CLIPS) {
  const dur = info.durations[clip];
  const frames = Math.round(dur * FPS);
  for (let k = 0; k <= frames; k++) {
    const buf = await frameJpeg(clip, (k / frames) * dur);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
    n++;
    if (n % 60 === 0) {
      const s = (Date.now() - started) / 1000;
      console.error(`${clip} ${k}/${frames} frames, ${(s / n).toFixed(2)} s/frame`);
    }
    if (MAX_FRAMES && n >= MAX_FRAMES) break outer;
  }
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await browser.close();
server.close();
console.error(`wrote ${outPath}: ${n} frames in ${((Date.now() - started) / 1000).toFixed(0)} s`);
