// engine/zones.js - deteksi ruang otomatis per lantai dari potongan denah (FFL + 1,2 m).
// Dinding/kaca/roster/pintu tertutup = penghalang; celah <= ±1 m ditutup sementara (dilasi) agar pintu tidak menyatukan ruang,
// lalu ruang tumbuh kembali ke ruang bebas. Ruang tanpa atap di atasnya = area luar (teras/void terbuka).
import { getScene } from "/engine/scene.js";

const CELL = 0.1;   // m
// jendela dianggap bisa dibuka kecuali ditandai mati; bouven/kaca kecil/skylight dianggap mati kecuali ditandai buka
export function operable(e) { if (e.operable) return e.operable === "buka" || e.operable === "nako"; return e.cls === "kaca_jendela" || e.cls === "kaca_nako"; }
const BARRIER = new Set(["dinding", "kaca_jendela", "kaca_pintu", "kaca_bouven", "kaca_nako", "kaca_kecil", "roster", "pintu", "kolom", "grating"]);

export async function zones(ctx) {
  const sc = getScene(ctx); await sc.ready;
  if (sc.cache.zones) return sc.cache.zones;
  const { viewer, S } = ctx, o = viewer.origin, b = viewer.box;
  const x0 = b.min.x - 0.5, y0 = b.min.y - 0.5, W = Math.ceil((b.max.x - b.min.x + 1) / CELL), H = Math.ceil((b.max.y - b.min.y + 1) / CELL);
  const lv = (S.data.levels && S.data.levels.length ? S.data.levels : [o[2] + 0]).map((z) => (z - o[2]) / 1000);
  const names = (S.data.settings || {}).room_names || {};
  const out = { W, H, x0, y0, cell: CELL, levels: [] };
  for (let li = 0; li < lv.length; li++) {
    const zc = lv[li] + 1.2, grid = new Uint8Array(W * H), solidLBM = new Uint8Array(W * H), okind = new Uint8Array(W * H);   // okind bit: 1 pejal · 2 jendela bisa dibuka · 4 kaca mati · 8 pintu · 16 pintu kaca · 32 roster/grating
    // daun pintu yang terbuka (pecahan komponen pintu yang terklasifikasi "lain") bukan sekat ruang
    const doorNames = new Set(viewer.parts.filter((p) => p.cls === "pintu").map((p) => p.name));
    for (const p of viewer.parts) {
      const r = sc.partRange.get(p); if (!r || r[2] < 0) continue;
      const e = sc.els[r[2]], cls = e.cls; if (cls === "railing" || cls === "tangga") continue;
      if (cls === "lain" && doorNames.has(p.name)) continue;
      const bar = true;   // semua elemen bangunan memotong denah = pembatas ruang (klasifikasi dinding tidak harus sempurna)
      const isOpen = (cls.startsWith("kaca") && operable(e)) || cls === "pintu";
      const kb = cls.startsWith("kaca") ? (operable(e) ? 2 : cls === "kaca_pintu" ? 16 : 4) : cls === "pintu" ? 8 : cls === "roster" || cls === "grating" ? 32 : 1;
      const a = p.mesh.geometry.attributes.position.array;
      for (let t = 0; t < a.length; t += 9) {
        const za = a[t + 2], zb = a[t + 5], zcc = a[t + 8];
        if (Math.min(za, zb, zcc) > zc || Math.max(za, zb, zcc) < zc) continue;
        const pts = [];
        for (const [i, j] of [[0, 3], [3, 6], [6, 0]]) {
          const z1 = a[t + i + 2], z2 = a[t + j + 2]; if ((z1 - zc) * (z2 - zc) > 0 || z1 === z2) continue;
          const k = (zc - z1) / (z2 - z1); pts.push([a[t + i] + k * (a[t + j] - a[t + i]), a[t + i + 1] + k * (a[t + j + 1] - a[t + i + 1])]);
        }
        if (pts.length < 2) continue;
        line(pts[0], pts[1], (ix, iy) => {
          const q = iy * W + ix; if (bar) grid[q] = 1;
          if (!isOpen) solidLBM[q] = 1; okind[q] |= kb;
        });
      }
    }
    function line(p, q, f) {
      const ax = (p[0] - x0) / CELL, ay = (p[1] - y0) / CELL, bx = (q[0] - x0) / CELL, by = (q[1] - y0) / CELL, n = Math.ceil(Math.hypot(bx - ax, by - ay) * 1.5) + 1;
      for (let s = 0; s <= n; s++) { const ix = Math.floor(ax + (bx - ax) * s / n), iy = Math.floor(ay + (by - ay) * s / n); if (ix >= 0 && iy >= 0 && ix < W && iy < H) f(ix, iy); }
    }
    // dilasi r sel (menutup celah pintu)
    const R = 5, dil = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (grid[y * W + x])
      for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) { if (dx * dx + dy * dy > R * R) continue; const xx = x + dx, yy = y + dy; if (xx >= 0 && yy >= 0 && xx < W && yy < H) dil[yy * W + xx] = 1; }
    const lab = new Int32Array(W * H).fill(-1); let nl = 0; const touch = [];
    for (let s = 0; s < W * H; s++) {
      if (dil[s] || lab[s] >= 0) continue;
      const q = [s]; lab[s] = nl; let border = false;
      while (q.length) { const c = q.pop(), x = c % W, y = (c / W) | 0; if (x === 0 || y === 0 || x === W - 1 || y === H - 1) border = true;
        for (const d of [-1, 1, -W, W]) { const nb = c + d; if (nb < 0 || nb >= W * H || (d === -1 && x === 0) || (d === 1 && x === W - 1)) continue; if (!dil[nb] && lab[nb] < 0) { lab[nb] = nl; q.push(nb); } } }
      touch.push(border); nl++;
    }
    // tumbuh kembali ke sel bebas (tanpa dilasi), BFS multi-sumber
    let fr = []; for (let s = 0; s < W * H; s++) if (lab[s] >= 0) fr.push(s);
    for (let it = 0; it < R + 1 && fr.length; it++) {
      const nx = [];
      for (const c of fr) { const x = c % W; for (const d of [-1, 1, -W, W]) { const nb = c + d; if (nb < 0 || nb >= W * H || (d === -1 && x === 0) || (d === 1 && x === W - 1)) continue; if (!grid[nb] && lab[nb] < 0) { lab[nb] = lab[c]; nx.push(nb); } } }
      fr = nx;
    }
    // ruang kecil (toilet, shower, powder: lebar < ±1,2 m) hilang oleh dilasi R=5 -> lintasan kedua dilasi R=3, hanya di area yang belum berlabel
    {
      const R2 = 3, d2 = new Uint8Array(W * H);
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (grid[y * W + x])
        for (let dy = -R2; dy <= R2; dy++) for (let dx = -R2; dx <= R2; dx++) { if (dx * dx + dy * dy > R2 * R2) continue; const xx = x + dx, yy = y + dy; if (xx >= 0 && yy >= 0 && xx < W && yy < H) d2[yy * W + xx] = 1; }
      const seen = new Uint8Array(W * H);
      for (let s0 = 0; s0 < W * H; s0++) {
        if (d2[s0] || seen[s0] || lab[s0] >= 0) continue;
        const comp = [s0]; seen[s0] = 1; let border = false, own = 0;
        for (let k = 0; k < comp.length; k++) { const c = comp[k], x = c % W, y = (c / W) | 0; if (x === 0 || y === 0 || x === W - 1 || y === H - 1) border = true; if (lab[c] < 0) own++;
          for (const dd of [-1, 1, -W, W]) { const nb = c + dd; if (nb < 0 || nb >= W * H || (dd === -1 && x === 0) || (dd === 1 && x === W - 1)) continue; if (!d2[nb] && !seen[nb] && lab[nb] < 0) { seen[nb] = 1; comp.push(nb); } } }
        if (border || own * CELL * CELL < 0.25 || comp.length * CELL * CELL > 6) continue;
        const L2 = nl++; touch.push(false); for (const c of comp) lab[c] = L2;
        let f2 = comp.slice();   // tumbuh kembali ke sel bebas yang belum berlabel
        for (let it = 0; it < R2 + 1 && f2.length; it++) { const nx = []; for (const c of f2) { const x = c % W; for (const dd of [-1, 1, -W, W]) { const nb = c + dd; if (nb < 0 || nb >= W * H || (dd === -1 && x === 0) || (dd === 1 && x === W - 1)) continue; if (!grid[nb] && lab[nb] < 0) { lab[nb] = L2; nx.push(nb); } } } f2 = nx; }
      }
    }
    // ruang
    const cnt = new Int32Array(nl), sx = new Float64Array(nl), sy = new Float64Array(nl);
    for (let s = 0; s < W * H; s++) { const l = lab[s]; if (l >= 0) { cnt[l]++; sx[l] += s % W; sy[l] += (s / W) | 0; } }
    const rooms = [];
    for (let l = 0; l < nl; l++) {
      const area = cnt[l] * CELL * CELL; if (touch[l] || area < 0.9) continue;
      const cx = x0 + (sx[l] / cnt[l] + 0.5) * CELL, cy = y0 + (sy[l] / cnt[l] + 0.5) * CELL;
      // titik representatif di dalam ruang (sel terdekat ke centroid)
      let best = -1, bd = 1e9; for (let s = 0; s < W * H; s++) if (lab[s] === l) { const d = ((s % W) - sx[l] / cnt[l]) ** 2 + (((s / W) | 0) - sy[l] / cnt[l]) ** 2; if (d < bd) { bd = d; best = s; } }
      const px = x0 + (best % W + 0.5) * CELL, py = y0 + (((best / W) | 0) + 0.5) * CELL;
      const up = await sc.call({ op: "ray", o: [px, py, lv[li] + 0.3], d: [0, 0, 1], tmax: 12 });
      const height = isFinite(up.d) ? up.d + 0.3 : null;
      const id = `L${li + 1}@${Math.round((cx * 1000 + o[0]) / 500) * 0.5},${Math.round((cy * 1000 + o[1]) / 500) * 0.5}`;
      rooms.push({ id, label: l, level: li, z: lv[li], area, cx: px, cy: py, height: height && height < 9 ? height : 3, roofed: height != null && height < 9, name: names[id] || null });
    }
    rooms.sort((a, b) => b.area - a.area);
    out.levels.push({ z: lv[li], zc, grid, lab, solid: solidLBM, okind, rooms: rooms.filter((r) => r.roofed), open: rooms.filter((r) => !r.roofed) });
  }
  // ruang tanpa nama: Ruang 1, 2, 3 … berurutan dari Lt.1 (terluas dulu); nama asli dari denah diisi lewat room_names
  let k = 0; for (const L of out.levels) for (const r of L.rooms) { k++; if (!r.name) r.name = `Ruang ${k}`; }
  for (const L of out.levels) for (const r of L.open) if (!r.name) r.name = "Area luar";
  out.rooms = out.levels.flatMap((l) => l.rooms);
  sc.cache.zones = out; return out;
}

