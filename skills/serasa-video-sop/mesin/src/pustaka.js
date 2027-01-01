// Pustaka lapangan: panggung siap pakai + perabot yang sering muncul di video SOP. Satuan meter, muka lantai = 0.
import { THREE, V3, acak } from './inti.js';
import * as Aset from './aset.js';
import * as Bahan from './bahan.js';
import * as Besi from './besi.js';
import * as Lapangan from './lapangan.js';
const { mesh } = Lapangan;
const E = new THREE.Euler(), Q = new THREE.Quaternion(), M = new THREE.Matrix4(), satu = V3(1, 1, 1);
export const larik = (geo, bahan, L) => { const o = new THREE.InstancedMesh(geo, bahan, L.length); L.forEach((m, i) => o.setMatrixAt(i, m)); o.castShadow = o.receiveShadow = true; return o; };
export const mat = (x, y, z, rx = 0, ry = 0, rz = 0, order = 'XYZ') => M.compose(V3(x, y, z), Q.setFromEuler(E.set(rx, ry, rz, order)), satu).clone();

/** isi bersama semua adegan: lantai, langit, perumahan, bahan. dibuat sekali, dipindah ke adegan yang lagi digambar */
const bersama = new WeakMap();
async function siapkan(R) {
  const g = new THREE.Group(), lt = await Lapangan.kubah(), b = await Lapangan.bahanLapangan(); g.add(lt, Lapangan.pelat(b), await Lapangan.perumahan(b), Lapangan.kanopi({}), Lapangan.gunung({ r: 430, tinggi: 74, warna: '#7f98a9', benih: 2 }), Lapangan.gunung({ r: 360, tinggi: 40, warna: '#7b9486', kabut: '#cddbdc', benih: 9 }));
  b.ulir = await Bahan.besiTulangan({ karat: 0.40 }); b.sengkang = await Bahan.besiTulangan({ karat: 0.52, warna: '#4a4e53' }); b.kawat = Bahan.polos({ warna: '#34363a', kasar: 0.42, logam: 0.85, lokal: false, kotor: 0.35 }); b.tahu = await Bahan.permukaan('beton_cor', { ukuran: 0.35, warna: '#a3a098', debu: 0.1, variasi: 0.15, normal: 1.3 });
  return { g, lt, b, env: await Aset.lingkungan(R.r) };
}
export async function panggung(R) {
  if (!bersama.has(R)) bersama.set(R, siapkan(R)); const { g, lt, b, env } = await bersama.get(R), sc = new THREE.Scene(); sc.environment = env; sc.fog = new THREE.FogExp2('#cfdbe4', 0.0058); sc.add(g);
  return { sc, lt, b, aktif() { if (g.parent !== sc) sc.add(g); } };
}
export const tumpukBesi = (b, L, n, benih = 4, d = 0.016) => { const g = new THREE.Group(), A = acak(benih), l = []; for (let i = 0; i < n; i++) { const br = Math.floor(i / 9), x = (i % 9) * d * 1.14 + (br % 2) * d * 0.55; l.push(mat(L / 2 + (A() - 0.5) * 0.14, d * 0.5 + br * d * 0.9 + 0.042, x + (A() - 0.5) * 0.004, (A() - 0.5) * 0.006, A() * 6, Math.PI / 2 + (A() - 0.5) * 0.003, 'XZY')); } g.add(larik(Besi.batangUlir(d, L, { rinci: 0.4 }), b.ulir, l)); for (const x of [-L * 0.33, 0.05, L * 0.34]) g.add(mesh(Besi.kotakTumpul(0.05, 0.04, 0.34, 0.003), b.kaso, x, 0.02, 0.07)); return g; };
export const tumpukSengkang = (b, n, benih = 5, { sisi = 0.22, dS = 0.010 } = {}) => { const A = acak(benih), l = []; for (let i = 0; i < n; i++) l.push(mat((A() - 0.5) * 0.05, 0.008 + i * 0.0125, (A() - 0.5) * 0.05, (A() - 0.5) * 0.09, A() * 0.5 + (i % 4) * 1.5708, (A() - 0.5) * 0.09)); return larik(Besi.sengkang(sisi, sisi, dS, { seg: 8 }), b.sengkang, l); };
export async function perabot(b, sc, { semen = [-3.5, -3.3], bata = [3.1, -4.7], tumpuk = [0.4, -2.6], triplek = [-3.6, -1.4], kanan = false } = {}) {
  if (tumpuk) { const t = tumpukBesi(b, 4.6, 24, 4); t.position.set(tumpuk[0], 0, tumpuk[1]); t.rotation.y = tumpuk[2] ?? 0.06; sc.add(t); }
  const st = (L, benih, x, z, ry) => { const s = Lapangan.steger(b, { L, benih }); s.position.set(x, 0, z); s.rotation.y = ry; sc.add(s); }; st(10.6, 4, -5.3, -6.45, 0); st(9, 9, -6.45, 4.4, Math.PI / 2); if (kanan) st(9, 15, 5.75, 4.6, Math.PI / 2);
  if (bata) { const w = Lapangan.bataSetengah(b, { L: 3.2, H: 1.15 }); w.position.set(bata[0], 0, bata[1]); w.rotation.y = bata[2] ?? 0; sc.add(w); }
  if (semen) { const z = await Lapangan.alat('cement_bag', {}); for (const [x, y, zz, r] of [[0, 0, 0, 0.1], [0.05, 0.13, 0.03, 0.22], [-0.02, 0.26, -0.03, -0.05], [0.65, 0, -0.2, 1.3]]) { const q = z.clone(); q.position.set(semen[0] + x, y, semen[1] + zz); q.rotation.y = r; sc.add(q); } }
  if (triplek) { const tr = new THREE.Group(); for (let i = 0; i < 7; i++) tr.add(mesh(Besi.kotakTumpul(1.22, 0.012, 2.44, 0.001), b.triplek, (i % 3) * 0.012, 0.05 + i * 0.0125, (i % 2) * 0.015)); for (const z of [-0.9, 0, 0.9]) tr.add(mesh(Besi.kotakTumpul(1.2, 0.04, 0.06, 0.003), b.kaso, 0, 0.02, z)); tr.position.set(triplek[0], 0, triplek[1]); tr.rotation.y = 0.2; sc.add(tr); }
}

