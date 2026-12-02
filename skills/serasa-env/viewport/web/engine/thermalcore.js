// engine/thermalcore.js - model termal per ruang (ISO 13790 5R1C, langkah 1 jam) + ventilasi alami + konduksi 1D permukaan.
// Radiasi per ruang dihitung dari titik sampel yang sudah di-ray-trace (bayangan nyata), lalu diskalakan dengan DNI/DHI/GHI
// tiap jam EPW (8760 jam) memakai faktor bayangan bulan yang sama.
import { getScene } from "/engine/scene.js";
import { zones, sampleRooms, roomAt, levelOf, operable } from "/engine/zones.js";
import { consProps } from "/engine/common.js";

export const DEF = { int_w: 4.0, people: 2, ach_inf: 0.8, cd: 0.6, setpoint: 26, cop: 3.2, lpd: 5 };
const H_IS = 3.45, H_MS = 9.1, RHOC = 1200;   // W/m2K, W/m2K, J/m3K

// ---------------------------------------------------------------- koefisien per ruang
export async function roomModel(ctx, prog) {
  const sc = getScene(ctx); await sc.ready; await sc.climate();
  const ck = "rm"; if (sc.cache[ck]) return sc.cache[ck];
  const Z = await zones(ctx), sky = await sc.sky(prog), sr = sampleRooms(sc, Z), sm = sc.samples, lib = ctx.S.data.constructions;
  const dirs = []; for (let m = 0; m < 12; m++) { prog && prog(0.5 + m / 24); dirs.push(await sc.direct(String(m))); }
  const R = Z.rooms.map((r) => ({ r, Aop: 0, Hop: 0, Aw: 0, Hw: 0, Aroof: 0, Hroof: 0, Kdif: 0, Kgnd: 0, Kdir: Array.from({ length: 12 }, () => new Float64Array(24)),
    open: [], doorOpen: [], massK: 0, Ascreen: 0, glassSamples: [], opSamples: [] }));
  const st = ctx.S.data.settings || {};
  for (let i = 0; i < sm.n; i++) {
    const ri = sr[i]; if (ri < 0 || sky.svf[i] < 0.02) continue;
    const P = sc.props[sm.E[i]], e = P.e, A = sm.A[i], g = P.grp, c = P.cons; const RR = R[ri];
    const nz = sm.N[i * 3 + 2];
    if (nz <= 0.3) {   // sisi luar harus menghadap area luar (bukan ruang lain)
      const px = sm.P[i * 3] + sm.N[i * 3] * 0.3, py = sm.P[i * 3 + 1] + sm.N[i * 3 + 1] * 0.3;
      if (roomAt(Z, levelOf(Z, sm.P[i * 3 + 2]), px, py)) continue;
    }
    if (e.cls === "pintu" || e.cls === "kaca_pintu") RR.doorOpen.push({ A: A * 0.9, n: [sm.N[i * 3], sm.N[i * 3 + 1]], z: sm.P[i * 3 + 2], door: true });   // pintu luar (dibuka penuh ±90%)
    let k = 0;   // W/m2 per W/m2 radiasi (transfer surya ke ruang)
    if (g === "glass") {
      const shgc = c ? c.SHGC : 0.8, U = c ? c.U : 5.8; RR.Aw += A; RR.Hw += U * A; k = shgc * 0.92;
      RR.glassSamples.push(i);
      if (operable(e)) RR.open.push({ A: A * (e.operable === "nako" || e.cls === "kaca_nako" ? 0.75 : 0.45), n: [sm.N[i * 3], sm.N[i * 3 + 1]], z: sm.P[i * 3 + 2] });
    } else if (g === "opaque") {
      const U = c ? c.U : 2.5, a = c ? c.alpha : 0.6, roof = nz > 0.3;
      if (roof) { RR.Aroof += A; RR.Hroof += U * A; } else { RR.Aop += A; RR.Hop += U * A; }
      k = a * 0.04 * U; RR.massK += (c ? c.kappa : 100) * A; RR.opSamples.push(i);
      RR.skyLoss = (RR.skyLoss || 0) + 0.04 * U * A * 4.5 * 11 * (roof ? 1 : 0.5) * sky.svf[i];   // radiasi gelombang panjang ke langit (ISO 13790 11.4.6)
    } else if (g === "screen") {
      const por = e.porosity ?? 0.4; RR.Ascreen += A; RR.open.push({ A: A * por, n: [sm.N[i * 3], sm.N[i * 3 + 1]], z: sm.P[i * 3 + 2], screen: true });
      continue;
    } else continue;
    // koefisien radiasi: difus isotropik & tanah (tak bergantung waktu), langsung per bulan-jam (bayangan nyata)
    RR.Kdif += k * A * sky.svf[i]; RR.Kgnd += k * A * sky.gnd[i] * 0.5 * 0.2;
    for (let m = 0; m < 12; m++) {
      const d = dirs[m], K = RR.Kdir[m];
      for (let h = 0; h < 24; h++) { const T = d.T[i * 24 + h]; if (!T) continue; const s = d.suns.vec, c2 = s[h * 3] * sm.N[i * 3] + s[h * 3 + 1] * sm.N[i * 3 + 1] + s[h * 3 + 2] * sm.N[i * 3 + 2]; if (c2 > 0) K[h] += k * A * c2 * T; }
    }
  }
  // massa termal & ventilasi
  const floorK = consProps(lib, (st.constructions || {}).lantai_dak || lib.defaults.lantai_dak)?.kappa || 120;
  for (const RR of R) {
    const r = RR.r, Af = r.area, V = Af * r.height, per = 4 * Math.sqrt(Af);
    const wallK = consProps(lib, (st.constructions || {}).dinding || lib.defaults.dinding)?.kappa || 140;
    RR.Af = Af; RR.V = V;
    RR.Cm = (floorK * Af + 25 * Af + wallK * per * r.height * 0.5) * 1000;   // J/K (lantai + plafon ringan + separuh dinding keliling)
    RR.Am = Math.min(3.5 * Af, (RR.Cm * RR.Cm) / ((floorK * 1000) ** 2 * Af + (wallK * 1000) ** 2 * per * r.height * 0.5 + (25e3) ** 2 * Af));
    RR.At = 4.5 * Af;
    // pembukaan ke luar: kelompokkan per arah (untuk ventilasi silang)
    const byDir = {}; for (const o of RR.open) { const k = Math.round(((Math.atan2(o.n[1], o.n[0]) * 180 / Math.PI) + 360) % 360 / 45) % 8; byDir[k] = (byDir[k] || 0) + o.A; }
    RR.openDir = byDir; RR.Aopen = Object.values(byDir).reduce((a, b) => a + b, 0);
    RR.zOpen = RR.open.length ? [Math.min(...RR.open.map((o) => o.z)), Math.max(...RR.open.map((o) => o.z))] : [0, 0];
  }
  return (sc.cache[ck] = { R, Z });
}

