// engine/worker.js - perhitungan berat di Web Worker: BVH segitiga + ray tracing (bayangan, sky view, daylight) + LBM 2D.
// Tanpa dependensi. Satuan meter, koordinat dunia viewport (Z ke atas).
let TRI = null, EL = null, TR = null, NODES = null, IDX = null, NT = 0;
// TRI: Float32Array 9/segitiga · EL: Int32Array elemen per segitiga · TR: Float32Array [tSolar, tVis] per elemen (0 = buram)

function build(tri, el, trans) {
  TRI = tri; EL = el; TR = trans; NT = tri.length / 9;
  const cx = new Float32Array(NT * 3), bb = new Float32Array(NT * 6);
  for (let i = 0; i < NT; i++) {
    const j = i * 9;
    for (let k = 0; k < 3; k++) {
      const a = tri[j + k], b = tri[j + 3 + k], c = tri[j + 6 + k];
      bb[i * 6 + k] = Math.min(a, b, c); bb[i * 6 + 3 + k] = Math.max(a, b, c); cx[i * 3 + k] = (a + b + c) / 3;
    }
  }
  IDX = new Uint32Array(NT); for (let i = 0; i < NT; i++) IDX[i] = i;
  const maxN = NT * 2 + 1, box = new Float32Array(maxN * 6), left = new Int32Array(maxN), start = new Int32Array(maxN), count = new Int32Array(maxN);
  let n = 0;
  const stack = [[0, NT]];
  const nodeOf = [];
  // iteratif: buat node, bagi di median sumbu terpanjang
  const mk = (s, e) => {
    const id = n++; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, c0 = [1e9, 1e9, 1e9], c1 = [-1e9, -1e9, -1e9];
    for (let i = s; i < e; i++) {
      const t = IDX[i], o = t * 6;
      x0 = Math.min(x0, bb[o]); y0 = Math.min(y0, bb[o + 1]); z0 = Math.min(z0, bb[o + 2]); x1 = Math.max(x1, bb[o + 3]); y1 = Math.max(y1, bb[o + 4]); z1 = Math.max(z1, bb[o + 5]);
      for (let k = 0; k < 3; k++) { c0[k] = Math.min(c0[k], cx[t * 3 + k]); c1[k] = Math.max(c1[k], cx[t * 3 + k]); }
    }
    box.set([x0, y0, z0, x1, y1, z1], id * 6);
    if (e - s <= 4) { left[id] = -1; start[id] = s; count[id] = e - s; return id; }
    let ax = 0; const ext = [c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2]]; if (ext[1] > ext[ax]) ax = 1; if (ext[2] > ext[ax]) ax = 2;
    const mid = (c0[ax] + c1[ax]) / 2;
    let i = s, j = e - 1;
    while (i <= j) { if (cx[IDX[i] * 3 + ax] < mid) i++; else { const t = IDX[i]; IDX[i] = IDX[j]; IDX[j] = t; j--; } }
    let m = i; if (m === s || m === e) m = (s + e) >> 1;
    left[id] = -2; start[id] = s; count[id] = m;  // sementara: simpan batas
    nodeOf.push([id, s, m, e]);
    return id;
  };
  mk(0, NT);
  while (nodeOf.length) {
    const [id, s, m, e] = nodeOf.pop();
    const l = mk(s, m), r = mk(m, e); left[id] = l; start[id] = r; count[id] = 0;
  }
  NODES = { box: box.subarray(0, n * 6), left: left.subarray(0, n), start: start.subarray(0, n), count: count.subarray(0, n), n };
}

