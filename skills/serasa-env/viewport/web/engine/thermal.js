// engine/thermal.js - tab Operative temperature: ISO 13790 5R1C per ruang, free-running (tanpa AC), 8760 jam EPW.
// Tampilan gaya laporan "Analisis Kenyamanan Thermal": model transparan, pelat lantai tiap ruang berwarna biru–putih–merah (25–35 °C),
// nama ruang + suhu di model, snapshot per jam, tabel "Analisis per ruangan", grafik 24 jam, suhu maksimum per ruang, iterasi & kesimpulan.
import { getScene } from "/engine/scene.js";
import { roomModel, simulate } from "/engine/thermalcore.js";
import { gridOverlay, clearOverlay } from "/engine/overlay.js";
import { cmap, fmt } from "/engine/common.js";
import { lineChart, barChart, cell, rgb, PALETTE, hh, hourRanges } from "/engine/charts.js";

const DM = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], MN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
const SNAP = [6, 8, 9, 10, 11, 12, 15, 17];
const LO = 25, HI = 35;
export function adaptiveUpper(epw) {   // ASHRAE 55 adaptif 80%: 0,31·Tpma + 17,8 + 3,5 (Tpma = rata-rata bulanan EPW)
  const out = []; let h = 0;
  for (let m = 0; m < 12; m++) { let s = 0; for (let k = 0; k < DM[m] * 24; k++) s += epw.w.T[h + k]; h += DM[m] * 24; out.push(0.31 * (s / (DM[m] * 24)) + 17.8 + 3.5); }
  return out;
}
export function dayHours(sc, key) {   // indeks jam (0..8759) untuk hari analisis; rata-rata bulan = semua hari bulan itu
  const epw = sc.cache.epw;
  if (key === "design") { const d0 = (epw.design.doy - 1) * 24; return [[...Array(24)].map((_, h) => d0 + h)]; }
  const m = +key; let h0 = 0; for (let i = 0; i < m; i++) h0 += DM[i] * 24;
  return [...Array(DM[m])].map((_, d) => [...Array(24)].map((_, h) => h0 + d * 24 + h));
}
export function profile(arr, days) { const p = new Float64Array(24); for (const d of days) for (let h = 0; h < 24; h++) p[h] += arr[d[h]] / days.length; return p; }