// ventilasi alami (m3/s): angin (BS 5925 / CIBSE AM10, ventilasi silang & satu sisi) + stack. Arah angin dari EPW (derajat dari utara).
export function natVent(RR, ws10, wd, dT, north, opt = {}) {
  const cd = opt.cd ?? DEF.cd, H = 6;   // tinggi acuan bangunan (m)
  const v = ws10 * 0.35 * Math.pow(H / 10, 0.25);   // pinggiran kota padat (BS 5925: k=0.35, a=0.25)
  const dirs = Object.keys(RE(RR.openDir)); if (!RR.Aopen) return 0;
  // Cp sederhana: arah buka vs arah datang angin
  const windTo = ((north - wd) + 180) * Math.PI / 180;   // arah vektor angin bertiup (dunia)
  let Ain = 0, Aout = 0, cpIn = 0, cpOut = 0;
  for (const k of dirs) {
    const a = RR.openDir[k], ang = (+k) * 45 * Math.PI / 180, nx = Math.cos(ang), ny = Math.sin(ang);
    const c = -(nx * Math.cos(windTo) + ny * Math.sin(windTo));   // >0 = menghadap angin
    const cp = c > 0.35 ? 0.4 * c : c < -0.35 ? -0.25 : -0.35;
    if (cp > 0) { Ain += a; cpIn += cp * a; } else { Aout += a; cpOut += cp * a; }
  }
  let Qw;
  if (Ain > 0 && Aout > 0) { const dCp = cpIn / Ain - cpOut / Aout, Ae = 1 / Math.sqrt(1 / (Ain * Ain) + 1 / (Aout * Aout)); Qw = cd * Ae * v * Math.sqrt(Math.max(dCp, 0.05)); }
  else Qw = 0.025 * RR.Aopen * v;   // satu sisi (CIBSE)
  const dz = Math.max(0.3, RR.zOpen[1] - RR.zOpen[0]), Qs = cd * (RR.Aopen / 2) * Math.sqrt(2 * 9.81 * dz * Math.abs(dT) / 300);
  return Math.sqrt(Qw * Qw + Qs * Qs) * (opt.open ?? 1);
}
function RE(o) { return o || {}; }

