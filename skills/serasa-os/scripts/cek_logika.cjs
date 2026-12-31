#!/usr/bin/env node
/* cek_logika.cjs: apakah model bisa dibangun persis begitu. Aturannya di references/logika-konstruksi.md.

   node cek_logika.cjs <folder _serasa>            periksa, tulis _serasa/logika.json, cetak yang belum beres
   node cek_logika.cjs <folder _serasa> --lihat    cetak saja, tidak menulis apa pun
   node cek_logika.cjs <folder _serasa> --boleh "dinding 2:867,1633" --oleh Rani --bukti "parapet jemuran, sengaja rendah"

   Yang dibaca bentuk aslinya (viewport/model.json), bukan kotak batasnya. Butuh paket.py dulu (dibuat waktu sync atau terbit).
   tahapan.py menjalankannya sendiri tiap datanya berubah, jadi hasilnya tidak pernah basi.
   Hasilnya daftar buat dilihat di model satu per satu, bukan vonis. Yang memang disengaja dicatat lewat --boleh atas nama orang yang
   memutuskan, tidak pernah atas nama AI. Letak = lantai:x,y dalam cm sumbu model, berlaku buat temuan sejenis di radius 60 cm.
   Buat besi, letaknya ukuran beton ("besi kolom 150x300"). "beton *" = satu jenis diizinkan semua, misalnya rumah kayu. */
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const R = require(path.join(__dirname, '..', '..', '..', 'web', 'src', 'ruang.js'));

const SEL = 5;                                                           // cm, petak pemeriksaan
const BETON = ['plat', 'balok', 'sloof', 'kolom', 'pondasi', 'ring', 'latei', 'tangga beton'];
const PADAT = [...BETON, 'dinding', 'lantai', 'keramik', 'atap', 'rangka', 'luar', 'lain', 'tangga'];
const FD = /^(PB-)?FD\b|^SF1$|floor ?drain|saringan lantai/i, RD = /^(PB-)?RD\b|^SR2$|roof ?drain/i;
const RANGKA = 12, DEK = 40;                                             // cm. RANGKA: kasau C75 + reng 30 di antara kepala dinding dan penutup atap. DEK: jarak tumpuan papan decking
const BASAH = /^SN-(KD|KJ|SH)\b|kloset|closet|jongkok|shower/i;
const JUDUL = {
  beton: 'Lantai, dak, atau tangga tanpa beton di bawahnya', dinding: 'Dinding tidak sampai balok, plat, atau atap',
  ngambang: 'Dinding ngambang', alas: 'Dinding mulai dari lantai jadi, harusnya dari atas beton', celah: 'Beton bercelah',
  fd: 'Floor drain', rd: 'Roof drain', pipa: 'Ujung pipa tidak berakhir di benda', vent: 'Ujung pipa vent', besi: 'Variasi besi kebanyakan', ganda: 'Kusen dimodel dua kali',
  gantung: 'Benda menggantung tanpa kode, tidak masuk gambar, beban listrik, dan RAB',
};
const cocok = (rx, e) => rx.test(e.t || '') || rx.test(e.k || '') || rx.test(e.n || '');
const dalam = (b, x, y, s = 0) => x >= b[0] - s && x <= b[3] + s && y >= b[1] - s && y <= b[4] + s;
const tengah = e => [(e.b[0] + e.b[3]) / 2, (e.b[1] + e.b[4]) / 2, e.b[2]];
const jarak = (b, x, y, z) => Math.hypot(Math.max(b[0] - x, 0, x - b[3]), Math.max(b[1] - y, 0, y - b[4]), z === undefined ? 0 : Math.max(b[2] - z, 0, z - b[5]));
const m2 = n => n * SEL * SEL / 1e4, tinggi = z => (z < 0 ? '' : '+') + (z / 100).toFixed(2);

