// Export a story job as carousel slides:  node slides.js job.json outdir   (TEMPLATE story.html)
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs');
(async () => {
  const [jobPath, out] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const job = JSON.parse(fs.readFileSync(jobPath, 'utf8'));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => { console.log('PAGE ERROR', e.message); process.exit(1); });
  await p.goto('file://' + path.join(__dirname, 'story.html'));
  const info = await p.evaluate(j => window.setup(j), job);
  for (const [i, [a, z]] of info.scenes.entries()) {
    await p.evaluate(t => window.seek(t), z - 0.02);
    await p.screenshot({ path: path.join(out, `slide-${i + 1}.jpg`), type: 'jpeg', quality: 93 });
  }
  await b.close(); console.log('slides', info.scenes.length);
})();