// ---------------------------------------------------------------- simulasi 5R1C
// mode: "free" (tanpa AC) | "ac" (pendinginan ke setpoint pada jam pakai). vent: "open" | "night" | "closed"
export function simulate(RM, epw, RR, opt = {}) {
  const w = epw.w, n = w.T.length, north = opt.north ?? 90, Af = RR.Af;
  // dinding partisi ke ruang sebelah: luas dinding keliling (perkiraan) yang bukan selubung luar, separuhnya terkopel (U ≈ 1,2 W/m²K)
  const Hpart = 1.2 * 0.5 * Math.max(0, 4 * Math.sqrt(Af) * 2.4 - (RR.Aop + RR.Aw));
  const Hw = RR.Hw, Hop = RR.Hop + RR.Hroof + 0.5 * Af /*lantai/plafon antar ruang & tanah, efektif*/ + Hpart, Cm = RR.Cm, Am = RR.Am, At = RR.At;
  const Htris = H_IS * At, Htrms = H_MS * Am, Htrem = 1 / (1 / Math.max(Hop, 1e-3) - 1 / Htrms);
  const out = { op: new Float32Array(n), air: new Float32Array(n), s: new Float32Array(n), m: new Float32Array(n), q: new Float32Array(n), ach: new Float32Array(n) };
  const DM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]; const monthOf = new Uint8Array(n); { let h = 0; for (let m = 0; m < 12; m++) for (let k = 0; k < DM[m] * 24 && h < n; k++) monthOf[h++] = m; }
  let thm = w.T.slice(0, 24 * 7).reduce((a, b) => a + b, 0) / (24 * 7) + 1, thair = thm;
  const intW = opt.int_w ?? DEF.int_w, ppl = Math.min(opt.people ?? DEF.people, Af / 8) /* penghuni sebanding luas: 1 orang per 8 m², maks 2 */, sp = opt.setpoint ?? DEF.setpoint;
  const passes = opt.warmup ? 2 : 1;
  for (let pass = 0; pass < passes; pass++) for (let t = 0; t < n; t++) {
    const h = t % 24, m = monthOf[t], te = w.T[t];
    const occ = h >= 18 || h < 7, phiInt = Af * intW * (h >= 18 && h <= 22 ? 1.6 : occ ? 0.8 : 0.6) + (occ ? ppl * 75 : ppl * 0.3 * 75);
    const phiSol = RR.Kdir[m][h] * w.DNI[t] + RR.Kdif * w.DHI[t] + RR.Kgnd * w.GHI[t] - (RR.skyLoss || 0);
    // ventilasi
    let open = opt.vent === "closed" ? 0 : opt.vent === "night" ? (h >= 19 || h < 7 ? 1 : 0.1) : (thair > te ? 1 : 0.3);
    const acOn = opt.mode === "ac" && (opt.acHours ? opt.acHours(h) : (h >= 19 || h < 7));
    if (acOn) open = 0;   // ruang ber-AC ditutup saat AC jalan
    const Qnv = natVent(RR, w.WS[t], w.WD[t], thair - te, north, { open }) ;
    const Hve = RHOC * (Qnv + (opt.ach_inf ?? DEF.ach_inf) * RR.V / 3600);
    const H1 = 1 / (1 / Hve + 1 / Htris), H2 = H1 + Hw, H3 = 1 / (1 / H2 + 1 / Htrms);
    const phiIa = 0.5 * phiInt, phiSt = (1 - Am / At - Hw / (H_MS * At)) * (0.5 * phiInt + phiSol), phiM = (Am / At) * (0.5 * phiInt + phiSol);
    const step = (phiHC) => {
      const phiMtot = phiM + Htrem * te + H3 * (phiSt + Hw * te + H1 * ((phiIa + phiHC) / Hve + te)) / H2;
      const tmT = (thm * (Cm / 3600 - 0.5 * (H3 + Htrem)) + phiMtot) / (Cm / 3600 + 0.5 * (H3 + Htrem));
      const tm = (tmT + thm) / 2;
      const ts = (Htrms * tm + phiSt + Hw * te + H1 * (te + (phiIa + phiHC) / Hve)) / (Htrms + Hw + H1);
      const ta = (Htris * ts + Hve * te + phiIa + phiHC) / (Htris + Hve);
      return { tmT, tm, ts, ta };
    };
    let r = step(0), q = 0;
    if (acOn && r.ta > sp) {
      const r10 = step(-10 * Af), slope = (r10.ta - r.ta) / (-10 * Af); q = (sp - r.ta) / slope; r = step(q);
    }
    thm = r.tmT; thair = r.ta;
    if (pass === passes - 1) { out.air[t] = r.ta; out.s[t] = r.ts; out.m[t] = r.tm; out.op[t] = 0.3 * r.ta + 0.7 * r.ts; out.q[t] = -q; out.ach[t] = Qnv * 3600 / RR.V; }
  }
  return out;
}

