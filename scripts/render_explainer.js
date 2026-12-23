#!/usr/bin/env node
// Record an accessory's animated explainer as an MP4, frame by frame, so the video never drops a frame.
//   node scripts/render_explainer.js <index.html> <out.mp4> [--stills <dir>]
// Needs Playwright with Chromium and ffmpeg.
"use strict";
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

(async () => {
  const [page_, out, flag, dir] = process.argv.slice(2);
  if (!page_ || !out) throw new Error("usage: render_explainer.js <index.html> <out.mp4> [--stills <dir>]");
  const fps = 25;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("file://" + path.resolve(page_));
  const { seconds, starts } = await page.evaluate(() => ({ seconds: window.tourSeconds, starts: window.stageStarts }));
  const ffmpeg = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
  const stillAt = new Map(starts.map((s, i) => [Math.round((s + (([...starts, seconds][i + 1] - s) * 0.7)) * fps), i + 1]));
  if (flag === "--stills") fs.mkdirSync(dir, { recursive: true });
  for (let i = 0; i < Math.floor(seconds * fps); i++) {
    await page.evaluate((dt) => window.videoFrame(dt), 1 / fps);
    const shot = await page.screenshot({ type: "jpeg", quality: 92 });
    if (flag === "--stills" && stillAt.has(i)) fs.writeFileSync(path.join(dir, `stage-${stillAt.get(i)}.jpg`), shot);
    if (!ffmpeg.stdin.write(shot)) await new Promise((r) => ffmpeg.stdin.once("drain", r));
  }
  ffmpeg.stdin.end();
  const code = await new Promise((r) => ffmpeg.on("close", r));
  await browser.close();
  if (errors.length || code) throw new Error(errors.join("\n") || `ffmpeg exited ${code}`);
  console.log(`${out}: ${seconds} s at ${fps} fps`);
})().catch((e) => { console.error(e.message || e); process.exit(1); });