export function create(ctx) {
  const { S, viewer, $, card, esc, setMode, setLegend, api, toast, setLabels, setTitle, report, fnd } = ctx;
  const T = { day: "design", vent: "open", hour: 12, lim: "rep", res: null, busy: false, sel: null, labels: true, play: false };
  const st = () => S.data.settings || {};

  // batas nyaman (atas) untuk bulan m
  const LIMS = { rep: "Adaptif 17,5–31,5 °C (standar laporan)", adapt80: "ASHRAE 55 adaptif 80% (bulanan)", fixed: "Tetap (pengaturan proyek)" };
  function limitAt(m) { if (T.lim === "rep") return 31.5; if (T.lim === "fixed") return st().comfort_max ?? 29.8; return T.up ? T.up[m] : 29.8; }
  const dayMonth = () => { const sc = getScene(ctx); return T.day === "design" ? Math.min(11, monthOfDoy(sc.cache.epw.design.doy)) : +T.day; };
  const monthOfDoy = (doy) => { let m = 0, d = doy - 1; while (m < 11 && d >= DM[m]) { d -= DM[m]; m++; } return m; };
  const dayLabel = () => { const sc = getScene(ctx), e = sc.cache.epw; return T.day === "design" ? e.design.label.replace(/^Hari desain panas \((.*)\)$/, "$1 · hari desain") : MN[+T.day] + " (rata-rata bulan)"; };

  const DAYMAP = { design: "design", mar: "2", jun: "5", sep: "8", des: "11" };
  function syncTime() { T.hour = Math.round(S.time.hour) % 24; T.day = DAYMAP[S.time.day] || "design"; }
  function controls() {
    syncTime();
    const V = [["open", "Jendela adaptif"], ["night", "Buka malam saja"], ["closed", "Tertutup"]];
    $("#tabctl").innerHTML = `<div class="line"><span class="muted">Ventilasi</span>${V.map(([k, l]) => `<button class="pill ${T.vent === k ? "on" : ""}" data-thv="${k}">${l}</button>`).join("")}</div>
      ${T.res ? "" : `<button class="btn" id="th-run">${T.busy ? "Menghitung…" : "Hitung"}</button>`}`;
    $("#advctl").innerHTML = `<label class="fld2" style="font-size:12px">Batas nyaman<select id="th-lim">${Object.entries(LIMS).map(([k, v]) => `<option value="${k}" ${T.lim === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
      <p class="muted" style="margin:0">Jam & tanggal diatur di bilah bawah viewport. Pilihan "21 Mar/Jun/Sep/Des" memakai rata-rata bulan tersebut.</p>`;
    $("#adv-card").hidden = false;
    $("#th-lim").onchange = (e) => { T.lim = e.target.value; refresh(); };
    if ($("#th-run")) $("#th-run").onclick = run;
    $("#tabctl").onclick = (e) => { const b = e.target.closest("[data-thv]"); if (!b || b.dataset.thv === T.vent) return; T.vent = b.dataset.thv; T.res = null; controls(); run(); };
  }
  function onTime(t, dayChanged) { syncTime(); if (!T.res) return; if (dayChanged) refresh(); else { paint(); panel(); } }
  function setHour(h) { T.hour = h; paint(); panel(); }
  setInterval(() => { if (T.play && S.tab === "thermal" && T.res) setHour(T.hour >= 20 ? 6 : T.hour + 1); }, 1000);
  function refresh() { if (!T.res) return; derive(); controls(); paint(); panel(); }

  async function run() {
    if (T.busy) return; T.busy = true; controls();
    const prog = (p) => { const b = $("#th-run"); if (b) b.textContent = `Menghitung… ${Math.round(p * 100)}%`; };
    try {
      const sc = getScene(ctx); await sc.ready; const epw = await sc.climate();
      const RM = await roomModel(ctx, prog); T.up = adaptiveUpper(epw); T.epw = epw;
      T.res = RM.R.map((RR) => ({ RR, sim: simulate(RM, epw, RR, { vent: T.vent, north: st().north ?? 90, warmup: true }) }));
      derive(); save(); paint();
    } catch (e) { toast("Gagal: " + e.message, "err"); console.error(e); }
    T.busy = false; controls(); ctx.render();
  }
  // statistik hari terpilih + setahun
  function derive() {
    const sc = getScene(ctx), days = dayHours(sc, T.day), L = limitAt(dayMonth());
    T.L = L; T.te = profile(T.epw.w.T, days);
    for (const r of T.res) {
      const p = profile(r.sim.op, days), mx = Math.max(...p); let above = 0, h = 0;
      for (let m = 0; m < 12; m++) { const Lm = limitAt(m); for (let k = 0; k < DM[m] * 24; k++, h++) if (r.sim.op[h] > Lm) above++; }
      r.p = p; r.air = profile(r.sim.air, days); r.avg = p.reduce((a, b) => a + b, 0) / 24; r.min = Math.min(...p); r.max = mx; r.ph = [...p].indexOf(mx);
      r.unc = [...p].map((v, i) => (v > L ? i : -1)).filter((i) => i >= 0); r.above = above; r.lv = r.RR.r.level;
    }
    T.res.sort((a, b) => a.lv - b.lv || b.RR.Af - a.RR.Af);
  }
  function save() {
    api("/api/results", { tab: "thermal", data: { vent: T.vent, day: dayLabel(), limit: LIMS[T.lim], limit_c: +T.L.toFixed(1), rooms: T.res.map((r) => ({ ruang: r.RR.r.name, id: r.RR.r.id, lantai: r.lv + 1, luas: +r.RR.Af.toFixed(1), kaca_m2: +r.RR.Aw.toFixed(1),
      rata_harian: +r.avg.toFixed(2), min: +r.min.toFixed(2), maks: +r.max.toFixed(2), jam_maks: r.ph, jam_tidak_nyaman: r.unc, jam_diatas_batas_setahun: r.above, puncak_hari_desain: +r.max.toFixed(1), per_jam: [...r.p].map((v) => +v.toFixed(2)) })) } });
  }
  const colOf = (v) => cmap("comfort", (v - LO) / (HI - LO));
  function paint() {
    if (!T.res || S.tab !== "thermal") return; const sc = getScene(ctx), Z = sc.cache.zones; if (!Z) return; const map = new Map(), h = T.hour;
    for (const r of T.res) map.set(r.RR.r.label + "@" + r.lv, r);
    if (viewer.mode !== "material") setMode("material");
    gridOverlay(viewer, Z, (li, ix, iy, lab) => { if (lab < 0) return null; const r = map.get(lab + "@" + li); return r ? colOf(r.p[h]) : null; }, 0.04, 0.95);
    setLegend({ title: "Suhu operative (°C)", map: "comfort", lo: LO, hi: HI, n: 10, d: 0, note: `batas ${fmt(T.L, 1)} °C` });
    setLabels(T.res.map((r) => ({ p: [r.RR.r.cx, r.RR.r.cy, r.RR.r.z + 0.1], t: r.RR.r.name.replace(/^Lt\.\d · /, ""), v: fmt(r.p[h], 1) + " °C", c: rgb(colOf(r.p[h])).replace("rgb", "rgba").replace(")", ",.95)"), level: r.lv, key: r.RR.r.id })));
    setTitle({ title: `Analisis Kenyamanan Thermal ${(st().title || "").replace(/^\d+\s*·\s*/, "")}`, rows: [["Waktu", hh(h)], ["Tanggal", dayLabel()], ["Batas", `${fmt(T.L, 1)} °C · ${T.vent === "open" ? "jendela adaptif" : T.vent === "night" ? "buka malam" : "tertutup"}`]] });
  }
  function iters() { const r = (S.data.results || {}).thermal_iter; return r && r.iters ? r.iters : []; }
  function panel() {
    if (!T.res || S.tab !== "thermal") return; const h = T.hour, L = T.L, R = T.res, now = R.map((r) => r.p[h]), hot = R.reduce((a, r) => (r.p[h] > a.p[h] ? r : a), R[0]);
    const nUnc = R.filter((r) => r.p[h] > L).length, avgAll = R.reduce((a, r) => a + r.avg, 0) / R.length;
    $("#cards").innerHTML = [card(fmt(T.te[h], 1), "°C", "Udara luar " + hh(h), dayLabel()),
      card(fmt(hot.p[h], 1), "°C", "Ruang terpanas " + hh(h), hot.RR.r.name, hot.p[h] > L ? "bad" : hot.p[h] > L - 1 ? "warn" : "ok"),
      card(`${nUnc}/${R.length}`, "", "Ruang tidak nyaman " + hh(h), `di atas ${fmt(L, 1)} °C`, nUnc ? "bad" : "ok"),
      card(fmt(avgAll, 1), "°C", "Rata-rata harian semua ruang", `${R.filter((r) => r.unc.length).length} ruang sempat > batas`, R.some((r) => r.unc.length) ? "warn" : "ok")].join("");
    // kesimpulan otomatis
    const over = R.filter((r) => r.unc.length).sort((a, b) => b.max - a.max), near = R.filter((r) => !r.unc.length && r.max > L - 1).sort((a, b) => b.max - a.max);
    const concl = [`${R.length - over.length} dari ${R.length} ruang memenuhi batas nyaman ${T.lim === "rep" ? "17,5–31,5 °C" : "≤ " + fmt(L, 1) + " °C"} sepanjang hari (${dayLabel()}).`,
      ...over.slice(0, 4).map((r) => `<b>${esc(r.RR.r.name)}</b> belum memenuhi: puncak ${fmt(r.max, 1)} °C pukul ${hh(r.ph)}, tidak nyaman ${r.unc.length} jam (${hourRanges(r.unc)}).${r.RR.Aw > 0.15 * r.RR.Af ? " Kaca luas (" + fmt(r.RR.Aw, 1) + " m²) — cek peneduh/skylight." : ""}${r.RR.Aopen < 0.05 ? " Tidak ada bukaan yang bisa dibuka." : ""}`),
      ...near.slice(0, 2).map((r) => `<b>${esc(r.RR.r.name)}</b> masih nyaman, tetapi puncaknya ${fmt(r.max, 1)} °C cukup dekat batas — optimasi disarankan.`),
      `Simulasi tanpa AC, kipas, tirai, maupun vegetasi tambahan (kinerja pasif dasar).`];
    ctx.setVerdict(nUnc ? `Pukul ${hh(h)}: <b>${nUnc} dari ${R.length} ruang</b> di atas batas nyaman ${fmt(L, 1)} °C. Terpanas <b>${esc(hot.RR.r.name)}</b> ${fmt(hot.p[h], 1)} °C.` : `Pukul ${hh(h)} semua ruang nyaman (≤ ${fmt(L, 1)} °C). Terpanas ${esc(hot.RR.r.name)} ${fmt(hot.p[h], 1)} °C.`, nUnc ? "bad" : "ok");
    $("#find-card").hidden = false;
    $("#findings").innerHTML = over.length ? over.slice(0, 3).map((r) => fnd(`${r.RR.r.name}: ${fmt(r.max, 1)} °C`, `Di atas batas ${hourRanges(r.unc)}. Fokus iterasi: peneduh, ventilasi silang, pengurangan panas atap/skylight.`, "bad")).join("") : fnd("Semua ruang di bawah batas nyaman", "Tetap cek ruang yang puncaknya mendekati batas.", "ok");
    const it = iters(), prev = it.length ? it[it.length - 1] : null, pm = prev ? new Map(prev.rooms.map((x) => [x.id, x])) : null;
    const hm = (v) => cell("comfort", (v - LO) / (HI - LO), 0.85), maxUnc = Math.max(1, ...R.map((r) => r.unc.length));
    const cmp = prev ? (() => { const a0 = prev.rooms.reduce((a, x) => a + x.avg, 0) / prev.rooms.length, u0 = prev.rooms.reduce((a, x) => a + x.unc, 0), u1 = R.reduce((a, r) => a + r.unc.length, 0);
      return `<div><div class="rtitle" style="background:#1d1d1f">RINGKASAN KOMPARASI · ${esc(prev.name)} → sekarang</div><div class="cmp">
        <div>Rata-rata ${esc(prev.name)}</div><div>${fmt(a0, 2)} °C</div><div>Rata-rata sekarang</div><div>${fmt(avgAll, 2)} °C</div><div>Perubahan rata-rata</div><div>${avgAll - a0 <= 0 ? "−" : "+"}${fmt(Math.abs(avgAll - a0), 2)} °C</div>
        <div>Jam tidak nyaman ${esc(prev.name)}</div><div>${u0}</div><div>Jam tidak nyaman sekarang</div><div>${u1}</div><div>Puncak suhu sekarang</div><div>${fmt(Math.max(...R.map((r) => r.max)), 2)} °C</div></div></div>`; })() : "";
    report(`<div><div class="rtitle">DATA SUHU PER RUANGAN · ${hh(h)}</div><div class="rwrap" style="padding:8px 10px;display:grid;grid-template-columns:1fr 1fr;gap:2px 16px;font-size:12px">
        ${R.map((r) => `<div style="display:flex;justify-content:space-between;gap:8px"><span>${esc(r.RR.r.name)}</span><b style="${r.p[h] > L ? "color:#d70015" : ""}">${fmt(r.p[h], 2)} °C</b></div>`).join("")}</div></div>
      <div><div class="rtitle">ANALISIS PER RUANGAN</div><div class="rwrap"><table class="rtab"><thead><tr><th>Ruangan</th><th>Lantai</th><th>Rata-rata harian</th><th>Min</th><th>Max</th><th>Jam maks</th><th>Jam tidak nyaman</th><th>Rentang tidak nyaman</th><th>Jam/th &gt; batas</th></tr></thead><tbody>
        ${R.map((r) => `<tr data-room="${esc(r.RR.r.id)}" class="${T.sel === r ? "sel" : ""}"><td><input class="rn" data-rn="${esc(r.RR.r.id)}" value="${esc(r.RR.r.name)}" aria-label="Nama ruang"></td><td>Lantai ${r.lv + 1}</td>
          <td class="hm" style="${hm(r.avg)}">${fmt(r.avg, 2)}</td><td>${fmt(r.min, 2)}</td><td style="${r.max > L ? "color:#d70015;font-weight:700" : ""}">${fmt(r.max, 2)}</td><td>${hh(r.ph)}</td>
          <td style="text-align:left"><span class="ubar" style="width:${Math.max(3, r.unc.length / maxUnc * 60)}px;${r.unc.length ? "" : "opacity:.35"}"></span>${r.unc.length}</td><td style="text-align:left">${hourRanges(r.unc)}</td><td>${fmt(r.above, 0)}</td></tr>`).join("")}
      </tbody></table></div><p class="muted" style="margin:6px 0 0">Klik nama untuk mengganti (mis. LDK, Master Bedroom) · ${esc(dayLabel())} · ${esc(LIMS[T.lim])}: ${fmt(L, 1)} °C</p></div>
      <div><h4>Suhu operative 24 jam per ruang</h4>${lineChart([...R.map((r, i) => ({ name: r.RR.r.name.replace(/^Lt\.(\d) · /, "L$1 "), color: PALETTE[i % PALETTE.length], data: [...r.p], width: T.sel === r ? 3 : 1.6 })), { name: "Udara luar", color: "#8e8e93", data: [...T.te], dash: "4 3", width: 1.3 }], { limit: L, limitLabel: `batas ${fmt(L, 1)} °C`, vline: h, h: 220 })}</div>
      <div><h4>Suhu maksimum per ruang${prev ? ` · ${esc(prev.name)} vs sekarang` : ""}</h4>${barChart(R.map((r) => ({ name: r.RR.r.name, vals: prev ? [pm.get(r.RR.r.id)?.max ?? NaN, r.max] : [r.max] })), { limit: L, lo: 20, hi: Math.max(40, Math.ceil(Math.max(...R.map((r) => r.max)) + 1)), two: !!prev, colors: prev ? ["#1f4e79", "#ff7a00"] : ["#149b86"], names: prev ? [prev.name, "Sekarang"] : ["Maks harian"] })}</div>
      ${cmp}
      <div><h4>Hasil dan kesimpulan</h4><ul class="concl">${concl.map((c) => `<li>${c}</li>`).join("")}</ul></div>
      <div class="line"><input id="it-name" type="text" placeholder="Nama iterasi, mis. Iterasi 1 – desain awal" value="Iterasi ${it.length + 1}" style="flex:1;min-width:0"><button class="btn ghost" id="it-save">Simpan sebagai pembanding</button>${it.length ? `<button class="pill" id="it-clear">Hapus pembanding (${it.length})</button>` : ""}</div>`);
    $("#report").onchange = async (e) => { const i = e.target.closest("[data-rn]"); if (!i) return; const n = i.value.trim(); if (!n) return; const r = R.find((x) => x.RR.r.id === i.dataset.rn); r.RR.r.name = n;
      await api("/api/settings", { room_names: { [r.RR.r.id]: n } }); S.data.settings.room_names = { ...(S.data.settings.room_names || {}), [r.RR.r.id]: n }; toast("Nama ruang disimpan"); paint(); panel(); save(); };
    $("#report").onclick = async (e) => {
      if (e.target.id === "it-save") { const list = iters().concat([{ name: $("#it-name").value.trim() || `Iterasi ${iters().length + 1}`, at: new Date().toISOString().slice(0, 16), day: dayLabel(), limit: T.L, rooms: R.map((r) => ({ id: r.RR.r.id, name: r.RR.r.name, avg: r.avg, max: r.max, min: r.min, unc: r.unc.length })) }]);
        await api("/api/results", { tab: "thermal_iter", data: { iters: list } }); S.data.results.thermal_iter = { iters: list }; toast("Disimpan sebagai pembanding — ubah desain lalu hitung ulang"); return panel(); }
      if (e.target.id === "it-clear") { await api("/api/results", { tab: "thermal_iter", data: { iters: [] } }); S.data.results.thermal_iter = { iters: [] }; return panel(); }
      const tr = e.target.closest("tr[data-room]"); if (tr && !e.target.closest("input")) { T.sel = R.find((x) => x.RR.r.id === tr.dataset.room); inspect(T.sel); panel(); } };
    $("#method-box").innerHTML = "ISO 13790 metode jam-an sederhana (5R1C) per ruang, 8.760 jam data EPW, tanpa AC. Ruang dideteksi otomatis dari potongan denah. Bayangan pada kaca & dinding dari ray tracing model (faktor per bulan), konstruksi dari library, ventilasi alami (angin BS 5925 + stack) dari bukaan yang bisa dibuka + roster. Suhu operative ≈ rata-rata suhu udara & suhu radiasi rata-rata. Batas nyaman: rentang adaptif 17,5–31,5 °C (standar laporan) atau ASHRAE 55 adaptif 80% bulanan. Warna lantai 25–35 °C (biru = sejuk, putih ≈ 30 °C, merah = panas).";
    if (T.sel) inspect(T.sel);
  }
  function inspect(r) {
    if (!r) return; const RR = r.RR, room = RR.r;
    $("#detail").innerHTML = `<div class="i-meta"><span>Lantai ${r.lv + 1}</span><span class="bar">|</span><span>${fmt(RR.Af, 1)} m²</span></div><h2>${esc(room.name)}</h2>
      <div class="kpis">${card(fmt(r.max, 1), "°C", "Puncak " + hh(r.ph), r.unc.length ? `tidak nyaman ${hourRanges(r.unc)}` : "nyaman sepanjang hari", r.max > T.L ? "bad" : "ok")}${card(fmt(r.avg, 1), "°C", "Rata-rata harian", `min ${fmt(r.min, 1)} °C`)}</div>
      ${lineChart([{ name: "Operative", color: "#ff7a00", data: [...r.p], width: 2.4 }, { name: "Udara dalam", color: "#30b0c7", data: [...r.air] }, { name: "Udara luar", color: "#8e8e93", data: [...T.te], dash: "4 3", width: 1.3 }], { limit: T.L, vline: T.hour, h: 170 })}
      <p class="kv">Kaca luar <b>${fmt(RR.Aw, 1)} m²</b> · dinding luar <b>${fmt(RR.Aop, 1)} m²</b> · atap <b>${fmt(RR.Aroof, 1)} m²</b> · bukaan efektif <b>${fmt(RR.Aopen, 2)} m²</b> · jam/th &gt; batas <b>${fmt(r.above, 0)}</b></p>`;
  }
  function roomRes(room) { return room && T.res ? T.res.find((x) => x.RR.r === room || x.RR.r.id === room.id) : null; }
  function hoverValue(hit, part, room) { const r = roomRes(room); if (!r) return null; const v = r.p[T.hour]; return `Operative ${fmt(v, 1)} °C pukul ${hh(T.hour)} · ${v > T.L ? "tidak nyaman" : "nyaman"} (batas ${fmt(T.L, 1)})`; }
  function query(hit) {
    if (!T.res) return; const sc = getScene(ctx), Z = sc.cache.zones; if (!Z) return; const p = hit.point;
    for (let li = Z.levels.length - 1; li >= 0; li--) { if (p.z < Z.levels[li].z - 0.2) continue; const ix = Math.floor((p.x - Z.x0) / Z.cell), iy = Math.floor((p.y - Z.y0) / Z.cell), lab = Z.levels[li].lab[iy * Z.W + ix];
      const r = T.res.find((x) => x.lv === li && x.RR.r.label === lab); if (r) { T.sel = r; panel(); return; } }
  }
  function render() { if (!T.res) { $("#cards").innerHTML = card("…", "", "Suhu operative", T.busy ? "menghitung (8.760 jam per ruang)" : "klik Hitung"); report(""); return; } panel(); }
  function open() { controls(); if (T.res) paint(); else getScene(ctx).ready.then(() => getScene(ctx).climate()).then(() => { controls(); run(); }); }
  function close() { clearOverlay(viewer); T.play = false; }
  return { render, open, close, query, hoverValue, onTime, ownFindings: true };
}