// Möller–Trumbore: kembalikan t atau -1
function hitTri(t, ox, oy, oz, dx, dy, dz) {
  const j = t * 9, ax = TRI[j], ay = TRI[j + 1], az = TRI[j + 2];
  const e1x = TRI[j + 3] - ax, e1y = TRI[j + 4] - ay, e1z = TRI[j + 5] - az, e2x = TRI[j + 6] - ax, e2y = TRI[j + 7] - ay, e2z = TRI[j + 8] - az;
  const px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x;
  const det = e1x * px + e1y * py + e1z * pz; if (det > -1e-10 && det < 1e-10) return -1;
  const inv = 1 / det, tx = ox - ax, ty = oy - ay, tz = oz - az;
  const u = (tx * px + ty * py + tz * pz) * inv; if (u < 0 || u > 1) return -1;
  const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x;
  const v = (dx * qx + dy * qy + dz * qz) * inv; if (v < 0 || u + v > 1) return -1;
  return (e2x * qx + e2y * qy + e2z * qz) * inv;
}
function hitBox(id, ox, oy, oz, ix, iy, iz, tmax) {
  const b = NODES.box, o = id * 6;
  let t0 = ((ix >= 0 ? b[o] : b[o + 3]) - ox) * ix, t1 = ((ix >= 0 ? b[o + 3] : b[o]) - ox) * ix;
  const ty0 = ((iy >= 0 ? b[o + 1] : b[o + 4]) - oy) * iy, ty1 = ((iy >= 0 ? b[o + 4] : b[o + 1]) - oy) * iy;
  if (t0 > ty1 || ty0 > t1) return false; if (ty0 > t0) t0 = ty0; if (ty1 < t1) t1 = ty1;
  const tz0 = ((iz >= 0 ? b[o + 2] : b[o + 5]) - oz) * iz, tz1 = ((iz >= 0 ? b[o + 5] : b[o + 2]) - oz) * iz;
  if (t0 > tz1 || tz0 > t1) return false; if (tz0 > t0) t0 = tz0; if (tz1 < t1) t1 = tz1;
  return t1 > 1e-6 && t0 < tmax;
}
const ST = new Int32Array(256);
const SEEN = new Int32Array(16);
// transmisi sepanjang sinar (0..1). ch: 0 = surya (SHGC), 1 = cahaya tampak (VLT). Tiap elemen dihitung sekali (kaca 2 muka).
function trans(ox, oy, oz, dx, dy, dz, tmax, ch, selfEl) {
  const ix = 1 / (dx || 1e-12), iy = 1 / (dy || 1e-12), iz = 1 / (dz || 1e-12);
  let sp = 0, T = 1, ns = 0; ST[sp++] = 0;
  while (sp) {
    const id = ST[--sp];
    if (!hitBox(id, ox, oy, oz, ix, iy, iz, tmax)) continue;
    const l = NODES.left[id];
    if (l === -1) {
      const s = NODES.start[id], e = s + NODES.count[id];
      for (let i = s; i < e; i++) {
        const t = IDX[i], th = hitTri(t, ox, oy, oz, dx, dy, dz);
        if (th > 1e-4 && th < tmax) {
          const el = EL[t]; if (el === selfEl && th < 0.03) continue;
          let seen = false; for (let k = 0; k < ns; k++) if (SEEN[k] === el) { seen = true; break; }
          if (seen) continue;
          const tr = TR[el * 2 + ch]; if (tr <= 0) return 0;
          T *= tr; if (T < 0.01) return 0; if (ns < 16) SEEN[ns++] = el;
        }
      }
    } else { ST[sp++] = l; ST[sp++] = NODES.start[id]; if (sp > 250) sp = 250; }
  }
  return T;
}
// hit terdekat (untuk SVF/pantulan bila perlu): kembalikan jarak atau Infinity
function nearest(ox, oy, oz, dx, dy, dz, tmax) {
  const ix = 1 / (dx || 1e-12), iy = 1 / (dy || 1e-12), iz = 1 / (dz || 1e-12);
  let sp = 0, best = tmax; ST[sp++] = 0;
  while (sp) {
    const id = ST[--sp]; if (!hitBox(id, ox, oy, oz, ix, iy, iz, best)) continue;
    const l = NODES.left[id];
    if (l === -1) { const s = NODES.start[id], e = s + NODES.count[id]; for (let i = s; i < e; i++) { const th = hitTri(IDX[i], ox, oy, oz, dx, dy, dz); if (th > 1e-4 && th < best) best = th; } }
    else { ST[sp++] = l; ST[sp++] = NODES.start[id]; if (sp > 250) sp = 250; }
  }
  return best;
}

