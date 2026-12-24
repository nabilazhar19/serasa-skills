// engine/common.js - fungsi bersama mesin analisis serasa-env (tanpa dependensi selain three).
import * as THREE from "three";

export const D2R = Math.PI / 180;

// ---------------------------------------------------------------- konstruksi
// U (W/m2K) menurut ISO 6946: 1 / (Rsi + sum(d/k | R) + Rse)
export function consProps(lib, id, orient = "wall") {
  if (!id) return null;
  if (lib.glazing && lib.glazing[id]) return { kind: "glass", id, ...lib.glazing[id] };
  if (lib.screens && lib.screens[id]) return { kind: "screen", id, ...lib.screens[id] };
  const c = lib.opaque && lib.opaque[id]; if (!c) return null;
  const f = lib.film || { Rsi_wall: 0.13, Rsi_up: 0.10, Rsi_down: 0.17, Rse: 0.04 };
  const rsi = orient === "roof" ? f.Rsi_up : orient === "floor" ? f.Rsi_down : f.Rsi_wall;
  let R = rsi + f.Rse, mass = 0, kappa = 0, depth = 0, insul = false;
  // kapasitas efektif sisi dalam (ISO 13786 sederhana): lapisan dari dalam sampai 100 mm atau sampai insulasi pertama
  const L = c.layers.map(([m, d]) => ({ ...(lib.materials[m] || {}), m, d }));
  for (const l of L) { R += l.R != null ? l.R : l.d / l.k; mass += (l.rho || 0) * (l.d || 0); }
  for (let i = L.length - 1; i >= 0; i--) {
    const l = L[i]; if (l.R != null || (l.k != null && l.k < 0.06)) { insul = true; break; }
    const take = Math.min(l.d, Math.max(0, 0.1 - depth)); kappa += (l.rho || 0) * (l.c || 0) * take; depth += take; if (depth >= 0.1) break;
  }
  return { kind: "opaque", id, ...c, U: 1 / R, R, mass, kappa: kappa / 1000 /* kJ/m2K */, outsideMass: mass, insulated: insul };
}

// ---------------------------------------------------------------- posisi matahari (NOAA)
// lat, lon (deg), tz (jam), doy (1..365), hour lokal (0..24, desimal). Hasil: altitude, azimuth (deg, dari utara searah jarum jam)
export function sunPos(lat, lon, tz, doy, hour) {
  const g = (2 * Math.PI / 365) * (doy - 1 + (hour - 12) / 24);
  const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const tst = hour * 60 + eqt + 4 * lon - 60 * tz;
  const ha = (tst / 4 - 180) * D2R, la = lat * D2R;
  const cz = Math.sin(la) * Math.sin(decl) + Math.cos(la) * Math.cos(decl) * Math.cos(ha);
  const zen = Math.acos(Math.max(-1, Math.min(1, cz)));
  let az = Math.acos(Math.max(-1, Math.min(1, (Math.sin(la) * Math.cos(zen) - Math.sin(decl)) / (Math.cos(la) * Math.sin(zen) || 1e-9)))) / D2R;
  az = ha > 0 ? (az + 180) % 360 : (540 - az) % 360;
  return { alt: 90 - zen / D2R, az, decl: decl / D2R, eqt };
}
export const doyOf = (m, d) => [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][m - 1] + d;

// arah kompas (az dari utara, cw) -> vektor dunia viewport (m), north = sudut arah utara diukur CCW dari +X (90 = +Y)
export function compassVec(az, alt, north) {
  const a = (north - az) * D2R, c = Math.cos(alt * D2R);
  return new THREE.Vector3(Math.cos(a) * c, Math.sin(a) * c, Math.sin(alt * D2R));
}
// normal permukaan (dunia) -> azimut kompas permukaan (deg) & kemiringan (deg dari horizontal)
export function surfAz(n, north) {
  const az = ((north - Math.atan2(n.y, n.x) / D2R) % 360 + 360) % 360;
  const tilt = Math.acos(Math.max(-1, Math.min(1, n.z))) / D2R;
  return { az, tilt };
}
export const compassName = (az) => ["Utara", "Timur Laut", "Timur", "Tenggara", "Selatan", "Barat Daya", "Barat", "Barat Laut"][Math.round(az / 45) % 8];

