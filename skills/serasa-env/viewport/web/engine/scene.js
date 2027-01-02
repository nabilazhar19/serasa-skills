// engine/scene.js - data bersama semua tab analisis: segitiga + elemen -> worker (BVH), titik sampel permukaan,
// data iklim EPW (hari rata-rata bulanan & hari desain), posisi matahari, radiasi per sampel (cache).
import * as THREE from "three";
import { consProps, sunPos, compassVec, surfAz, compassName, doyOf, D2R } from "/engine/common.js";

let SC = null;   // satu scene per model/setelan
export function getScene(ctx) {
  const { S, viewer } = ctx;
  const key = S.modelRev + "|" + JSON.stringify([{ ...S.data.settings, room_names: null, title: null }, S.data.overrides]);   // ganti nama ruang tidak membangun ulang scene
  if (SC && SC.key === key) return SC;
  if (SC) SC.worker.terminate();
  SC = new Scene(ctx, key); return SC;
}

class Scene {
  constructor(ctx, key) {
    this.ctx = ctx; this.key = key; this.S = ctx.S; this.viewer = ctx.viewer;
    this.worker = new Worker("/engine/worker.js"); this.seq = 0; this.wait = new Map();
    this.worker.onmessage = (e) => { const m = e.data, w = this.wait.get(m.id); if (!w) return; if (m.progress != null) { w.prog && w.prog(m.progress); return; } this.wait.delete(m.id); m.error ? w.rej(new Error(m.error)) : w.res(m); };
    this.cache = {};
    this.ready = this.init();
  }
  call(msg, transfer = [], prog) { const id = ++this.seq; return new Promise((res, rej) => { this.wait.set(id, { res, rej, prog }); this.worker.postMessage({ ...msg, id }, transfer); }); }
  get st() { return this.S.data.settings || {}; }
  get north() { return this.st.north ?? 90; }

  async init() {
    const { S, viewer } = this; const lib = S.data.constructions;
    // elemen -> indeks, transmisi (surya, tampak)
    this.els = S.data.elements.slice(); this.elIndex = new Map(this.els.map((e, i) => [e.eid, i]));
    const trans = new Float32Array(this.els.length * 2);
    this.props = this.els.map((e, i) => {
      const grp = this.ctx.CLASSES[e.cls]?.grp, id = this.ctx.consOf(e), orient = e.cls.startsWith("atap") ? "roof" : e.cls === "lantai_dak" ? "floor" : "wall";
      const p = consProps(lib, id, orient) || null;
      if (grp === "glass" && p) { trans[i * 2] = p.SHGC; trans[i * 2 + 1] = p.VLT; }
      return { grp, cons: p, e };
    });
    // segitiga dunia dari viewer
    let n = 0; for (const p of viewer.parts) n += p.mesh.geometry.attributes.position.count / 3;
    const tri = new Float32Array(n * 9), el = new Int32Array(n); let o = 0;
    this.partRange = new Map();
    for (const p of viewer.parts) {
      const a = p.mesh.geometry.attributes.position.array, k = a.length / 9, ei = this.elIndex.get(String(p.obj.pid)) ?? -1;
      tri.set(a, o * 9); el.fill(ei, o, o + k); this.partRange.set(p, [o, k, ei]); o += k;
    }
    this.nTri = n; this.triEl = el;
    const r = await this.call({ op: "scene", tri, el, trans }, []);
    this.bvh = r;
    this.samples = this.makeSamples();
    return this;
  }