// konduksi 1D transien (beda hingga eksplisit) untuk satu konstruksi: kembalikan suhu permukaan luar & dalam per jam
export function wallFD(cons, Isol, Te, Ti, svf, hrs = 24, days = 4) {
  const layers = (cons.layers || []).map(([m, d]) => ({ m, d })), lib = cons._lib;
  const nodes = [], R = [], C = [];
  for (const l of layers) {
    const mt = lib.materials[l.m] || {};
    if (mt.R != null) { R.push(mt.R); C.push(0); continue; }
    const n = Math.max(1, Math.min(4, Math.round(l.d / 0.03)));
    for (let k = 0; k < n; k++) { R.push(l.d / n / mt.k); C.push(mt.rho * mt.c * l.d / n); }
  }
  const N = R.length + 1, T = new Float64Array(N).fill(Te[0] + 2), cap = new Float64Array(N);
  for (let i = 0; i < R.length; i++) { cap[i] += C[i] / 2; cap[i + 1] += C[i] / 2; }
  for (let i = 0; i < N; i++) cap[i] = Math.max(cap[i], 2000);
  const a = cons.alpha ?? 0.6, eps = 0.9, sig = 5.67e-8, hi = 7.7;
  let dt = 60; const minR = Math.min(...R.filter((x) => x > 0)), maxCap = 0; for (let i = 0; i < N; i++) dt = Math.min(dt, 0.4 * cap[i] * minR);
  const sub = Math.ceil(3600 / dt); dt = 3600 / sub;
  const so = new Float32Array(hrs), si = new Float32Array(hrs);
  for (let d = 0; d < days; d++) for (let h = 0; h < hrs; h++) {
    const te = Te[h], ti = Ti[h], I = Isol[h], ws = 2.5, ho = 5.7 + 3.8 * ws;
    const tsky = te - 11 * svf;   // langit lebih dingin
    for (let s = 0; s < sub; s++) {
      const q = new Float64Array(N);
      // luar: konveksi + radiasi surya + gelombang panjang
      const hr = 4 * eps * sig * Math.pow((T[0] + tsky) / 2 + 273.15, 3);
      q[0] += ho * (te - T[0]) + a * I + hr * svf * (tsky - T[0]);
      for (let i = 0; i < R.length; i++) { const f = (T[i] - T[i + 1]) / Math.max(R[i], 1e-4); q[i] -= f; q[i + 1] += f; }
      q[N - 1] += hi * (ti - T[N - 1]);
      for (let i = 0; i < N; i++) T[i] += dt * q[i] / cap[i];
    }
    if (d === days - 1) { so[h] = T[0]; si[h] = T[N - 1]; }
  }
  return { so, si };
}

// ruang dengan pintu luar ikut terbuka (skenario angin "semua jendela & pintu terbuka")
export function withDoors(RR) {
  const open = RR.open.concat(RR.doorOpen || []), byDir = {};
  for (const o of open) { const k = Math.round(((Math.atan2(o.n[1], o.n[0]) * 180 / Math.PI) + 360) % 360 / 45) % 8; byDir[k] = (byDir[k] || 0) + o.A; }
  return { ...RR, open, openDir: byDir, Aopen: Object.values(byDir).reduce((a, b) => a + b, 0), zOpen: open.length ? [Math.min(...open.map((o) => o.z)), Math.max(...open.map((o) => o.z))] : [0, 0] };
}
