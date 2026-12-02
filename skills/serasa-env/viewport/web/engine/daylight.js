// engine/daylight.js - Daylight factor (DF) di bidang kerja 0,75 m per ruang.
// SC: ray tracing hemisfer (256 arah) ke langit mendung CIE, kaca meneruskan sesuai VLT, plafon/dinding/peneduh menghalangi.
// IRC: metode BRE split-flux per ruang. Lux = DF × iluminasi langit rancangan (default 10.000 lux, SNI 03-2396-2001).
import { getScene } from "/engine/scene.js";
import { zones, sampleRooms, roomAt, levelOf } from "/engine/zones.js";
import { gridOverlay, clearOverlay } from "/engine/overlay.js";
import { cmap, fmt } from "/engine/common.js";

export function create(ctx) {
  const { S, viewer, $, card, esc, setMode, setLegend, api, toast } = ctx;
  const T = { res: null, busy: false, metric: "df", sel: null };
  const st = () => S.data.settings || {};
  const Eext = () => st().sky_lux ?? 10000, target = () => st().lux_target ?? 150;

  function controls() {
    const el = $("#tabctl"); el.hidden = false;
    el.innerHTML = `<select id="dl-m"><option value="df">Daylight factor (%)</option><option value="lux">Iluminasi (lux, langit ${fmt(Eext(), 0)} lux)</option><option value="ok">Memenuhi target ≥ ${target()} lux</option></select>
      <span class="lbl">Target</span><input id="dl-t" type="number" value="${target()}" style="width:64px" class="sel"> lux
      <button class="btn" id="dl-run">${T.busy ? "Menghitung…" : T.res ? "Hitung ulang" : "Hitung"}</button>`;
    $("#dl-m").value = T.metric;
    $("#dl-m").onchange = (e) => { T.metric = e.target.value; paint(); ctx.render(); };
    $("#dl-t").onchange = async (e) => { await api("/api/settings", { lux_target: +e.target.value }); S.data.settings.lux_target = +e.target.value; paint(); ctx.render(); };
    $("#dl-run").onclick = run;
  }
  async function run() {
    if (T.busy) return; T.busy = true; controls();
    const prog = (p) => { const b = $("#dl-run"); if (b) b.textContent = `Menghitung… ${Math.round(p * 100)}%`; };
    try {
      const sc = getScene(ctx); await sc.ready; const Z = await zones(ctx), sm = sc.samples, sr = sampleRooms(sc, Z), sky = await sc.sky();
      // titik grid bidang kerja
      const step = 3, P = [], N = [], ref = [];
      Z.levels.forEach((L, li) => { for (let iy = 1; iy < Z.H; iy += step) for (let ix = 1; ix < Z.W; ix += step) { const l = L.lab[iy * Z.W + ix]; if (l < 0) continue; const r = L.rooms.find((x) => x.label === l); if (!r) continue;
        P.push(Z.x0 + (ix + 0.5) * Z.cell, Z.y0 + (iy + 0.5) * Z.cell, L.z + 0.75); N.push(0, 0, 1); ref.push([li, ix, iy, r]); } });
      const res = await sc.call({ op: "sky", P: new Float32Array(P), N: new Float32Array(N), rays: 256, ch: 1 }, [], prog);
      // IRC per ruang (BRE): IRC = 0,85·Σ(Aw·τ) / (A·(1−R)) · (C·Rfw + 5·Rcw) %
      const Wt = new Map();
      for (let i = 0; i < sm.n; i++) {
        const ri = sr[i]; if (ri < 0 || sc.props[sm.E[i]].grp !== "glass" || sky.svf[i] < 0.02) continue;
        const nz = sm.N[i * 3 + 2]; if (nz <= 0.3) { const px = sm.P[i * 3] + sm.N[i * 3] * 0.3, py = sm.P[i * 3 + 1] + sm.N[i * 3 + 1] * 0.3; if (roomAt(Z, levelOf(Z, sm.P[i * 3 + 2]), px, py)) continue; }
        const r = Z.rooms[ri]; Wt.set(r, (Wt.get(r) || 0) + sm.A[i] * (sc.props[sm.E[i]].cons?.VLT ?? 0.85));
      }
      const irc = new Map();
      for (const r of Z.rooms) { const Af = r.area, per = 4 * Math.sqrt(Af), A = 2 * Af + per * r.height, R = 0.5, w = Wt.get(r) || 0; irc.set(r, w ? (0.85 * w / (A * (1 - R))) * (30 * 0.35 + 5 * 0.7) : 0); }
      const df = new Float32Array(ref.length); for (let i = 0; i < ref.length; i++) df[i] = 0.9 * (res.cie[i] * 100 + irc.get(ref[i][3]));   // MF 0,9
      const rooms = Z.rooms.map((r) => { const v = []; ref.forEach((q, i) => { if (q[3] === r) v.push(df[i]); }); v.sort((a, b) => a - b); const avg = v.reduce((a, b) => a + b, 0) / (v.length || 1);
        return { r, n: v.length, avg, min: v[0] || 0, med: v[Math.floor(v.length / 2)] || 0, irc: irc.get(r), w: Wt.get(r) || 0, ok: v.filter((x) => x / 100 * Eext() >= target()).length / (v.length || 1) }; });
      T.res = { df, ref, rooms, Z };
      api("/api/results", { tab: "daylight", data: { sky_lux: Eext(), target_lux: target(), rooms: rooms.map((x) => ({ ruang: x.r.name, id: x.r.id, df_rata: +x.avg.toFixed(2), df_min: +x.min.toFixed(2), lux_rata: Math.round(x.avg / 100 * Eext()), persen_area_memenuhi: Math.round(x.ok * 100), kaca_x_vlt_m2: +x.w.toFixed(2) })) } });
      paint();
    } catch (e) { toast("Gagal: " + e.message, "err"); console.error(e); }
    T.busy = false; controls(); ctx.render();
  }
  function paint() {
    if (!T.res) return; const { df, ref, Z } = T.res, map = new Map(); ref.forEach((q, i) => map.set(q[0] + ":" + Math.floor(q[1] / 3) + ":" + Math.floor(q[2] / 3), df[i]));
    if (viewer.mode !== "material") setMode("material");
    const E = Eext(), t = target();
    gridOverlay(viewer, Z, (li, ix, iy, lab) => {
      if (lab < 0) return null; const v = map.get(li + ":" + Math.floor(ix / 3) + ":" + Math.floor(iy / 3)); if (v == null) return null;
      if (T.metric === "ok") return v / 100 * E >= t ? [0.2, 0.78, 0.35] : [1, 0.23, 0.19];
      return T.metric === "lux" ? cmap("light", (v / 100 * E) / 500) : cmap("light", v / 5);
    }, 0.78);
    setLegend(T.metric === "ok" ? { title: `≥ ${t} lux`, map: "light", min: "tidak", max: "ya" } : T.metric === "lux" ? { title: "Iluminasi (lux)", map: "light", lo: 0, hi: 500, n: 5, d: 0 } : { title: "Daylight factor (%)", map: "light", lo: 0, hi: 5, n: 5, d: 0, note: "target 2–4%" });
    const val = (x) => T.metric === "df" ? fmt(x.avg, 1) + "% DF" : Math.round(x.avg / 100 * E) + " lux";
    ctx.setLabels(T.res.rooms.filter((x) => x.n).map((x) => ({ p: [x.r.cx, x.r.cy, x.r.z + 0.1], t: x.r.name.replace(/^Lt\.\d · /, ""), v: val(x), c: x.avg < 1 ? "rgba(255,214,210,.95)" : x.avg >= 2 ? "rgba(214,245,222,.95)" : "rgba(255,241,214,.95)", level: x.r.level, key: x.r.id })));
    ctx.setTitle({ title: `Pencahayaan Alami ${(S.data.settings.title || "").replace(/^\d+\s*·\s*/, "")}`, rows: [["Langit", `CIE overcast ${fmt(E, 0)} lux`], ["Bidang", "kerja +0,75 m"], ["Target", `DF 2–4% · ${t} lux`]] });
  }
  function render() {
    $("#filt").hidden = true;
    if (!T.res) { $("#cards").innerHTML = card("–", "", "Daylight factor", "klik Hitung"); $("#total").textContent = ""; $("#total-label").textContent = ""; $("#thead").innerHTML = ""; $("#rows").innerHTML = `<tr><td class="muted" style="padding:20px">Klik <b>Hitung</b>: DF dihitung di grid 30 cm pada bidang kerja 0,75 m di semua ruang terdeteksi.</td></tr>`; $("#detail").innerHTML = method(); return; }
    const R = T.res.rooms.filter((x) => x.n), tot = R.reduce((a, x) => a + x.r.area, 0), okA = R.reduce((a, x) => a + x.ok * x.r.area, 0), avg = R.reduce((a, x) => a + x.avg * x.r.area, 0) / tot;
    $("#total").textContent = `${fmt(avg, 1)}%`; $("#total-label").textContent = "DF rata-rata (luas tertimbang)";
    $("#cards").innerHTML = [
      card(fmt(avg, 1), "%", "DF rata-rata", `≈ ${fmt(avg / 100 * Eext(), 0)} lux di langit ${fmt(Eext(), 0)} lux`),
      card(fmt(100 * okA / tot, 0), "%", `Area ≥ ${target()} lux`, `${fmt(okA, 0)} dari ${fmt(tot, 0)} m²`, okA / tot < 0.5 ? "warn" : ""),
      card(R.filter((x) => x.avg < 1).length, "", "Ruang gelap (DF < 1%)", R.filter((x) => x.avg < 1).map((x) => x.r.name).slice(0, 3).join(", ")),
      card(R.filter((x) => x.avg > 5).length, "", "Ruang sangat terang (DF > 5%)", "potensi silau & panas"),
    ].join("");
    $("#thead").innerHTML = `<tr><th>Ruang</th><th class="c-num">Luas</th><th class="c-num">Kaca·VLT</th><th class="c-num">DF rata</th><th class="c-num">DF min</th><th class="c-num">Lux rata</th><th class="c-num">Area ≥ target</th></tr>`;
    $("#rows").innerHTML = R.sort((a, b) => a.avg - b.avg).map((x) => `<tr class="row" data-room="${esc(x.r.id)}"><td>${esc(x.r.name)}</td><td class="c-num">${fmt(x.r.area, 1)} m²</td><td class="c-num">${fmt(x.w, 2)} m²</td><td class="c-num"><b>${fmt(x.avg, 1)}%</b></td><td class="c-num">${fmt(x.min, 1)}%</td><td class="c-num">${fmt(x.avg / 100 * Eext(), 0)}</td><td class="c-num">${fmt(x.ok * 100, 0)}%</td></tr>`).join("");
    $("#count").textContent = `${R.length} ruang`;
    $("#detail").innerHTML = method() + `<div class="block" id="dl-q"><h3>Klik lantai ruang</h3><p class="hint">Klik titik di model untuk nilai DF di lokasi itu.</p></div>`;
  }
  function method() {
    return `<div class="i-meta"><span>Daylight</span></div><h2>Pencahayaan alami</h2>
      <p class="method"><b>Metode (indikatif).</b> Komponen langit: ray tracing 256 arah per titik (grid 30 cm, bidang kerja +0,75 m) ke langit mendung CIE; kaca meneruskan sesuai VLT; atap, plafon, dinding, roster & peneduh menghalangi. Pantulan dalam: BRE split-flux (reflektansi rata-rata 0,5; lantai 0,35; plafon 0,7). Faktor perawatan 0,9. Lux = DF × ${fmt(Eext(), 0)} lux (langit perancangan SNI 03-2396-2001). Target rumah tinggal SNI 6197: 120–250 lux.</p>`;
  }
  function query(hit) {
    if (!T.res) return; const p = hit.point, { ref, df, Z } = T.res; let best = -1, bd = 1e9;
    for (let i = 0; i < ref.length; i++) { const [li, ix, iy] = ref[i]; if (Math.abs(Z.levels[li].z + 0.75 - p.z) > 1.5) continue; const x = Z.x0 + (ix + 0.5) * Z.cell, y = Z.y0 + (iy + 0.5) * Z.cell, d = (x - p.x) ** 2 + (y - p.y) ** 2; if (d < bd) { bd = d; best = i; } }
    if (best < 0 || bd > 1) return; const v = df[best], q = $("#dl-q");
    if (q) q.innerHTML = `<h3>Titik terpilih · ${esc(ref[best][3].name)}</h3><div class="big">${fmt(v, 1)}<small>% DF</small></div><p class="kv">≈ <b>${fmt(v / 100 * Eext(), 0)} lux</b> saat langit mendung ${fmt(Eext(), 0)} lux</p>`;
  }
  function open() { controls(); setMode("material"); if (T.res) paint(); }
  function close() { clearOverlay(viewer); }
  function hoverValue(hit, part, room) { const x = room && T.res ? T.res.rooms.find((q) => q.r === room || q.r.id === room.id) : null; return x ? `DF rata-rata ${fmt(x.avg, 1)}% · ±${Math.round(x.avg / 100 * Eext())} lux · min ${fmt(x.min, 1)}%` : null; }
  return { render, open, close, query, hoverValue };
}
