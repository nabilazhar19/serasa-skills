// Studio: pemakai mesin. Memuat adegan proyek, memotret gambar gaya, dan merender film. Dipakai dashboard & halaman uji.
import { THREE, V3, campur, halus5, halus, goyang } from './inti.js';
import { Perender } from './render.js';
import { langit } from './aset.js';
import { Layar, huruf } from './layar.js';
import { rekam } from './rekam.js';
import { awan } from './tabrak.js';
const T3 = (a, b, u) => a.map((x, i) => campur(x, b[i], u));
export const MUTU = { draf: { nama: 'Draf cepat', w: 540, h: 960, n: 10, iris: 2 }, preview: { nama: 'Preview', w: 720, h: 1280, n: 20, iris: 3 }, final: { nama: 'Final', w: 1080, h: 1920, n: 32, iris: 5 }, ultra: { nama: 'Ultra', w: 1080, h: 1920, n: 64, iris: 6 } };
export class Studio {
  constructor(kanvas = document.createElement('canvas'), w = 1080, h = 1920) { this.kanvas = kanvas; this.R = new Perender(kanvas, w, h); this.L = new Layar(w, h); this.A = {}; }
  ukuran(w, h) { this.R.ukuran(w, h); if (this.L.w !== w || this.L.h !== h) this.L.ukuran(w, h); }
  async adegan(n) { if (!this.A[n]) this.A[n] = await globalThis.SVS.adegan[n](this.R); return this.A[n]; }
  /** gambar satu keadaan. f = gaya (kamera, matahari, dst), t = waktu adegan, tl = waktu lokal shot untuk tulisan */
  async gambar(f, { t = f.t || 0, tl = 99, lama = 99, n = 32, iris = 1, fps = 30, tulis = true, benih = 0 } = {}) {
    const a = await this.adegan(f.adegan), lg = await langit(), k = f.kam, R = this.R; await huruf(); a.aktif?.(); a.perbarui?.(t, f);
    const c = (this.cam ??= new THREE.PerspectiveCamera()); c.fov = k.fov; c.aspect = R.w / R.h; c.near = 0.03; c.far = 1200; c.position.set(...k.dari); c.up.set(0, 1, 0); c.lookAt(...k.ke); if (k.miring) c.rotateZ((k.miring * Math.PI) / 180); c.updateProjectionMatrix(); c.updateMatrixWorld(); const fk = V3(...f.fokus).sub(c.position).dot(c.getWorldDirection(V3()));
    R.gambar({ scene: a.sc, cam: c, langit: lg, latar: a.lt, sampel: n, irisan: iris, rana: 0.5, perbarui: iris > 1 ? (d) => a.perbarui?.(t + d / fps, f) : null, matahari: f.matahari, langitKuat: f.langitKuat ?? 1.15, bayang: { pusat: V3(...f.bayang.pusat), jangkau: f.bayang.jangkau }, fokus: fk, bukaan: f.bukaan, eksposur: f.eksposur ?? 0.95, benih, ...(typeof f.nada === 'function' ? f.nada(tl) : f.nada) });
    this.L.mulai(this.kanvas, c); if (tulis) f.layar?.(this.L, a, tl, lama); return this.L.k;
  }
  /** film: {fps, shot:[{gaya, lama, mulai, kamera:[dari,ke] }]} → frame pada waktu t */
  lama(film) { return film.shot.reduce((s, x) => s + x.lama, 0); }
  shot(film, t) { let i = 0, s = 0; while (i < film.shot.length - 1 && t >= s + film.shot[i].lama - 1e-6) s += film.shot[i++].lama; return { i, h: film.shot[i], tl: t - s, awal: s }; }
  /** kamera satu shot pada detik lokal tl. kam: [awal, akhir] atau [[detik, {dari,ke,fov}], ...] */
  kamera(h, tl, t) {
    let k; if (Array.isArray(h.kam[0])) { const K = h.kam; let i = 0; while (i < K.length - 2 && tl > K[i + 1][0]) i++; const [a, A] = K[i], [b, B, e] = K[i + 1], u = (e || halus)(Math.min(1, Math.max(0, (tl - a) / (b - a)))); k = { dari: T3(A.dari, B.dari, u), ke: T3(A.ke, B.ke, u), fov: campur(A.fov, B.fov, u) }; }
    else { const [p, q] = h.kam, x = Math.min(1, tl / h.lama), u = (h.ease || ((v) => campur(v, halus(v), 0.35)))(x); k = { dari: T3(p.dari, q.dari, u), ke: T3(p.ke, q.ke, u), fov: campur(p.fov, q.fov, u) }; }
    const g = typeof h.tangan === 'function' ? h.tangan(tl) : h.tangan ?? 1; if (g) { const d = Math.hypot(...k.dari.map((x, i) => x - k.ke[i])), w = (s) => goyang(t * 0.62, s) * 0.62 + goyang(t * 1.7, s + 9) * 0.22; k.ke = k.ke.map((x, i) => x + w(i + 1) * d * 0.0040 * g); k.dari = k.dari.map((x, i) => x + w(i + 21) * d * 0.0022 * g); k.miring = w(41) * 0.16 * g; }
    return k;
  }
  async frame(film, t, o = {}) { const { h, tl } = this.shot(film, t), g = globalThis.SVS.gaya[h.gaya], f = { ...g, ...h.f, tl, shot: h }; if (h.kam) f.kam = this.kamera(h, tl, t); if (h.fokus) { const u = halus5(Math.min(1, tl / h.lama)); f.fokus = Array.isArray(h.fokus[0]) ? T3(h.fokus[0], h.fokus[1], u) : h.fokus; } if (h.layar) f.layar = h.layar; return this.gambar(f, { t: (h.mulai ?? g.t ?? 0) + tl * (h.laju ?? 1), tl, lama: h.lama, fps: film.fps, benih: Math.round(t * film.fps), ...o, ...(o.iris > 1 && h.kabur ? { iris: Math.min(o.n || 32, Math.round(o.iris * h.kabur)) } : {}) }); }
  async render(film, mutu, o = {}) { const m = typeof mutu === 'string' ? MUTU[mutu] : mutu, fps = film.fps || 30, dari = o.dari || 0, sampai = o.sampai ?? this.lama(film); this.ukuran(m.w, m.h); for (const h of film.shot) await this.adegan(globalThis.SVS.gaya[h.gaya].adegan); return rekam({ kanvas: this.L.k, fps, jumlah: Math.round((sampai - dari) * fps), mbps: m.w >= 1080 ? 28 : m.w >= 720 ? 14 : 8, gambar: (i, t) => this.frame(film, dari + t, { n: m.n, iris: m.iris }), audio: o.audio, maju: o.maju, batal: o.batal, berkas: o.berkas }); }
  /** cek semua orang di adegan terhadap koliderya */
  cek(aktif = null) { const o = []; for (const [n, a] of Object.entries(this.A)) if (!aktif || n === aktif) for (const k of Object.keys(a)) if (a[k]?.cekTembus && a[k].akar.visible && (a.kolider || a.C)) { const Kd = a.kolider ? a.kolider() : a.C, m = a[k].gagal ? [...a[k].gagal] : []; o.push(...a[k].cekTembus(Kd).map((x) => ({ adegan: n, ...x })), ...m.map((x) => ({ adegan: n, siapa: k, macet: x }))); } for (const [n, a] of Object.entries(this.A)) if (!aktif || n === aktif) for (const k of Object.keys(a)) if (a[k]?.cekPose && a[k].akar.visible) o.push(...a[k].cekPose().map((x) => ({ adegan: n, ...x }))); for (const [n, a] of Object.entries(this.A)) if (!aktif || n === aktif) for (const q of a.alat || []) { if (!q.obj.visible || q.obj.parent?.visible === false) continue; const Kd = q.kolider ? q.kolider() : a.kolider ? a.kolider() : a.C; q.titik ??= awan(q.obj, 3).filter(q.saring || (() => true)); q.obj.updateMatrixWorld(true); let m = 0, w = null; const v = V3(); for (const p of q.titik) { v.copy(p).applyMatrix4(q.obj.matrixWorld); const [d, k] = Kd.dalam(v.x, v.y, v.z); if (d < m) { m = d; w = k; } } if (m < -0.001) o.push({ adegan: n, alat: q.nama, dalam_mm: +(-m * 1000).toFixed(1), kena: w.t }); } return o; }
}