  // ------------------------------------------------------------ titik sampel permukaan
  // per elemen per arah normal (dibulatkan): sampel tersebar menurut luas; segitiga kecil tanpa sampel memakai rata-rata ember
  makeSamples(maxN = 26000) {
    const { viewer } = this; let area = 0;
    const tris = [];
    for (const p of viewer.parts) {
      const [o0, k, ei] = this.partRange.get(p); if (ei < 0) continue;
      const a = p.mesh.geometry.attributes.position.array;
      for (let t = 0; t < k; t++) {
        const j = t * 9, ux = a[j + 3] - a[j], uy = a[j + 4] - a[j + 1], uz = a[j + 5] - a[j + 2], vx = a[j + 6] - a[j], vy = a[j + 7] - a[j + 1], vz = a[j + 8] - a[j + 2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz); if (l < 1e-9) continue;
        nx /= l; ny /= l; nz /= l; const A = l / 2; area += A;
        const bk = ei * 1000 + (Math.round(nx * 3) + 3) * 49 + (Math.round(ny * 3) + 3) * 7 + (Math.round(nz * 3) + 3);
        tris.push({ p, t, g: o0 + t, ei, A, n: [nx, ny, nz], bk });
      }
    }
    const cell = Math.max(0.08, area / maxN);
    const P = [], N = [], E = [], triS = new Int32Array(this.nTri).fill(-1), bucketOf = new Int32Array(this.nTri).fill(-1), bks = new Map();
    let rnd = 12345; const rand = () => ((rnd = (rnd * 16807) % 2147483647) / 2147483647);
    for (const T of tris) {
      if (!bks.has(T.bk)) bks.set(T.bk, bks.size); bucketOf[T.g] = bks.get(T.bk);
      const want = T.A / cell; let m = Math.floor(want); if (rand() < want - m) m++;
      if (!m) continue; m = Math.min(m, 64);
      const a = T.p.mesh.geometry.attributes.position.array, j = T.t * 9;
      triS[T.g] = P.length / 3;
      for (let s = 0; s < m; s++) {
        let r1 = rand(), r2 = rand(); if (r1 + r2 > 1) { r1 = 1 - r1; r2 = 1 - r2; }
        for (let q = 0; q < 3; q++) P.push(a[j + q] + r1 * (a[j + 3 + q] - a[j + q]) + r2 * (a[j + 6 + q] - a[j + q]));
        N.push(...T.n); E.push(T.ei);
      }
      T.s0 = triS[T.g]; T.ns = m;
    }
    const ns = P.length / 3, sA = new Float32Array(ns), sB = new Int32Array(ns);
    for (const T of tris) if (T.ns) for (let s = 0; s < T.ns; s++) { sA[T.s0 + s] = T.A / T.ns; sB[T.s0 + s] = bks.get(T.bk); }
    const triNs = new Int32Array(this.nTri); for (const T of tris) triNs[T.g] = T.ns || 0;
    return { P: new Float32Array(P), N: new Float32Array(N), E: new Int32Array(E), A: sA, B: sB, n: ns, triS, triNs, bucketOf, nb: bks.size, cell, area };
  }

  // nilai per sampel -> warna per verteks tiap part (segitiga tanpa sampel = rata-rata ember arah normal elemennya)
  toColors(vals, colorFn, filterEl) {
    const s = this.samples, bsum = new Float64Array(s.nb), bw = new Float64Array(s.nb);
    for (let i = 0; i < s.n; i++) { const v = vals[i]; if (v == null || !isFinite(v)) continue; bsum[s.B[i]] += v * s.A[i]; bw[s.B[i]] += s.A[i]; }
    const res = new Map();
    for (const p of this.viewer.parts) {
      const [o0, k, ei] = this.partRange.get(p); if (ei < 0 || (filterEl && !filterEl(ei))) continue;
      const out = new Float32Array(k * 9); let any = false;
      for (let t = 0; t < k; t++) {
        const g = o0 + t, s0 = s.triS[g], m = s.triNs[g]; let v;
        if (s0 >= 0 && m) { let a = 0; for (let q = 0; q < m; q++) a += vals[s0 + q]; v = a / m; }
        else { const b = s.bucketOf[g]; v = b >= 0 && bw[b] ? bsum[b] / bw[b] : null; }
        if (v == null || !isFinite(v)) { for (let q = 0; q < 9; q++) out[t * 9 + q] = 0.86; continue; }   // bidang tanpa nilai (sisi dalam/bawah) = abu netral
        const c = colorFn(v); for (let q = 0; q < 3; q++) out.set(c, t * 9 + q * 3); any = true;
      }
      if (any) res.set(p, out);
    }
    return res;
  }

