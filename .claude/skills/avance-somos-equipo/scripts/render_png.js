// Uso: node render_png.js <archivo.html> <archivo.png>
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [src, out] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(src));
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
})();