/** panel bekisting: triplek + rangka kaso */
export function bekisting(b, w, h) { const g = new THREE.Group(); g.add(mesh(Besi.kotakTumpul(w, h, 0.012, 0.001), b.triplek, 0, h / 2, -0.006)); for (const x of [-w / 2 + 0.025, 0, w / 2 - 0.025]) g.add(mesh(Besi.kotakTumpul(0.045, h, 0.055, 0.003), b.kaso, x, h / 2, -0.040)); for (let y = 0.22; y < h; y += 0.55) g.add(mesh(Besi.kotakTumpul(w + 0.22, 0.055, 0.045, 0.003), b.kaso, 0, y, -0.090)); return g; }
export const tahuPasang = (b, x, y, z, ry, selimut = 0.04) => { const g = new THREE.Group(), t = mesh(Besi.tahuBeton(selimut), b.tahu, 0, 0, selimut / 2); t.rotation.y = Math.PI; g.add(t); for (const s of [-1, 1]) g.add(mesh(Besi.sapu([V3(s * 0.006, 0.004, 0.012), V3(s * 0.007, 0.006, -0.002), V3(s * 0.005, 0.004, -0.012), V3(s * 0.002, -0.004, -0.016), V3(-s * 0.003, -0.008, -0.020)], 0.0006, { seg: 5 }), b.kawat)); g.position.set(x, y, z); g.rotation.y = ry; return g; };
