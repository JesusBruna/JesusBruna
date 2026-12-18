// Uso: node render_png.js <a.html> <a.jpg|png> [<b.html> <b.jpg> ...]
// Las fichas Lumen son una columna de 428 px; se capturan a 3x (1284 px de ancho).
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const args = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 428, height: 900 }, deviceScaleFactor: 3 });
  for (let i = 0; i + 1 < args.length; i += 2) {
    await p.goto('file://' + path.resolve(args[i]), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    const out = args[i + 1];
    await p.screenshot(/\.jpe?g$/i.test(out) ? { path: out, fullPage: true, type: 'jpeg', quality: 82 } : { path: out, fullPage: true });
  }
  await b.close();
})();
