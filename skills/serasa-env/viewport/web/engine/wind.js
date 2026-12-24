// engine/wind.js - Angin & ventilasi: wind rose EPW, aliran 2D Lattice-Boltzmann (D2Q9) di potongan denah FFL+1,2 m,
// ACH per ruang (BS 5925 angin + stack) dan efek pendinginan kecepatan udara (ASHRAE 55).
import { getScene } from "/engine/scene.js";
import { zones, operable as zOperable, roomAt, levelOf } from "/engine/zones.js";
import { roomModel, natVent, withDoors } from "/engine/thermalcore.js";
import { gridOverlay, lineOverlay, clearOverlay } from "/engine/overlay.js";
import { cmap, fmt, D2R } from "/engine/common.js";

const DIR16 = ["U", "UTL", "TL", "TTL", "T", "TTG", "TG", "STG", "S", "SBD", "BD", "BBD", "B", "BBL", "BL", "UBL"];
const CE = (v) => (v < 0.2 ? 0 : v < 0.6 ? (v - 0.2) / 0.4 * 1.2 : v < 0.9 ? 1.2 + (v - 0.6) / 0.3 * 0.6 : v < 1.2 ? 1.8 + (v - 0.9) / 0.3 * 0.4 : 2.2);   // ASHRAE 55 (perkiraan)

