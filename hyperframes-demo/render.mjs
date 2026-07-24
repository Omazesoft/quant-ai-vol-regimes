// Render segment.html -> segment.mp4 by stepping window.seek(t) frame by frame.
// Deterministic and framework-free: what you preview is exactly what you get.
//
// Setup + run (in this folder):
//   sudo apt-get update && sudo apt-get install -y ffmpeg   # if missing
//   npm i playwright
//   npx playwright install --with-deps chromium
//   node render.mjs
//
import { chromium } from 'playwright';
import { execSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const FPS = 30, DURATION = 18, W = 1920, H = 1080;
const DIR = 'frames';

rmSync(DIR, { recursive: true, force: true });
mkdirSync(DIR);

const url = 'file://' + resolve('segment.html') + '?render=1';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await page.goto(url);
await page.waitForFunction('typeof window.seek === "function"');
// let fonts settle so the first frames aren't unstyled
await page.waitForTimeout(400);

const total = Math.round(FPS * DURATION);
process.stdout.write(`Rendering ${total + 1} frames at ${W}x${H} @ ${FPS}fps...\n`);
for (let i = 0; i <= total; i++) {
  await page.evaluate((t) => window.seek(t), i / FPS);
  await page.screenshot({ path: `${DIR}/f-${String(i).padStart(4, '0')}.png`,
                          clip: { x: 0, y: 0, width: W, height: H } });
  if (i % 30 === 0) process.stdout.write(`  ${i}/${total}\r`);
}
await browser.close();

process.stdout.write('\nEncoding MP4 with ffmpeg...\n');
execSync(
  `ffmpeg -y -framerate ${FPS} -i ${DIR}/f-%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 segment.mp4`,
  { stdio: 'inherit' }
);
console.log('\nDone -> segment.mp4');