// arah hemisfer (cosine-weighted, stratified) di sekitar normal
function hemiDirs(n) {
  const out = new Float32Array(n * 3), g = Math.round(Math.sqrt(n));
  let k = 0;
  for (let a = 0; a < g; a++) for (let b = 0; b < g && k < n; b++) {
    const u = (a + 0.5) / g, v = (b + 0.5) / g, r = Math.sqrt(u), th = 2 * Math.PI * v;
    out[k * 3] = r * Math.cos(th); out[k * 3 + 1] = r * Math.sin(th); out[k * 3 + 2] = Math.sqrt(Math.max(0, 1 - u)); k++;
  }
  return out;
}
function basis(nx, ny, nz) {
  let ux = 0, uy = 0, uz = 1; if (Math.abs(nz) > 0.9) { ux = 1; uz = 0; }
  let tx = uy * nz - uz * ny, ty = uz * nx - ux * nz, tz = ux * ny - uy * nx; const l = Math.hypot(tx, ty, tz); tx /= l; ty /= l; tz /= l;
  const bx = ny * tz - nz * ty, by = nz * tx - nx * tz, bz = nx * ty - ny * tx;
  return [tx, ty, tz, bx, by, bz];
}

// ---------------------------------------------------------------- LBM D2Q9 (aliran 2D di potongan denah)
function lbm({ W, H, solid, ux0, uy0, steps, tau }) {
  const ex = [0, 1, 0, -1, 0, 1, -1, -1, 1], ey = [0, 0, 1, 0, -1, 1, 1, -1, -1], w = [4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 36, 1 / 36, 1 / 36, 1 / 36], opp = [0, 3, 4, 1, 2, 7, 8, 5, 6];
  const N = W * H; let f = new Float32Array(N * 9), g = new Float32Array(N * 9);
  const feq = (k, r, u, v) => { const eu = ex[k] * u + ey[k] * v, uu = u * u + v * v; return w[k] * r * (1 + 3 * eu + 4.5 * eu * eu - 1.5 * uu); };
  for (let i = 0; i < N; i++) for (let k = 0; k < 9; k++) f[i * 9 + k] = feq(k, 1, solid[i] ? 0 : ux0, solid[i] ? 0 : uy0);
  const om = 1 / tau;
  for (let s = 0; s < steps; s++) {
    // tumbukan + aliran
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x, o = i * 9;
      if (solid[i]) { for (let k = 0; k < 9; k++) { const xn = x + ex[opp[k]], yn = y + ey[opp[k]]; if (xn >= 0 && xn < W && yn >= 0 && yn < H) g[(yn * W + xn) * 9 + opp[k]] = f[o + k]; } continue; }
      let r = 0, u = 0, v = 0; for (let k = 0; k < 9; k++) { const q = f[o + k]; r += q; u += q * ex[k]; v += q * ey[k]; }
      u /= r; v /= r;
      // batas luar: angin masuk (tepi)
      if (x === 0 || y === 0 || x === W - 1 || y === H - 1) { r = 1; u = ux0; v = uy0; }
      for (let k = 0; k < 9; k++) {
        const fo = f[o + k] + om * (feq(k, r, u, v) - f[o + k]);
        let xn = x + ex[k], yn = y + ey[k]; if (xn < 0) xn = 0; if (xn >= W) xn = W - 1; if (yn < 0) yn = 0; if (yn >= H) yn = H - 1;
        g[(yn * W + xn) * 9 + k] = fo;
      }
    }
    const t = f; f = g; g = t;
    if (s % 200 === 0) postMessage({ progress: s / steps });
  }
  const U = new Float32Array(N), V = new Float32Array(N);
  for (let i = 0; i < N; i++) {
    if (solid[i]) continue; let r = 0, u = 0, v = 0; const o = i * 9;
    for (let k = 0; k < 9; k++) { const q = f[o + k]; r += q; u += q * ex[k]; v += q * ey[k]; } U[i] = u / r; V[i] = v / r;
  }
  return { U, V };
}