/* E: viewport/elemen.json. T: segitiga per elemen (R.urai). o: {L0, nama: ruang.json, struktur: struktur.json, boleh: logika_boleh.json} */
function periksa(E, T, o = {}) {
  const kelas = E.map(e => !e ? '' : e.c === 'tangga' && /beton|^TG-B|^PL-TG/i.test((e.t || '') + ' ' + (e.n || '')) ? 'tangga beton'
    : ['lantai', 'luar', 'lain'].includes(e.c) && /\b(talang|plat|rabat|tumpuan|bak|umpak) beton\b/i.test(e.n || '') ? 'plat' : /^F-LL\b/.test(e.t || '') ? 'luar' : e.c);
  // satu objek yang bahannya campur dipecah per bahan ("W-DL-L000-1 · keramik"), jadi disatukan lagi lewat kode dasarnya
  const dasar = E.map(e => e ? String(e.k || e.n || '').split(' · ')[0] : ''), berdinding = new Set(E.map((e, i) => e && !e.t && e.c === 'dinding' ? dasar[i] : '').filter(Boolean));
  // model yang sudah berkode: bidang tanpa kode dan tanpa tebal itu gambar bantu, bukan bagian bangunan. Yang punya tebal tetap diperiksa
  const padatan = E.filter(e => e && e.b && PADAT.includes(e.c)), berkode = padatan.length > 12 && padatan.filter(e => e.t).length / padatan.length > .8;
  const bantu = i => berkode && !E[i].t && [0, 1, 2].some(k => E[i].b[k + 3] - E[i].b[k] < .5);
  const beton = i => BETON.includes(kelas[i]), atap = i => ['atap', 'rangka'].includes(kelas[i]) || /^R-/.test(E[i].t || '');
  const dinding = i => E[i].t ? /^W/.test(E[i].t) : berdinding.has(dasar[i]) && ['dinding', 'keramik', 'luar'].includes(kelas[i]);
  const injak = i => ['lantai', 'keramik', 'plat', 'dinding', 'luar'].includes(kelas[i]) && !/^(KD|KL|PF|R|TC|ST|MD|SN|PB|E)-/.test(E[i].t || '');

  /* ---------- lantai, ruang, dan cara melapor ---------- */
  const Z = R.lantai(E, o.L0 || 0), L = Z.map(z => R.bacaLantai(T, E, z)), N = L.map((l, i) => R.beriNama(l, i, E, o.nama || [])), H = [];
  const tkt = z => { let l = 0; Z.forEach((q, i) => { if (z > q - 60) l = i; }); return l; };
  const ruang = (x, y, l) => { const g = L[l].di(x, y), c = N[l].filter(n => !g || n.g === g).sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y))[0]; return c ? (g ? '' : 'dekat ') + c.n : ''; };
  const boleh = (j, x, y, l) => Object.keys((o.boleh || {})[j] || {}).some(k => { if (k === '*') return true; const q = k.match(/^(\d+):(-?[\d.]+),(-?[\d.]+)$/); return q && +q[1] === l + 1 && Math.hypot(q[2] - x, q[3] - y) < 60; });
  const lapor = (j, x, y, z, ket, b = {}, l = tkt(z)) => { H.push({ jenis: j, letak: `${l + 1}:${Math.round(x)},${Math.round(y)}`, z: Math.round(z), ruang: ruang(x, y, l), ket, ...b, ...(boleh(j, x, y, l) ? { boleh: 1 } : {}) }); };

  /* ---------- petak 5 cm: muka mendatar [z, i] dan muka tegak dinding [z0, z1, i] ---------- */
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  E.forEach((e, i) => { if (e && e.b && (beton(i) || dinding(i) || injak(i) && kelas[i] !== 'luar')) { x0 = Math.min(x0, e.b[0]); y0 = Math.min(y0, e.b[1]); x1 = Math.max(x1, e.b[3]); y1 = Math.max(y1, e.b[4]); } });
  if (x0 > x1) return { temuan: H, lantai: Z, drain: { fd: [], rd: [] }, dak: [] };
  x0 -= 3 * SEL; y0 -= 3 * SEL;
  const w = Math.ceil((x1 - x0) / SEL) + 4, h = Math.ceil((y1 - y0) / SEL) + 4, datar = Array.from({ length: w * h }, () => []), tegak = new Map();
  const X = p => x0 + (p % w + .5) * SEL, Y = p => y0 + (Math.floor(p / w) + .5) * SEL, petak = (x, y) => { const a = Math.floor((x - x0) / SEL), b = Math.floor((y - y0) / SEL); return a < 0 || b < 0 || a >= w || b >= h ? -1 : b * w + a; };
  const batas = (v, a, n) => [Math.max(0, Math.floor((Math.min(...v) - a) / SEL)), Math.min(n - 1, Math.floor((Math.max(...v) - a) / SEL))];
  for (const [i, t] of T) {
    if (!E[i] || !PADAT.includes(kelas[i]) || bantu(i)) continue;
    for (let k = 0; k < t.length; k += 9) {
      const a = [t[k + 3] - t[k], t[k + 4] - t[k + 1], t[k + 5] - t[k + 2]], b = [t[k + 6] - t[k], t[k + 7] - t[k + 1], t[k + 8] - t[k + 2]];
      const d = a[0] * b[1] - b[0] * a[1], n = Math.hypot(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], d);
      if (n < 1e-6) continue;
      if (Math.abs(d) / n >= .25) {
        const [p0, p1] = batas([t[k], t[k + 3], t[k + 6]], x0, w), [q0, q1] = batas([t[k + 1], t[k + 4], t[k + 7]], y0, h);
        for (let q = q0; q <= q1; q++) for (let p = p0; p <= p1; p++) {
          const dx = x0 + (p + .5) * SEL - t[k], dy = y0 + (q + .5) * SEL - t[k + 1], u = (dx * b[1] - b[0] * dy) / d, v = (a[0] * dy - dx * a[1]) / d;
          if (u >= -.001 && v >= -.001 && u + v <= 1.001) datar[q * w + p].push([t[k + 2] + u * a[2] + v * b[2], i]);
        }
      } else if (dinding(i) && Math.abs(d) / n < .05) {                   // muka tegak: tinggi dinding dibaca dari sini, karena muka atas dan bawahnya sering tidak digambar
        const P = [0, 3, 6].map(q => [t[k + q], t[k + q + 1], t[k + q + 2]]), s = Math.abs(P[0][0] - P[1][0]) + Math.abs(P[0][0] - P[2][0]) > Math.abs(P[0][1] - P[1][1]) + Math.abs(P[0][1] - P[2][1]) ? 0 : 1;
        P.sort((p, q) => p[s] - q[s]); const pj = P[2][s] - P[0][s]; if (pj < .5) continue;
        for (let c = 0, m = Math.ceil(pj / 2.5); c <= m; c++) {
          const v = P[0][s] + pj * Math.min(.999, Math.max(.001, c / m)), sisi = (A, B) => { const f = (v - A[s]) / ((B[s] - A[s]) || 1); return [A[2] + (B[2] - A[2]) * f, A[1 - s] + (B[1 - s] - A[1 - s]) * f]; };
          const g = sisi(P[0], P[2]), f = v < P[1][s] ? sisi(P[0], P[1]) : sisi(P[1], P[2]), p = s ? petak(g[1], v) : petak(v, g[1]);
          if (p < 0) continue; if (!tegak.has(p)) tegak.set(p, []); tegak.get(p).push([Math.min(g[0], f[0]), Math.max(g[0], f[0]), i]);
        }
      }
    }
  }

  /* isi padat satu petak: [bawah, atas, i]. Muka satu objek dipasangkan dua-dua; kalau ganjil, dianggap padat dari terendah sampai tertinggi */
  const simpan = new Map(), padat = p => {
    if (simpan.has(p)) return simpan.get(p); const m = new Map(), out = [];
    for (const [z, i] of datar[p] || []) { const g = beton(i) ? i : dasar[i], a = m.get(g) || []; if (!a.some(q => Math.abs(q[0] - z) < .3)) a.push([z, i]); m.set(g, a); }
    for (const a of m.values()) { a.sort((p, q) => p[0] - q[0]); if (a.length % 2) out.push([a[0][0], a[a.length - 1][0], a[a.length - 1][1]]); else for (let k = 0; k < a.length; k += 2) out.push([a[k][0], a[k + 1][0], a[k + 1][1]]); }
    simpan.set(p, out); return out;
  };
  /* potongan dinding satu petak, dari muka tegaknya, per objek */
  const papan = new Map(), dindingDi = p => {
    if (papan.has(p)) return papan.get(p); const m = new Map(), out = [];
    for (const q of tegak.get(p) || []) { const g = dasar[q[2]]; if (!m.has(g)) m.set(g, []); m.get(g).push(q); }
    for (const a of m.values()) { a.sort((p, q) => p[0] - q[0]); let c = null; for (const q of a) if (c && q[0] <= c[1] + 1.5) { if (q[1] > c[1]) c[1] = q[1]; } else { c = [...q]; out.push(c); } }
    papan.set(p, out); return out;
  };
  const sekitar = p => [p, p - 1, p + 1, p - w, p + w, p - w - 1, p - w + 1, p + w - 1, p + w + 1];
  const kusen = E.filter(e => e && e.b && e.c === 'kusen'), lubang = E.filter(e => e && e.b && (e.c === 'kusen' || /^P-|^PA\d/.test(e.t || '')));
  // kusen dan pintu akses sering duduk di satu muka dinding, jadi arah tebalnya dilonggarkan 20 cm, arah panjangnya tetap 8
  const bukaan = (x, y, a, b) => lubang.some(e => { const t = e.b[3] - e.b[0] < e.b[4] - e.b[1], sx = t ? 20 : 8, sy = t ? 8 : 20; return x >= e.b[0] - sx && x <= e.b[3] + sx && y >= e.b[1] - sy && y <= e.b[4] + sy && e.b[2] < b - 1 && e.b[5] > a + 1; });

  /* petak bertanda yang bersebelahan jadi satu temuan. V: petak -> [z, nilai, i] */
  const kumpul = (V, dz = 25) => {
    const out = [], s = new Set();
    for (const m of V.keys()) {
      if (s.has(m)) continue; const a = [m], g = []; s.add(m);
      while (a.length) { const c = a.pop(); g.push(c); for (const q of sekitar(c)) if (V.has(q) && !s.has(q) && Math.abs(V.get(q)[0] - V.get(c)[0]) < dz) { s.add(q); a.push(q); } }
      const xs = g.map(X), ys = g.map(Y), zs = g.map(c => V.get(c)[0]).sort((a, b) => a - b), v = g.map(c => V.get(c)[1]).sort((a, b) => a - b), rx = Math.max(...xs) - Math.min(...xs) + SEL, ry = Math.max(...ys) - Math.min(...ys) + SEL;
      const mx = xs.reduce((a, b) => a + b) / g.length, my = ys.reduce((a, b) => a + b) / g.length, t = g.reduce((a, b) => Math.hypot(X(a) - mx, Y(a) - my) < Math.hypot(X(b) - mx, Y(b) - my) ? a : b);
      // inti: petak yang sekelilingnya 25x25 cm ikut kena. Ambang jendela dan kepala dinding tidak punya inti
      const inti = g.some(c => { for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) { const q = V.get(c + a * w + b); if (!q || Math.abs(q[0] - V.get(c)[0]) > 25) return false; } return true; });
      out.push({ n: g.length, x: X(t), y: Y(t), z: zs[0], za: zs[zs.length - 1], v: v[v.length >> 1], pj: Math.max(rx, ry), inti, el: [...new Set(g.map(c => dasar[V.get(c)[2]]))].slice(0, 3).join(', ') });
    }
    return out.sort((a, b) => b.n - a.n);
  };
  const gabung = (G, f) => { const m = new Map(); for (const g of G) { const k = g.el + tkt(g.z), a = m.get(k); if (!a) m.set(k, { ...g, kali: 1 }); else { a.n += g.n; a.pj += g.pj; a.z = Math.min(a.z, g.z); a.za = Math.max(a.za, g.za); a.kali++; } } for (const g of m.values()) f(g); };

  /* ---------- 1. yang diinjak punya beton ---------- */
  const lapis = () => Z.map(() => new Map()), kosong = lapis(), dak = new Map();
  // papan decking memikul dirinya di antara tumpuan, jadi betonnya cukup ada dalam 40 cm. Kepala dinding rendah, bangku, dan meja (sampai 75 cm) yang menyatu dengan dinding bukan lantai
  const dek = i => /^F-DK\b/.test(E[i].t || '') || /decking/i.test(E[i].n || ''), duduk = (p, b) => { const r = DEK / SEL; for (let a = -r; a <= r; a++) for (let c = -r; c <= r; c++) if (a * a + c * c <= r * r && datar[p + a * w + c] && padat(p + a * w + c).some(q => beton(q[2]) && q[0] < b + 2 && q[1] > b - 35)) return true; return false; };
  for (let p = 0; p < datar.length; p++) {
    if (!datar[p].length) continue; const S = padat(p);
    for (const q of S) {
      const [, b, i] = q; if (!injak(i)) continue; const lain = S.filter(r => r !== q), lega = kelas[i] === 'dinding' ? 180 : 150;
      if (lain.some(r => r[1] > b + 1 && r[0] < b + lega)) continue;
      if (!S.some(r => beton(r[2]) && r[0] < b + 2 && r[1] > b - (kelas[i] === 'dinding' ? 82 : 36)) && !(kelas[i] === 'luar' && b < (Z[0] || 0) + 60) && !(dek(i) && duduk(p, b))) kosong[tkt(b)].set(p, [b, 0, i]);
      if (b > (Z[0] || 0) + 200 && !lain.some(r => r[1] > b + 1)) dak.set(p, [b, 0, i]);
    }
  }
  gabung(kosong.flatMap(V => kumpul(V)).filter(g => m2(g.n) >= .25 && g.inti), g => { if (m2(g.n) < .5) return; const t = g.za - g.z > 60; lapor('beton', g.x, g.y, g.z, `${m2(g.n).toFixed(1)} m2 di ${tinggi(g.z)}${t ? ` sampai ${tinggi(g.za)}` : ''}`, { m2: +m2(g.n).toFixed(2), el: g.el }); });

  /* ---------- 2. dinding dari beton sampai beton ---------- */
  const pendek = lapis(), gantung = lapis(), alas = lapis();
  for (const p of tegak.keys()) {
    const x = X(p), y = Y(p), W = dindingDi(p), near = sekitar(p), S = [], D = [];
    for (const q of near) { for (const r of padat(q)) if (beton(r[2]) || atap(r[2])) S.push(r); if (tegak.has(q)) for (const r of dindingDi(q)) D.push(r); }
    for (const [a, b, i] of W) {
      if (b - a < 20) continue; const lain = [...S, ...D.filter(r => r[0] < a - 1 || r[1] > b + 1)];
      if (!lain.some(r => r[0] <= b + 3 && r[1] > b + 1)) { const n = lain.filter(r => r[0] > b + 3).sort((r, t) => r[0] - t[0])[0]; if (n && !dinding(n[2]) && n[0] - b <= 120 && !(atap(n[2]) && n[0] - b <= RANGKA) && !S.some(r => beton(r[2]) && Math.abs(r[1] - b) <= 6 && r[0] < b - 8) && !bukaan(x, y, b, n[0])) pendek[tkt(b - 150)].set(p, [b, n[0] - b, i]); }
      if (!lain.some(r => r[1] >= a - 3 && r[0] < a - 1)) { const n = lain.filter(r => r[1] < a - 3).sort((r, t) => t[1] - r[1])[0]; if (n && !dinding(n[2]) && a - n[1] <= 30 && !bukaan(x, y, n[1], a)) (beton(n[2]) && a - n[1] <= 12 ? alas : gantung)[tkt(a)].set(p, [a, a - n[1], i]); }
    }
  }
  const garis = (V, f) => { for (const g of V.flatMap(v => kumpul(v))) if (g.pj >= 30 && g.n >= 6) f(g); };
  const sama = (V, f) => { const m = new Map(); garis(V, g => { const k = `${g.el}|${Math.round(g.z / 10)}|${tkt(g.z - 150)}`, a = m.get(k); if (!a) m.set(k, { ...g, lo: g.v, hi: g.v }); else { a.pj += g.pj; a.lo = Math.min(a.lo, g.v); a.hi = Math.max(a.hi, g.v); } }); for (const g of [...m.values()].sort((a, b) => b.pj - a.pj)) f({ ...g, m: +Math.max(.3, g.pj / 200).toFixed(1), cm: Math.round(g.lo) === Math.round(g.hi) ? `${Math.round(g.hi)}` : `${Math.round(g.lo)} sampai ${Math.round(g.hi)}` }); };
  sama(pendek, g => lapor('dinding', g.x, g.y, g.z, `sekitar ${g.m} m berhenti di ${tinggi(g.z)}, kurang ${g.cm} cm`, { m: g.m, cm: Math.round(g.hi), el: g.el }, tkt(g.z - 150)));
  sama(gantung, g => lapor('ngambang', g.x, g.y, g.z, `sekitar ${g.m} m mulai di ${tinggi(g.z)}, celah ${g.cm} cm di bawahnya`, { m: g.m, cm: Math.round(g.hi), el: g.el }));
  const A = {}; garis(alas, g => { const a = A[tkt(g.z)] = A[tkt(g.z)] || { ...g, pj: 0 }; a.pj += g.pj / 2; });       // sebabnya satu, dilaporkan sekali per lantai
  for (const g of Object.values(A)) if (g.pj >= 100) lapor('alas', g.x, g.y, g.z, `${Math.round(g.pj / 100)} m dinding di lantai ini mulai ${Math.round(g.v)} cm di atas betonnya`, { m: Math.round(g.pj / 100), cm: Math.round(g.v) });

  /* ---------- 3. beton yang dicor bareng ketemu pas ---------- */
  const B = E.map((e, i) => [e, i]).filter(([e, i]) => e && e.b && beton(i));
  for (let a = 0; a < B.length; a++) for (let c = a + 1; c < B.length; c++) {
    const p = B[a][0].b, q = B[c][0].b, s = [0, 1, 2].map(k => Math.max(p[k], q[k]) - Math.min(p[k + 3], q[k + 3])), k = s.findIndex(v => v > .5 && v < 6);
    if (k < 0 || s.some((v, j) => j !== k && v > -5)) continue; const K = [kelas[B[a][1]], kelas[B[c][1]]]; if (K.includes('pondasi') && !K.includes('kolom')) continue;
    const t = [0, 1, 2].map(j => (Math.max(p[j], q[j]) + Math.min(p[j + 3], q[j + 3])) / 2); if (B.some(([e], j) => j !== a && j !== c && t.every((v, m) => v > e.b[m] - .1 && v < e.b[m + 3] + .1))) continue;
    lapor('celah', t[0], t[1], t[2], `${B[a][0].k || B[a][0].n} dan ${B[c][0].k || B[c][0].n} berjarak ${s[k].toFixed(1)} cm`);
  }

  /* ---------- 4. tiap ujung pipa berakhir di benda: kran, alat, floor drain, roof drain, bak kontrol, atau saluran ---------- */
  const ada = rx => E.filter(e => e && e.b && cocok(rx, e)), sn = E.filter(e => e && e.b && e.c === 'sanitair'), benda = E.filter(e => e && e.b && (['plumbing', 'sanitair'].includes(e.c) || cocok(FD, e) || cocok(RD, e)));
  const fd = ada(FD).map(e => { const [x, y, z] = tengah(e); return { x, y, z, n: e.k || e.n, ada: 1 }; }), rd = ada(RD).map(e => { const [x, y, z] = tengah(e); return { x, y, z, n: e.k || e.n, ada: 1 }; }), putus = [], ven = [];
  for (const [i, t] of T) {
    const e = E[i]; if (!e || e.c !== 'plumbing' || !(e.D > 0) || !/^air-|^vent$/.test(e.sys || '')) continue;
    const k = [0, 1, 2].reduce((a, b) => e.b[b + 3] - e.b[b] > e.b[a + 3] - e.b[a] ? b : a), pj = e.b[k + 3] - e.b[k]; if (pj < Math.max(12, e.D * 1.6)) continue;
    const ujung = [e.b[k], e.b[k + 3]].map(v => { const s = [0, 0, 0]; let n = 0; for (let q = 0; q < t.length; q += 3) if (Math.abs(t[q + k] - v) < Math.max(.5, e.D * .3)) { for (let j = 0; j < 3; j++) s[j] += t[q + j]; n++; } return s.map(v => v / (n || 1)); }), puncak = Math.max(ujung[0][2], ujung[1][2]);
    for (const [x, y, z] of ujung) {
      if (benda.some(q => q !== e && jarak(q.b, x, y, z) <= Math.max(3, e.D * .6))) continue;
      const tegak = k === 2 && z > puncak - 1, l = tkt(z + 45), titik = { x, y, z, n: e.k || e.n };
      if (e.sys === 'vent' && tegak) { ven.push(titik); continue; }
      if (e.sys === 'air-bersih' && sn.some(q => jarak(q.b, x, y, z) < 40)) continue;
      if (e.sys === 'air-bekas' && tegak && z > Z[l] - 45 && z < Z[l] + 10) fd.push(titik); else if (e.sys === 'air-hujan' && (tegak || (datar[petak(x, y)] || []).some(([q, j]) => atap(j) && Math.abs(q - z) < 20))) rd.push(titik); else putus.push([e, x, y, z]);
    }
  }
  for (const [e, x, y, z] of putus) lapor('pipa', x, y, z, `${e.sys.replace('-', ' ')}: ${e.k || e.n} berakhir di ${tinggi(z)} tanpa ${e.sys === 'air-bersih' ? 'kran atau alat' : 'sambungan'}`);

  // SNI 8153:2015 6.13.2: 15 cm di atas atap, 200 cm kalau atapnya dipakai orang
  for (const { x, y, z, n } of ven) {
    const S = sekitar(petak(x, y)).flatMap(q => padat(q)).filter(r => E[r[2]].c !== 'plumbing'), b = S.filter(r => r[1] <= z + 1).sort((p, q) => q[1] - p[1])[0];
    if (S.some(r => r[0] > z + 1)) lapor('vent', x, y, z, `${n} berhenti di ${tinggi(z)}, masih di bawah atap atau plat`);
    else if (b && z - b[1] < (atap(b[2]) ? 14 : 199)) lapor('vent', x, y, z, `${n} cuma ${Math.round(z - b[1])} cm di atas ${atap(b[2]) ? 'atap, minimal 15' : 'lantai yang dipakai orang, minimal 200'}`);
  }

  /* ---------- 5. floor drain di sudut dan dekat sanitair, roof drain di tiap bidang yang menampung air ---------- */
  const basah = new Map(), tanpa = (D, j, s) => { const m = {}; for (const f of D) if (!f.ada) (m[tkt(f.z + 45)] = m[tkt(f.z + 45)] || []).push(f); for (const v of Object.values(m)) lapor(j, v[0].x, v[0].y, v[0].z, `${v.length} ujung pipa di lantai ini belum ada benda ${s}-nya`, { n: v.length }, tkt(v[0].z + 45)); };
  tanpa(fd, 'fd', 'floor drain'); tanpa(rd, 'rd', 'roof drain');
  for (const e of sn) if (cocok(BASAH, e)) { const [x, y, z] = tengah(e), l = tkt(z); let g = L[l].di(x, y); for (let r = 10; !g && r <= 60; r += 10) for (const [a, b] of [[r, 0], [-r, 0], [0, r], [0, -r]]) g = g || L[l].di(x + a, y + b); if (!basah.has(l + ':' + g)) basah.set(l + ':' + g, [x, y, Z[l], l, g]); }
  for (const [x, y, z, l, g] of basah.values()) if (!fd.some(f => tkt(f.z + 45) === l && (g && L[l].di(f.x, f.y) === g || Math.hypot(f.x - x, f.y - y) < 120))) lapor('fd', x, y, z, 'kamar mandi ini belum punya floor drain', {}, l);
  for (const { x, y, z, n } of fd) {
    const l = tkt(z + 45), g = L[l].di(x, y), jauh = (a, b) => { let r = 0; while (g && r < 400 && L[l].di(x + a * r, y + b * r) === g) r += SEL; return r; };
    const sx = Math.min(jauh(1, 0), jauh(-1, 0)), sy = Math.min(jauh(0, 1), jauh(0, -1)), s = Math.min(1e4, ...sn.filter(e => tkt(e.b[2]) === l).map(e => jarak(e.b, x, y)));
    if (!g || !basah.has(l + ':' + g)) continue;                          // aturan sudut cuma buat kamar mandi
    if (sx > 30 || sy > 30) lapor('fd', x, y, z, `${n} tidak di sudut, ${sx} dan ${sy} cm dari dinding`, {}, l);
    if (s > 90) lapor('fd', x, y, z, `${n} ${Math.round(s)} cm dari sanitair terdekat, maksimal 90`, {}, l);
  }
  for (const g of kumpul(dak)) if (m2(g.n) >= 1 && g.inti && !rd.some(r => { const v = dak.get(petak(r.x, r.y)); return v ? Math.abs(v[0] - g.z) < 40 && Math.abs(r.x - g.x) <= g.pj && Math.abs(r.y - g.y) <= g.pj : Math.hypot(r.x - g.x, r.y - g.y) < g.pj / 2 && Math.abs(r.z - g.z) < 60; })) lapor('rd', g.x, g.y, g.z, `${m2(g.n).toFixed(1)} m2 terbuka di ${tinggi(g.z)} belum punya roof drain`, { m2: +m2(g.n).toFixed(1), el: g.el });

  /* ---------- 6. jumlah variasi besi dan kusen ganda ---------- */
  const st = o.struktur || {}, pakai = new Set((st.batang || []).map(b => ((st.penampang || {})[b.s] || {}).tipe || b.s));      // cuma tipe yang benar-benar dipasang
  const U = {}; for (const [k, t] of Object.entries(st.tipe || {})) if ((!pakai.size || pakai.has(k)) && t && t.b && t.h && ['kolom', 'balok', 'sloof'].includes(t.g)) { const u = `${t.g} ${t.b}x${t.h}`; (U[u] = U[u] || {})[JSON.stringify([t.n, t.d, t.atas, t.bawah, t.sk])] = k; }
  const B9 = (o.boleh || {}).besi || {}; for (const [u, b] of Object.entries(U)) if (Object.keys(b).length > 3) H.push({ jenis: 'besi', letak: '', ruang: '', ket: `${u} punya ${Object.keys(b).length} variasi besi, maksimal 3`, ...(B9[u] || B9['*'] ? { boleh: 1 } : {}) });
  const G = {}; for (const e of kusen) if (e.t) { const s = ((e.r || '') + ' ' + (e.n || '')).match(/\((terbuka|tertutup)\)/i); if (s) (G[e.t] = G[e.t] || {})[s[1].toLowerCase()] = e; }
  for (const [t, g] of Object.entries(G)) if (g.terbuka && g.tertutup) lapor('ganda', ...tengah(g.tertutup), `${t} ada dua, terbuka dan tertutup. Yang dihitung satu, satunya lagi dipindah ke tag tanpa kode`);
  /* ---------- 7. lampu, kipas, dan alat yang menggantung tanpa kode. Potongan yang bersambung disatukan jadi satu benda, lalu diukur jaraknya ke lantai di bawahnya ---------- */
  if (berkode) {
    const satu = n => { const p = Array.from({ length: n }, (_, i) => i), cari = a => { while (p[a] !== a) a = p[a] = p[p[a]]; return a; }; return [cari, (a, b) => { a = cari(a); b = cari(b); if (a !== b) p[a] = b; }]; };
    const lebar = (b, c) => { for (let j = 0; j < 3; j++) { b[j] = Math.min(b[j], c[j]); b[j + 3] = Math.max(b[j + 3], c[j + 3]); } return b; }, P = [];
    for (const [i, t] of T) {
      if (!E[i] || !E[i].b || E[i].k || E[i].t) continue; const n = t.length / 9, [cari, ikat] = satu(n), titik = new Map(), B = new Map();
      for (let q = 0; q < n; q++) for (let s = 0; s < 9; s += 3) { const k = `${Math.round(t[q * 9 + s])},${Math.round(t[q * 9 + s + 1])},${Math.round(t[q * 9 + s + 2])}`; if (titik.has(k)) ikat(titik.get(k), q); else titik.set(k, q); }
      for (let q = 0; q < n; q++) for (let s = 0; s < 9; s += 3) { const v = [t[q * 9 + s], t[q * 9 + s + 1], t[q * 9 + s + 2]], a = cari(q); B.set(a, lebar(B.get(a) || [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], [...v, ...v])); }
      for (const b of B.values()) if (Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) >= 3) P.push([b, i]);
    }
    P.sort((a, b) => a[0][0] - b[0][0]); const kena = (a, b, s) => [0, 1, 2].every(j => a[j] - s <= b[j + 3] && b[j] - s <= a[j + 3]), [cari, ikat] = satu(P.length), S = new Map();
    for (let a = 0; a < P.length; a++) for (let b = a + 1; b < P.length && P[b][0][0] <= P[a][0][3] + 2; b++) if (kena(P[a][0], P[b][0], 2)) ikat(a, b);
    P.forEach(([b, i], a) => { a = cari(a); const g = S.get(a) || { b: [...b], i }; lebar(g.b, b); S.set(a, g); });
    const alat = E.filter(e => e && e.b && e.t && ['listrik', 'plumbing', 'sanitair', 'ac'].includes(e.c));
    for (const { b, i } of S.values()) {
      const u = [0, 1, 2].map(j => b[j + 3] - b[j]); if (Math.min(...u) < .5 || alat.some(e => kena(e.b, b, 2))) continue;      // bidang tipis itu gambar bantu. Yang nempel ke titik berkode sudah terwakili kodenya
      let z = -1e9; for (let y = b[1]; y <= b[4] + SEL; y += SEL) for (let x = b[0]; x <= b[3] + SEL; x += SEL) for (const [q, j] of datar[petak(Math.min(x, b[3]), Math.min(y, b[4]))] || []) if (q <= b[2] + 1 && q > z && (E[j].k || E[j].t) && (injak(j) || beton(j))) z = q;
      if (z < -1e8 || b[2] - z < 180) continue;
      lapor('gantung', (b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2], `benda ${u.map(Math.round).join(' x ')} cm di ${tinggi(b[2])}, ${Math.round(b[2] - z)} cm di atas lantai, belum punya kode (${E[i].n})`, {}, tkt(z + 10));
    }
  }
  return { temuan: H, lantai: Z.map(z => Math.round(z)), drain: { fd, rd }, dak: kumpul(dak).filter(g => m2(g.n) >= 1).map(g => ({ letak: `${tkt(g.z) + 1}:${Math.round(g.x)},${Math.round(g.y)}`, z: g.z, m2: +m2(g.n).toFixed(1) })) };
}