  // ------------------------------------------------------------ iklim
  async climate() {
    if (this.cache.epw) return this.cache.epw;
    const f = this.st.epw; if (!f) throw new Error("EPW belum dipilih (Lokasi & iklim)");
    const w = await fetch("/api/epw?file=" + encodeURIComponent(f)).then((r) => r.json());
    if (w.error) throw new Error(w.error);
    // koreksi elevasi (lapse rate 6,5 K/km): stasiun EPW vs site
    const eS = this.st.epw_elev, eP = this.st.elev;
    if (eS != null && eP != null && eS !== "" && eP !== "" && Math.abs(eS - eP) > 1) { const dT = (eS - eP) * 0.0065; w.T = w.T.map((t) => t + dT); this.lapse = dT; }
    // hari rata-rata bulanan (per jam) + hari desain panas (rata-rata 7 hari terpanas berurutan -> profil terpanas)
    const DM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], keys = ["T", "RH", "GHI", "DNI", "DHI", "WS", "WD", "IR"];
    const months = []; let h0 = 0;
    for (let m = 0; m < 12; m++) {
      const day = {}; for (const k of keys) day[k] = new Array(24).fill(0);
      for (let d = 0; d < DM[m]; d++) for (let h = 0; h < 24; h++) { const i = h0 + d * 24 + h; for (const k of keys) day[k][h] += w[k][i] / DM[m]; }
      day.doy = doyOf(m + 1, 15); day.label = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"][m]; day.n = DM[m];
      months.push(day); h0 += DM[m] * 24;
    }
    // hari desain: hari dengan suhu maksimum + radiasi tertinggi (persentil atas) -> pakai hari aktual EPW
    let best = 0, bi = 0;
    for (let d = 0; d < 365; d++) { let tm = -99, gs = 0; for (let h = 0; h < 24; h++) { tm = Math.max(tm, w.T[d * 24 + h]); gs += w.GHI[d * 24 + h]; } const sc = tm + gs / 2000; if (sc > best) { best = sc; bi = d; } }
    const design = {}; for (const k of keys) design[k] = w[k].slice(bi * 24, bi * 24 + 24);
    let m = 0, dd = bi; while (dd >= DM[m]) { dd -= DM[m]; m++; }
    design.doy = bi + 1; design.label = `Hari desain panas (${dd + 1} ${months[m].label})`; design.n = 1;
    this.cache.epw = { w, months, design, hottest: months.reduce((a, d, i) => (Math.max(...d.T) > Math.max(...months[a].T) ? i : a), 0) };
    return this.cache.epw;
  }
  day(key) { const c = this.cache.epw; return key === "design" ? c.design : c.months[+key]; }

  // vektor matahari per jam (pertengahan jam) untuk satu hari
  suns(doy) {
    const st = this.st, out = new Float32Array(24 * 3), pos = [];
    for (let h = 0; h < 24; h++) {
      const s = sunPos(st.lat ?? -6.2, st.lon ?? 106.8, st.tz ?? 7, doy, h + 0.5); pos.push(s);
      if (s.alt <= 0.5) continue; const v = compassVec(s.az, s.alt, this.north); out.set([v.x, v.y, v.z], h * 3);
    }
    return { vec: out, pos };
  }

  // transmisi surya langsung tiap sampel × jam untuk satu hari (cache)
  async direct(key, prog) {
    const ck = "dir" + key; if (this.cache[ck]) return this.cache[ck];
    await this.ready; await this.climate(); const d = this.day(key), s = this.suns(d.doy), sm = this.samples;
    const r = await this.call({ op: "sun", P: sm.P, N: sm.N, suns: s.vec, selfEl: sm.E }, [], prog);
    return (this.cache[ck] = { T: r.out, suns: s });
  }
  async sky(prog) {
    if (this.cache.sky) return this.cache.sky;
    await this.ready; const sm = this.samples;
    const r = await this.call({ op: "sky", P: sm.P, N: sm.N, rays: 100, ch: 0, selfEl: sm.E }, [], prog);
    return (this.cache.sky = r);
  }
  // radiasi datang (W/m2) per sampel per jam untuk satu hari: langsung + difus isotropik × SVF + pantulan tanah
  async irradiance(key, prog) {
    const ck = "irr" + key; if (this.cache[ck]) return this.cache[ck];
    const sky = await this.sky(prog), dir = await this.direct(key, prog), d = this.day(key), sm = this.samples, n = sm.n, rho = 0.2;
    const I = new Float32Array(n * 24), Idir = new Float32Array(n * 24);
    for (let h = 0; h < 24; h++) {
      const sx = dir.suns.vec[h * 3], sy = dir.suns.vec[h * 3 + 1], sz = dir.suns.vec[h * 3 + 2], DNI = d.DNI[h], DHI = d.DHI[h], GHI = d.GHI[h];
      for (let i = 0; i < n; i++) {
        const c = sx * sm.N[i * 3] + sy * sm.N[i * 3 + 1] + sz * sm.N[i * 3 + 2];
        const ib = c > 0 && sz > 0 ? DNI * c * dir.T[i * 24 + h] : 0;
        Idir[i * 24 + h] = ib; I[i * 24 + h] = ib + DHI * sky.svf[i] + GHI * rho * sky.gnd[i] * 0.5;
      }
    }
    return (this.cache[ck] = { I, Idir, d });
  }

  // info orientasi sampel
  orient(i) { const sm = this.samples, n = new THREE.Vector3(sm.N[i * 3], sm.N[i * 3 + 1], sm.N[i * 3 + 2]); const o = surfAz(n, this.north); return { ...o, name: o.tilt < 30 ? "Atap/horizontal" : o.tilt > 150 ? "Bawah" : compassName(o.az) }; }
}
export { compassName };