export function create(ctx) {
  const { S, viewer, $, card, esc, setMode, setLegend, api, toast } = ctx;
  const st = () => S.data.settings || {};
  const T = { dir: null, ws: null, level: 0, res: null, busy: false, month: "all", scn: "all" };
  const SCN = { all: "Semua jendela & pintu terbuka", win: "Pintu tertutup (jendela & roster saja)" };
  const isSolid = (L, q) => { if (!L.okind) return L.solid[q]; const k = L.okind[q]; return !!(k & 1 || k & 4 || (T.scn === "win" && (k & 8 || k & 16))); };

  function rose(epw) {
    const w = epw.w, bins = Array.from({ length: 16 }, () => [0, 0, 0, 0]), DM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let h0 = 0, h1 = w.WS.length; if (T.month !== "all") { for (let i = 0; i < +T.month; i++) h0 += DM[i] * 24; h1 = h0 + DM[+T.month] * 24; }
    let calm = 0, n = 0, sum = new Array(16).fill(0);
    for (let i = h0; i < h1; i++) { n++; const s = w.WS[i]; if (s < 0.5) { calm++; continue; } const k = Math.round(w.WD[i] / 22.5) % 16; bins[k][s < 2 ? 0 : s < 4 ? 1 : s < 6 ? 2 : 3]++; sum[k] += s; }
    const tot = bins.map((b) => b.reduce((a, c) => a + c, 0)), dom = tot.indexOf(Math.max(...tot));
    return { bins, tot, n, calm, dom, mean: sum.map((s, k) => (tot[k] ? s / tot[k] : 0)) };
  }
  function roseSvg(R) {
    const S0 = 260, c = S0 / 2, mx = Math.max(...R.tot) / R.n, rad = (f) => 16 + (c - 30) * (f / mx), cols = ["#a7d3f0", "#4aa3df", "#1f6fb8", "#0b3d78"], north = 0;
    let p = "";
    for (let k = 0; k < 16; k++) {
      let acc = 0; const a0 = (k * 22.5 - 9) * D2R, a1 = (k * 22.5 + 9) * D2R;
      for (let b = 0; b < 4; b++) {
        const r0 = rad(acc / R.n), r1 = rad((acc + R.bins[k][b]) / R.n); acc += R.bins[k][b]; if (r1 <= r0) continue;
        const P = (r, a) => `${c + r * Math.sin(a)},${c - r * Math.cos(a)}`;
        p += `<path d="M${P(r0, a0)} L${P(r1, a0)} A${r1},${r1} 0 0 1 ${P(r1, a1)} L${P(r0, a1)} A${r0},${r0} 0 0 0 ${P(r0, a0)}Z" fill="${cols[b]}"/>`;
      }
    }
    const lbl = ["U", "T", "S", "B"].map((t, i) => `<text x="${c + (c - 10) * Math.sin(i * Math.PI / 2) - 4}" y="${c - (c - 10) * Math.cos(i * Math.PI / 2) + 4}" font-size="11" fill="#6e6e73">${t}</text>`).join("");
    return `<svg viewBox="0 0 ${S0} ${S0}" class="mini" style="height:220px">${[0.33, 0.66, 1].map((f) => `<circle cx="${c}" cy="${c}" r="${rad(f * mx)}" fill="none" stroke="#e8e8ed"/>`).join("")}${p}${lbl}</svg>
      <p class="kv"><span style="color:#a7d3f0">■</span> &lt;2 · <span style="color:#4aa3df">■</span> 2–4 · <span style="color:#1f6fb8">■</span> 4–6 · <span style="color:#0b3d78">■</span> &gt;6 m/s · tenang ${fmt(R.calm / R.n * 100, 0)}% · arah = asal angin</p>`;
  }

  function controls() {
    const el = $("#tabctl"); el.hidden = false; const sc = getScene(ctx), Z = sc.cache.zones;
    el.innerHTML = `<span class="lbl">Bulan</span><select id="wd-mo"><option value="all">Setahun</option>${["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"].map((m, i) => `<option value="${i}">${m}</option>`).join("")}</select>
      <span class="lbl">Angin dari</span><select id="wd-d">${DIR16.map((d, k) => `<option value="${k}">${d} (${k * 22.5}°)</option>`).join("")}</select>
      <input id="wd-v" type="number" step="0.1" style="width:56px" class="sel" value="${fmt(T.ws ?? 2.5, 1).replace(",", ".")}"> m/s @10 m
      <select id="wd-l">${(S.data.levels || [0]).map((z, i) => `<option value="${i}">Lt.${i + 1}</option>`).join("")}</select>
      <span class="lbl">Bukaan</span><select id="wd-s">${Object.entries(SCN).map(([k, v]) => `<option value="${k}" ${T.scn === k ? "selected" : ""}>${v}</option>`).join("")}</select>
      <button class="btn" id="wd-run">${T.busy ? "Menghitung…" : "Simulasi aliran"}</button>`;
    $("#wd-mo").value = T.month; if (T.dir != null) $("#wd-d").value = T.dir; $("#wd-l").value = T.level;
    $("#wd-mo").onchange = async (e) => { T.month = e.target.value; const R = rose(await sc.climate()); T.dir = R.dom; T.ws = R.mean[R.dom]; controls(); ctx.render(); };
    $("#wd-d").onchange = async (e) => { T.dir = +e.target.value; const R = rose(await sc.climate()); T.ws = R.mean[T.dir] || 2; controls(); };
    $("#wd-v").onchange = (e) => (T.ws = +e.target.value);
    $("#wd-l").onchange = (e) => { T.level = +e.target.value; if (T.res) paint(); };
    $("#wd-s").onchange = (e) => { T.scn = e.target.value; if (T.res) run(); };
    $("#wd-run").onclick = run;
  }

  async function run() {
    if (T.busy) return; T.busy = true; controls();
    const prog = (p) => { const b = $("#wd-run"); if (b) b.textContent = `Menghitung… ${Math.round(p * 100)}%`; };
    try {
      const sc = getScene(ctx); await sc.ready; const epw = await sc.climate(), Z = await zones(ctx), RM = await roomModel(ctx);
      const wdDeg = T.dir * 22.5, v10 = T.ws, north = st().north ?? 90;
      const toAng = (north - wdDeg - 180) * D2R, u0 = 0.1, pad = 15, f = 3;   // sel LBM 0,3 m
      const out = [];
      for (let li = 0; li < Z.levels.length; li++) {
        const L = Z.levels[li], Wc = Math.ceil(Z.W / f), Hc = Math.ceil(Z.H / f), W = Wc + 2 * pad, H = Hc + 2 * pad, solid = new Uint8Array(W * H);
        for (let iy = 0; iy < Z.H; iy++) for (let ix = 0; ix < Z.W; ix++) if (isSolid(L, iy * Z.W + ix)) solid[(Math.floor(iy / f) + pad) * W + Math.floor(ix / f) + pad] = 1;
        const r = await sc.call({ op: "lbm", W, H, solid, ux0: u0 * Math.cos(toAng), uy0: u0 * Math.sin(toAng), steps: Math.round(2.2 * (W + H) / u0 / 2), tau: 0.6 }, [], (p) => prog((li + p) / Z.levels.length));
        const vz = v10 * 0.35 * Math.pow(Math.max(2, L.zc + 0.25) / 10, 0.25);   // kecepatan bebas di ketinggian potongan (pinggiran kota)
        out.push({ W, H, pad, f, U: r.U, V: r.V, solid, vz, u0 });
      }
      // ACH & kecepatan rata-rata per ruang
      const rooms = RM.R.map((RR) => {
        const L = Z.levels[RR.r.level], o = out[RR.r.level]; let s = 0, n = 0;
        for (let iy = 0; iy < Z.H; iy++) for (let ix = 0; ix < Z.W; ix++) { if (L.lab[iy * Z.W + ix] !== RR.r.label) continue; const q = (Math.floor(iy / o.f) + o.pad) * o.W + Math.floor(ix / o.f) + o.pad; if (o.solid[q]) continue; s += Math.hypot(o.U[q], o.V[q]) / o.u0 * o.vz; n++; }
        const RX = T.scn === "all" ? withDoors(RR) : RR, Q = natVent(RX, v10, wdDeg, 2, north, { open: 1 });
        return { RR: RX, v: n ? s / n : 0, ach: Q * 3600 / RR.V, Q, cross: Object.keys(RX.openDir).length > 1 };
      });
      T.res = { out, rooms, wdDeg, v10, Z };
      api("/api/results", { tab: "wind", data: { skenario_bukaan: SCN[T.scn], angin_dari_deg: wdDeg, v10, rooms: rooms.map((x) => ({ ruang: x.RR.r.name, id: x.RR.r.id, v_rata_ms: +x.v.toFixed(2), ach: +x.ach.toFixed(1), ventilasi_silang: x.cross, efek_pendinginan_K: +CE(x.v).toFixed(1), bukaan_efektif_m2: +x.RR.Aopen.toFixed(2) })) } });
      paint();
    } catch (e) { toast("Gagal: " + e.message, "err"); console.error(e); }
    T.busy = false; controls(); ctx.render();
  }
  function paint() {
    if (!T.res) return; const { out, Z } = T.res; if (viewer.mode !== "material") setMode("material");
    const vmax = 1.5;
    gridOverlay(viewer, Z, (li, ix, iy) => { if (li !== T.level) return null; const o = out[li], q = (Math.floor(iy / o.f) + o.pad) * o.W + Math.floor(ix / o.f) + o.pad; if (o.solid[q]) return null; return cmap("wind", Math.hypot(o.U[q], o.V[q]) / o.u0 * o.vz / vmax); }, Z.levels[T.level].zc - Z.levels[T.level].z, 0.85);
    // panah arah aliran
    const o = out[T.level], z = Z.levels[T.level].zc + 0.02, seg = [], col = [];
    for (let y = o.pad; y < o.H - o.pad; y += 4) for (let x = o.pad; x < o.W - o.pad; x += 4) {
      const q = y * o.W + x; if (o.solid[q]) continue; const u = o.U[q] / o.u0, v = o.V[q] / o.u0, m = Math.hypot(u, v); if (m < 0.05) continue;
      const px = Z.x0 + ((x - o.pad) * o.f + 1) * Z.cell, py = Z.y0 + ((y - o.pad) * o.f + 1) * Z.cell, L = 0.32 * Math.min(1.5, m) / m;
      const ex = px + u * L, ey = py + v * L, hx = -v * L * 0.35, hy = u * L * 0.35;
      seg.push(px, py, z, ex, ey, z, ex, ey, z, ex - u * L * 0.35 + hx, ey - v * L * 0.35 + hy, z, ex, ey, z, ex - u * L * 0.35 - hx, ey - v * L * 0.35 - hy, z);
      for (let k = 0; k < 6; k++) col.push(0.11, 0.11, 0.12);
    }
    lineOverlay(viewer, new Float32Array(seg), new Float32Array(col));
    // partikel angin 3D dari bukaan (overlay LBM hanya di denah)
    viewer.overlay3d = false;
    if (viewer.setWind) { const ops = (p) => { const e = S.els.get(String(p.obj.pid)); return e ? zOperable(e) : true; };
      S.windStats = viewer.setWind({ windFromDeg: T.dir * 22.5, v10: T.ws, operable: ops, doors: T.scn === "all" });
      // ruang mana yang menerima angin masuk
      const Z = T.res.Z, inflow = new Map();
      for (const q of (S.windStats.openings || []).filter((x) => x.masuk)) { const li = levelOf(Z, q.c[2]); let r = null; for (const d of [0.6, 1.0, 0.35]) { r = roomAt(Z, li, q.c[0] - q.n[0] * d, q.c[1] - q.n[1] * d); if (r) break; } if (r) inflow.set(r.id, (inflow.get(r.id) || 0) + 1); }
      T.inflow = inflow; }
    setLegend({ title: "Kecepatan udara (m/s) @FFL+1,2 m", map: "wind", lo: 0, hi: 1.5, n: 6, d: 2, note: "optimal 0,2–0,8 m/s" });
    ctx.setLabels(T.res.rooms.map((x) => ({ p: [x.RR.r.cx, x.RR.r.cy, x.RR.r.z + 0.1], t: (T.inflow && T.inflow.get(x.RR.r.id) ? "↘ " : "") + x.RR.r.name.replace(/^Lt\.\d · /, ""), v: `${fmt(x.v, 2)} m/s · ${fmt(x.ach, 1)} ACH`, c: x.v < 0.2 ? "rgba(255,214,210,.95)" : x.v <= 0.8 ? "rgba(214,245,222,.95)" : "rgba(255,241,214,.95)", level: x.RR.r.level, key: x.RR.r.id })));
    ctx.setTitle({ title: `Aliran Udara ${(S.data.settings.title || "").replace(/^\d+\s*·\s*/, "")}`, rows: [["Angin", `${DIR16[T.dir]} ${fmt(T.ws, 1)} m/s @10 m`], ["Bukaan", T.scn === "all" ? "jendela & pintu terbuka" : "pintu tertutup"], ["Target", "0,2–0,8 m/s"]] });
  }
  function render() {
    $("#filt").hidden = true; const sc = getScene(ctx), epw = sc.cache.epw; if (!epw) return;
    const R = rose(epw);
    if (T.dir == null) { T.dir = R.dom; T.ws = R.mean[R.dom]; controls(); }
    const r = T.res;
    $("#total").textContent = `${DIR16[R.dom]} · ${fmt(R.mean[R.dom], 1)} m/s`; $("#total-label").textContent = "angin dominan (asal) @10 m";
    $("#cards").innerHTML = [
      card(DIR16[R.dom], "", "Arah angin dominan", `${fmt(R.tot[R.dom] / R.n * 100, 0)}% jam · ${T.month === "all" ? "setahun" : "bulan terpilih"}`),
      card(fmt(epw.w.WS.reduce((a, b) => a + b, 0) / epw.w.WS.length, 1), "m/s", "Kecepatan rata-rata @10 m", `tenang ${fmt(R.calm / R.n * 100, 0)}%`),
      card(r ? fmt(r.rooms.reduce((a, x) => a + x.ach * x.RR.V, 0) / r.rooms.reduce((a, x) => a + x.RR.V, 0), 1) : "–", "ACH", "Pertukaran udara rata-rata", r ? `angin ${DIR16[T.dir]} ${fmt(T.ws, 1)} m/s` : "klik Simulasi"),
      card(r ? r.rooms.filter((x) => x.cross).length + "/" + r.rooms.length : "–", "", "Ruang ventilasi silang", "bukaan di ≥ 2 sisi"),
      card(r ? r.rooms.filter((x) => x.v < 0.2).length : "–", "", "Ruang udara diam", "< 0,2 m/s", r && r.rooms.some((x) => x.v < 0.2) ? "warn" : ""),
    ].join("");
    $("#thead").innerHTML = `<tr><th>Ruang</th><th class="c-num">Bukaan efektif</th><th class="c-num">Silang</th><th class="c-num">v rata (m/s)</th><th class="c-num">ACH</th><th class="c-num">Efek sejuk</th></tr>`;
    $("#rows").innerHTML = r ? r.rooms.slice().sort((a, b) => a.v - b.v).map((x) => `<tr class="row"><td>${esc(x.RR.r.name)}</td><td class="c-num">${fmt(x.RR.Aopen, 2)} m²</td><td class="c-num">${x.cross ? "ya" : "–"}</td><td class="c-num"><b>${fmt(x.v, 2)}</b></td><td class="c-num">${fmt(x.ach, 1)}</td><td class="c-num">−${fmt(CE(x.v), 1)} K</td></tr>`).join("")
      : `<tr><td class="muted" style="padding:20px">Pilih arah & kecepatan angin (default: dominan EPW), lalu <b>Simulasi aliran</b>. Skenario bukaan dipilih di atas (default: semua jendela & pintu terbuka); kaca mati tetap tertutup, roster tembus.</td></tr>`;
    $("#count").textContent = "";
    if (r && T.inflow) { const nm = (id) => { const x = r.rooms.find((q) => q.RR.r.id === id); return x ? x.RR.r.name.replace(/^Lt\.\d · /, "") : id; }, ins = [...T.inflow.keys()].map(nm), still = r.rooms.filter((x) => x.v < 0.2 && !T.inflow.has(x.RR.r.id)).map((x) => x.RR.r.name.replace(/^Lt\.\d · /, ""));
      ctx.setVerdict(`Angin dari <b>${DIR16[T.dir]}</b> ${fmt(T.ws, 1)} m/s masuk ke <b>${esc(ins.join(", ") || "tidak ada ruang")}</b>.${still.length ? ` Udara cenderung diam di ${esc(still.join(", "))}.` : ""}`, ins.length ? (still.length ? "warn" : "ok") : "bad"); }
    $("#detail").innerHTML = `<div class="i-meta"><span>Angin & ventilasi</span></div><h2>Wind rose ${T.month === "all" ? "setahun" : ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"][+T.month]}</h2>${roseSvg(R)}
      <p class="method"><b>Metode (indikatif).</b> Aliran 2D Lattice-Boltzmann D2Q9 pada potongan denah FFL+1,2 m (sel 30 cm): dinding & kaca mati = padat; jendela yang bisa dibuka, roster, serta pintu & pintu kaca (skenario "semua terbuka") = tembus. ACH memakai luas bukaan efektif: jendela 45%, nako 75%, pintu 90%, roster sesuai porositas. Hanya pola aliran horizontal; bukan CFD 3D (tanpa stack, turbulensi & bangunan tetangga). Kecepatan bebas: profil pinggiran kota (BS 5925). ACH: angin + stack per ruang. Efek sejuk: ASHRAE 55 elevated air speed.</p>`;
  }
  function open() { controls(); setMode("material"); getScene(ctx).ready.then(() => getScene(ctx).climate()).then(() => { zones(ctx).then(() => { controls(); ctx.render(); }); }); if (T.res) paint(); }
  function close() { clearOverlay(viewer); if (viewer.setWind) viewer.setWind(null); viewer.overlay3d = true; }
  function hoverValue(hit, part, room) { const x = room && T.res ? T.res.rooms.find((q) => q.RR.r === room || q.RR.r.id === room.id) : null; return x ? `Udara ${fmt(x.v, 2)} m/s · ${fmt(x.ach, 1)} ACH · ${x.v < 0.2 ? "udara diam" : x.v <= 0.8 ? "optimal" : "cukup kencang"}` : null; }
  return { render, open, close, hoverValue };
}