/* sidik data yang dibaca. Rumusnya sama dengan sidik_logika di tahapan.py */
const SUMBER = ['viewport/elemen.json', 'struktur.json', 'ruang.json', 'logika_boleh.json'], md5 = b => crypto.createHash('md5').update(b).digest('hex').slice(0, 12);
const sidik = d => md5(Buffer.concat(SUMBER.map(f => path.join(d, f)).filter(f => fs.existsSync(f)).map(f => fs.readFileSync(f))));

if (require.main === module) {
  const [d, ...a] = process.argv.slice(2), baca = (f, x) => fs.existsSync(path.join(d, f)) ? JSON.parse(fs.readFileSync(path.join(d, f), 'utf8')) : x;
  const isi = n => a.includes(n) ? a[a.indexOf(n) + 1] || '' : null, gagal = s => { console.error(s); process.exit(2); };
  if (!d) gagal('node cek_logika.cjs <folder _serasa> [--lihat] [--boleh "jenis letak" --oleh Nama --bukti "alasan"]');
  const m = baca('viewport/model.json'), E = baca('viewport/elemen.json'); if (!m || !E) gagal('viewport/model.json belum ada. Jalankan paket.py dulu.');
  if (isi('--boleh') !== null) {
    const [, j, k] = isi('--boleh').match(/^(\S+)\s+(.+)$/) || [], oleh = (isi('--oleh') || '').trim(), alasan = (isi('--bukti') || '').trim(), B = baca('logika_boleh.json', {});
    if (!JUDUL[j] || !(k === '*' || (j === 'besi' ? /^\w+ \d+x\d+$/ : /^\d+:-?\d+,-?\d+$/).test(k))) gagal(`tulis jenis dan letaknya, misalnya "dinding 2:867,1633" atau "besi kolom 150x300". Jenis: ${Object.keys(JUDUL).join(', ')}`);
    if (!oleh || !alasan) gagal('--oleh dan --bukti wajib diisi'); if (/^(ai|claude|codex|chatgpt)$/i.test(oleh)) gagal('pengecualian harus atas nama orang yang memutuskan');
    (B[j] = B[j] || {})[k] = { alasan, oleh, tgl: new Date().toISOString().slice(0, 10) }; fs.writeFileSync(path.join(d, 'logika_boleh.json'), JSON.stringify(B, null, 1));
  }
  const L0 = ((baca('project.json', {}).level || []).find(l => l && l.kode === 'L+000') || {}).elev || 0;
  const r = periksa(E, R.urai(m), { L0, nama: baca('ruang.json', { nama: [] }).nama, struktur: baca('struktur.json'), boleh: baca('logika_boleh.json', {}) });
  if (!a.includes('--lihat')) fs.writeFileSync(path.join(d, 'logika.json'), JSON.stringify({ tgl: new Date().toISOString().slice(0, 10), sidik: sidik(d), skrip: md5(fs.readFileSync(__filename)), ...r }, null, 1));
  for (const [j, s] of Object.entries(JUDUL)) {
    const t = r.temuan.filter(q => q.jenis === j && !q.boleh); if (!t.length) continue; console.log(`${s}: ${t.length}`);
    for (const q of t.slice(0, 14)) console.log(`  ${q.letak.padEnd(12)} ${q.ruang ? q.ruang + ': ' : ''}${q.ket}${q.el ? ` [${q.el}]` : ''}`); if (t.length > 14) console.log(`  dan ${t.length - 14} lagi, semuanya di logika.json`);
  }
  const n = r.temuan.filter(q => !q.boleh).length, b = r.temuan.length - n; console.log((n ? `${n} hal harus dilihat di model.` : 'Tidak ada temuan.') + (b ? ` ${b} lagi sengaja begitu, dicatat atas nama orangnya.` : ''));
}
module.exports = { periksa, JUDUL, sidik };
