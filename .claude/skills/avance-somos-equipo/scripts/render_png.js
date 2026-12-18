// Uso: node render_png.js <a.html> <a.jpg|png> [<b.html> <b.jpg> ...]
// Fichas de 1080 px de ancho (formato WhatsApp), colores y tipografías Lumen.
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const args = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  for (let i = 0; i + 1 < args.length; i += 2) {
    await p.goto('file://' + path.resolve(args[i]), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    const out = args[i + 1];
    await p.screenshot(/\.jpe?g$/i.test(out) ? { path: out, fullPage: true, type: 'jpeg', quality: 85 } : { path: out, fullPage: true });
  }
  await b.close();
})();