// sel grid -> label ruang pada level li
export function roomAt(Z, li, x, y) {
  const L = Z.levels[li]; if (!L) return null; const ix = Math.floor((x - Z.x0) / Z.cell), iy = Math.floor((y - Z.y0) / Z.cell);
  if (ix < 0 || iy < 0 || ix >= Z.W || iy >= Z.H) return null; const l = L.lab[iy * Z.W + ix]; if (l < 0) return null;
  return L.rooms.find((r) => r.label === l) || null;
}
export function levelOf(Z, z) { let li = 0; for (let i = 0; i < Z.levels.length; i++) if (z >= Z.levels[i].z - 0.05) li = i; return li; }

// pemetaan sampel permukaan -> ruang yang dibatasinya (berjalan ke arah -normal sampai masuk sel ruang)
export function sampleRooms(sc, Z) {
  if (sc.cache.sroom) return sc.cache.sroom;
  const sm = sc.samples, out = new Int32Array(sm.n).fill(-1), rooms = Z.rooms, idx = new Map(rooms.map((r, i) => [r, i]));
  for (let i = 0; i < sm.n; i++) {
    const px = sm.P[i * 3], py = sm.P[i * 3 + 1], pz = sm.P[i * 3 + 2], nx = sm.N[i * 3], ny = sm.N[i * 3 + 1], nz = sm.N[i * 3 + 2];
    if (nz > 0.3 || nz < -0.7) {   // atap/pelat (miring atau datar) di atas ruang -> ruang di bawahnya
      if (nz > 0.3) { let li = levelOf(Z, pz - 0.3); for (; li >= 0; li--) { const r = roomAt(Z, li, px, py); if (r && pz > r.z + 1.5 && pz < r.z + r.height + 4) { out[i] = idx.get(r); break; } } }
      continue;
    }
    const li = levelOf(Z, pz);
    for (let d = 0.05; d <= 0.65; d += 0.1) { const r = roomAt(Z, li, px - nx * d, py - ny * d); if (r) { out[i] = idx.get(r); break; } }
  }
  return (sc.cache.sroom = out);
}
