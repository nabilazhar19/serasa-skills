// Anti-tembus: batang besi & alat dianggap kapsul, tangan & badan dianggap awan titik. Jarak negatif = nembus.
import { THREE, V3 } from './inti.js';
/** kumpulan kapsul: [ax,ay,az, bx,by,bz, r] */
export class Kolider {
  constructor() { this.K = []; }
  kapsul(a, b, r, t = '') { const A = a.isVector3 ? a.toArray() : a, B = b.isVector3 ? b.toArray() : b; this.K.push({ a: A, d: [B[0] - A[0], B[1] - A[1], B[2] - A[2]], r, t }); const k = this.K[this.K.length - 1]; k.l2 = k.d[0] ** 2 + k.d[1] ** 2 + k.d[2] ** 2 || 1e-12; return this; }
  jalur(T, r, t = '') { for (let i = 1; i < T.length; i++) this.kapsul(T[i - 1], T[i], r, t); return this; }
  /** kotak pejal (panel, tahu beton, papan): pusat, ukuran, quaternion */
  kotak(p, u, q = null, t = '') { this.K.push({ kotak: 1, p: p.isVector3 ? p.toArray() : p, h: u.map((x) => x / 2), q: q ? q.clone().invert() : null, t }); return this; }
  gabung(o) { this.K.push(...o.K); return this; }
  /** ambil yang dekat saja supaya hitungannya ringan */
  dekat(p, R) { const o = new Kolider(); o.K = this.K.filter((k) => jarakSatu(p.x, p.y, p.z, k) < R); return o; }
  jarak(x, y, z) { let m = 1e9; for (const k of this.K) { const d = jarakSatu(x, y, z, k); if (d < m) m = d; } return m; }
  /** seperti kena(), tapi cuma benda di sekitar titik yang dihitung (kotak-kotak 9 cm). Di luar jangkauan = [1e9, null]. Dipakai cek nembus */
  dalam(x, y, z) { const u = 0.09; if (!this.G || this.G.n !== this.K.length) { const M = new Map(), masuk = (A, B, k) => { for (let i = Math.floor(A[0] / u); i <= Math.floor(B[0] / u); i++) for (let j = Math.floor(A[1] / u); j <= Math.floor(B[1] / u); j++) for (let l = Math.floor(A[2] / u); l <= Math.floor(B[2] / u); l++) { const q = ((i + 512) * 1024 + j + 512) * 1024 + l + 512, L = M.get(q); if (L) L.push(k); else M.set(q, [k]); } }; for (const k of this.K) { if (k.kotak) { const R = Math.hypot(...k.h); masuk(k.p.map((v) => v - R), k.p.map((v) => v + R), k); } else { const e = k.a.map((v, i) => v + k.d[i]); masuk(k.a.map((v, i) => Math.min(v, e[i]) - k.r), k.a.map((v, i) => Math.max(v, e[i]) + k.r), k); } } this.G = { n: this.K.length, M }; }
    let m = 1e9, w = null; const L = this.G.M.get(((Math.floor(x / u) + 512) * 1024 + Math.floor(y / u) + 512) * 1024 + Math.floor(z / u) + 512); if (L) for (const k of L) { const d = jarakSatu(x, y, z, k); if (d < m) { m = d; w = k; } } return [m, w]; }
  kena(x, y, z) { let m = 1e9, w = null; for (const k of this.K) { const d = jarakSatu(x, y, z, k); if (d < m) { m = d; w = k; } } return [m, w]; }
}
const vv = new THREE.Vector3();
function jarakSatu(x, y, z, k) {
  if (k.kotak) { vv.set(x - k.p[0], y - k.p[1], z - k.p[2]); if (k.q) vv.applyQuaternion(k.q); const a = Math.abs(vv.x) - k.h[0], b = Math.abs(vv.y) - k.h[1], c = Math.abs(vv.z) - k.h[2]; const m = Math.max(a, b, c); return m <= 0 ? m : Math.hypot(Math.max(a, 0), Math.max(b, 0), Math.max(c, 0)); }
  const { a, d, l2, r } = k, px = x - a[0], py = y - a[1], pz = z - a[2]; let t = (px * d[0] + py * d[1] + pz * d[2]) / l2; t = t < 0 ? 0 : t > 1 ? 1 : t; return Math.hypot(px - d[0] * t, py - d[1] * t, pz - d[2] * t) - r;
}
/** salinan kolider yang diputar mengelilingi poros lalu digeser */
export function salin(C, { q = null, poros = [0, 0, 0], geser = [0, 0, 0] } = {}) { const o = new Kolider(), O = V3(...poros), G = V3(...geser), f = (v) => { if (q) v.sub(O).applyQuaternion(q).add(O); return v.add(G); }; for (const k of C.K) { if (k.kotak) { const Q0 = k.q ? k.q.clone().invert() : new THREE.Quaternion(); o.kotak(f(V3(...k.p)), k.h.map((x) => x * 2), q ? q.clone().multiply(Q0) : Q0, k.t); } else o.kapsul(f(V3(...k.a)), f(V3(k.a[0] + k.d[0], k.a[1] + k.d[1], k.a[2] + k.d[2])), k.r, k.t); } return o; }
/** buang titik yang segaris supaya jumlah kapsulnya sedikit */
export const ringkas = (T, tol = 0.02) => { const o = [T[0]]; for (let i = 1; i < T.length - 1; i++) { const a = V3().subVectors(T[i], o[o.length - 1]).normalize(), b = V3().subVectors(T[i + 1], T[i]).normalize(); if (a.angleTo(b) > tol) o.push(T[i]); } o.push(T[T.length - 1]); return o; };
/** kolider rangka kolom yang dibuat Besi.rangkaKolom, mengikuti posisi & rotasi objeknya */
export function koliderRangka(rk, jalurSengkang, dari = -1e9, sampai = 1e9) {
  rk.updateMatrixWorld(true); const u = rk.userData, C = new Kolider(), W = rk.matrixWorld, f = (p) => p.clone().applyMatrix4(W); for (const [x, z] of u.posU) C.kapsul(f(V3(x, 0, z)), f(V3(x, u.tinggi, z)), u.dU * 0.53, 'utama');
  const T0 = ringkas(jalurSengkang(u.b, u.h, u.dS, { kait: 135, ekor: u.ekor ?? 6 })), M = new THREE.Matrix4(); u.posY.forEach((y, i) => { if (y < dari || y > sampai) return; u.sengkang.getMatrixAt(i, M); C.jalur(T0.map((p) => f(p.clone().applyMatrix4(M))), u.dS / 2, 'sengkang'); }); return C;
}
/** awan titik dari mesh diam (alat), dalam koordinat lokal objek */
export function awan(obj, langkah = 1) { obj.updateMatrixWorld(true); const inv = obj.matrixWorld.clone().invert(), P = []; obj.traverse((m) => { if (!m.isMesh) return; const p = m.geometry.attributes.position, X = inv.clone().multiply(m.matrixWorld); for (let i = 0; i < p.count; i += langkah) P.push(V3().fromBufferAttribute(p, i).applyMatrix4(X)); }); return P; }
/** gagang tang → rantai kapsul (lokal, +y = rahang) */
export function koliderTang(P) { const C = new Kolider(); for (const s of [-1, 1]) { let L = null; for (let y = -0.128; y <= -0.012; y += 0.0145) { const q = P.filter((p) => Math.abs(p.y - y) < 0.008 && p.x * s > 0.0008); if (q.length < 4) continue; const xs = q.map((p) => p.x), a = Math.min(...xs), b = Math.max(...xs), zz = Math.max(...q.map((p) => Math.abs(p.z))), n = [(a + b) / 2, y, 0, Math.min((b - a) / 2, 0.011, zz + 0.001)]; if (L) C.kapsul([L[0], L[1], 0], [n[0], n[1], 0], Math.max(L[3], n[3]) * 0.98, 'gagang'); L = n; } } return C; }
export const pindah = (C, q, p) => { const o = new Kolider(); for (const k of C.K) { const a = V3(...k.a).applyQuaternion(q).add(p), b = V3(k.a[0] + k.d[0], k.a[1] + k.d[1], k.a[2] + k.d[2]).applyQuaternion(q).add(p); o.kapsul(a, b, k.r, k.t); } return o; };