// ---------------------------------------------------------------- warna skala
const STOPS = {
  heat: [[0, [49, 54, 149]], [0.25, [116, 173, 209]], [0.5, [255, 255, 191]], [0.75, [244, 109, 67]], [1, [165, 0, 38]]],
  sun: [[0, [40, 44, 78]], [0.35, [126, 63, 140]], [0.65, [236, 112, 59]], [1, [252, 236, 120]]],
  light: [[0, [24, 24, 40]], [0.3, [70, 60, 140]], [0.6, [64, 170, 160]], [0.85, [200, 225, 90]], [1, [255, 250, 200]]],
  wind: [[0, [30, 60, 140]], [0.4, [60, 170, 200]], [0.7, [240, 220, 90]], [1, [220, 60, 40]]],
  surf: [[0, [26, 26, 255]], [0.3, [122, 31, 162]], [0.6, [232, 17, 45]], [0.8, [255, 140, 0]], [1, [255, 245, 0]]],   // gaya laporan bioklimatik (25–40 °C)
  comfort: [[0, [24, 118, 232]], [0.3, [120, 175, 240]], [0.5, [244, 246, 250]], [0.72, [246, 160, 160]], [1, [226, 18, 28]]],   // biru–putih–merah (operative)
};
export function cmap(name, t) {
  const s = STOPS[name] || STOPS.heat; t = Math.max(0, Math.min(1, isFinite(t) ? t : 0));
  for (let i = 1; i < s.length; i++) if (t <= s[i][0]) { const [a, ca] = s[i - 1], [b, cb] = s[i], k = (t - a) / (b - a || 1); return ca.map((x, j) => (x + (cb[j] - x) * k) / 255); }
  return s[s.length - 1][1].map((x) => x / 255);
}
export function legendCss(name) { const s = STOPS[name] || STOPS.heat; return `linear-gradient(90deg, ${s.map(([t, c]) => `rgb(${c.join(",")}) ${t * 100}%`).join(",")})`; }

// ---------------------------------------------------------------- data per segitiga dari viewer
// kumpulkan segitiga semua part -> {pos(Float32 m), part ref, offset}; dipakai raycast & heatmap
export function triCentroids(part) {
  const a = part.mesh.geometry.attributes.position.array, n = a.length / 9, C = new Float32Array(n * 3), N = new Float32Array(n * 3), A = new Float32Array(n);
  const u = new THREE.Vector3(), v = new THREE.Vector3(), w = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    const j = i * 9;
    C[i * 3] = (a[j] + a[j + 3] + a[j + 6]) / 3; C[i * 3 + 1] = (a[j + 1] + a[j + 4] + a[j + 7]) / 3; C[i * 3 + 2] = (a[j + 2] + a[j + 5] + a[j + 8]) / 3;
    u.set(a[j + 3] - a[j], a[j + 4] - a[j + 1], a[j + 5] - a[j + 2]); v.set(a[j + 6] - a[j], a[j + 7] - a[j + 1], a[j + 8] - a[j + 2]);
    w.crossVectors(u, v); const l = w.length(); A[i] = l / 2; if (l > 0) w.divideScalar(l);
    N[i * 3] = w.x; N[i * 3 + 1] = w.y; N[i * 3 + 2] = w.z;
  }
  return { C, N, A, n };
}
export function vertexColorsFromTri(n, triColor) {   // triColor(i) -> [r,g,b]
  const out = new Float32Array(n * 9);
  for (let i = 0; i < n; i++) { const c = triColor(i); if (!c) continue; for (let q = 0; q < 3; q++) out.set(c, i * 9 + q * 3); }
  return out;
}

export const fmt = (x, d = 1) => (x == null || !isFinite(x) ? "–" : x.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d }));
