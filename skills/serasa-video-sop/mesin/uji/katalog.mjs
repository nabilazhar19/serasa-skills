// cek halaman katalog: klik, simpan, tab, lebar. node uji/katalog.mjs [folder]
import { chromium } from 'playwright-core';
const D = process.argv[2] || new URL('../../katalog', import.meta.url).pathname, b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome' }), G = [];
for (const [n, w, h] of [['hp', 400, 900], ['lebar', 1180, 900]]) { const p = await b.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', (e) => G.push(n + ' ' + e.message)); p.on('console', (m) => m.type() === 'error' && G.push(n + ' ' + m.text()));
  await p.goto(`file://${D}/index.html`); await p.waitForTimeout(300); await p.screenshot({ path: `/tmp/kt_${n}_1.png` }); const N = await p.textContent('#j-semua');
  await p.click('#paket1'); await p.click('[data-k="BSI-02"][data-v="n"]'); await p.click('[data-c="BSI-02"]'); await p.fill('#c-BSI-02', 'fokus ke sengkang dulu'); await p.waitForTimeout(900);
  await p.click('[data-kel="sheet"]'); const sh = await p.$$eval('.sop', (x) => x.length); await p.click('[data-kel="semua"]');
  await p.click('#t-beda'); await p.waitForTimeout(150); await p.screenshot({ path: `/tmp/kt_${n}_3.png` }); await p.click('[data-borong]'); await p.click('[data-k="CCK-14"][data-v="t"]'); const bd = [await p.$$eval('#p-beda .on.s', (x) => x.length), await p.$$eval('#p-beda .on.t', (x) => x.length), await p.textContent('#t-beda')];
  const g = await p.evaluate(() => ({ lebarKonten: document.documentElement.scrollWidth, lebar: innerWidth, s: document.getElementById('j-s').textContent, n: document.getElementById('j-n').textContent })); console.log(n, N, 'sheet', sh, 'beda', bd.join('/'), JSON.stringify(g));
  await p.click('#t-produksi'); await p.waitForTimeout(150); await p.click('.jl summary'); await p.screenshot({ path: `/tmp/kt_${n}_2.png` }); await p.click('#t-sni'); await p.waitForTimeout(150); await p.close(); }
await b.close(); console.log('galat', G);