onmessage = (ev) => {
  const m = ev.data, id = m.id;
  try {
    if (m.op === "scene") { const t0 = performance.now(); build(m.tri, m.el, m.trans); postMessage({ id, ok: true, tris: NT, nodes: NODES.n, ms: performance.now() - t0 }); return; }
    if (m.op === "settrans") { TR = m.trans; postMessage({ id, ok: true }); return; }
    if (m.op === "sun") {
      // P: titik (3), N: normal (3), suns: [dx,dy,dz]*h. Hasil: transmisi surya per titik per jam (0 bila membelakangi)
      const { P, N, suns, selfEl } = m, np = P.length / 3, nh = suns.length / 3, out = new Float32Array(np * nh);
      for (let i = 0; i < np; i++) {
        const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2], ox = P[i * 3] + nx * 0.02, oy = P[i * 3 + 1] + ny * 0.02, oz = P[i * 3 + 2] + nz * 0.02;
        for (let h = 0; h < nh; h++) {
          const dx = suns[h * 3], dy = suns[h * 3 + 1], dz = suns[h * 3 + 2];
          if (dz <= 0 || dx * nx + dy * ny + dz * nz <= 0) continue;
          out[i * nh + h] = trans(ox, oy, oz, dx, dy, dz, 500, 0, selfEl ? selfEl[i] : -1);
        }
        if (i % 2000 === 0) postMessage({ id, progress: i / np });
      }
      postMessage({ id, ok: true, out }, [out.buffer]); return;
    }
    if (m.op === "sky") {
      // sky view factor (cosine-weighted) + bobot langit mendung CIE (1+2 sin θ)/3 untuk daylight. ch 0 surya / 1 tampak
      const { P, N, rays, ch, selfEl } = m, np = P.length / 3, dirs = hemiDirs(rays || 144), nd = dirs.length / 3;
      const svf = new Float32Array(np), cie = new Float32Array(np), gnd = new Float32Array(np);
      let cieNorm = 0; for (let k = 0; k < nd; k++) cieNorm += (1 + 2 * dirs[k * 3 + 2]) / 3;  // normalisasi utk bidang horizontal tak terhalang
      for (let i = 0; i < np; i++) {
        const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2], [tx, ty, tz, bx, by, bz] = basis(nx, ny, nz);
        const ox = P[i * 3] + nx * 0.02, oy = P[i * 3 + 1] + ny * 0.02, oz = P[i * 3 + 2] + nz * 0.02;
        let s = 0, c = 0, gsum = 0;
        for (let k = 0; k < nd; k++) {
          const a = dirs[k * 3], b = dirs[k * 3 + 1], z = dirs[k * 3 + 2];
          const dx = tx * a + bx * b + nx * z, dy = ty * a + by * b + ny * z, dz = tz * a + bz * b + nz * z;
          if (dz <= 0) { gsum += 1; continue; }   // menuju tanah
          const T = trans(ox, oy, oz, dx, dy, dz, 300, ch || 0, selfEl ? selfEl[i] : -1);
          s += T; c += T * (1 + 2 * dz) / 3;
        }
        svf[i] = s / nd; cie[i] = c / cieNorm; gnd[i] = gsum / nd;
        if (i % 1000 === 0) postMessage({ id, progress: i / np });
      }
      postMessage({ id, ok: true, svf, cie, gnd }, [svf.buffer, cie.buffer, gnd.buffer]); return;
    }
    if (m.op === "lbm") { const r = lbm(m); postMessage({ id, ok: true, ...r }, [r.U.buffer, r.V.buffer]); return; }
    if (m.op === "ray") { postMessage({ id, ok: true, d: nearest(...m.o, ...m.d, m.tmax || 500) }); return; }
    postMessage({ id, error: "op tidak dikenal" });
  } catch (e) { postMessage({ id, error: String(e && e.stack || e) }); }
};
