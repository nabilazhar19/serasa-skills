// app.js (v2) - Viewport Analisis Serasa: 2 panel (kiri informasi, kanan 3D | Split | Denah | Peta).
import { GL } from "/gl.js";
import { consProps, fmt } from "/engine/common.js";
import { getScene } from "/engine/scene.js";
import { zones, roomAt, levelOf } from "/engine/zones.js";
import { legendCss } from "/engine/common.js";
import { setOverlayOpacity } from "/engine/overlay.js";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

export const CLASSES = {
  dinding: { label: "Dinding", color: "#cdbfae", grp: "opaque", cons: "dinding" }, kaca_jendela: { label: "Kaca jendela", color: "#3d9be0", grp: "glass" },
  kaca_pintu: { label: "Kaca pintu", color: "#1f6fb8", grp: "glass" }, kaca_bouven: { label: "Kaca bouven", color: "#7cc8f2", grp: "glass" },
  kaca_nako: { label: "Kaca nako", color: "#00a6a6", grp: "glass" }, kaca_kecil: { label: "Kaca kecil / glass block", color: "#a3d6ef", grp: "glass" },
  kaca_skylight: { label: "Skylight", color: "#a77ff0", grp: "glass" }, roster: { label: "Dinding roster", color: "#e07b24", grp: "screen" },
  grating: { label: "Grating / screen", color: "#b08560", grp: "screen" }, atap_genteng: { label: "Atap genteng", color: "#c0392b", grp: "opaque", cons: "atap" },
  atap: { label: "Atap / dak", color: "#8e5a4a", grp: "opaque", cons: "atap" }, lantai_dak: { label: "Lantai / pelat", color: "#9a9aa0", grp: "opaque", cons: "lantai" },
  pintu: { label: "Pintu (daun solid)", color: "#7a5a40", grp: "opaque", cons: "pintu" }, shading: { label: "Shading / kanopi", color: "#e3b94a", grp: "shade" },
  kolom: { label: "Kolom", color: "#626268", grp: "shade" }, balok_listplank: { label: "Balok / listplank", color: "#7f7f86", grp: "shade" },
  kusen_rangka: { label: "Kusen / rangka", color: "#3a3a3c", grp: "shade" }, tangga: { label: "Tangga", color: "#a6a6ab", grp: "shade" },
  railing: { label: "Railing", color: "#b5b5ba", grp: "shade" }, lain: { label: "Lain-lain", color: "#d6d6db", grp: "shade" }, abaikan: { label: "Abaikan (bukan bangunan)", color: "#eeeeee", grp: "ignore" },
};
const CONF = { user: ["Dikonfirmasi", "#34c759"], tinggi: ["Yakin", "#34c759"], sedang: ["Perlu cek", "#ff9f0a"], rendah: ["Perlu konfirmasi", "#ff3b30"] };
const RELEVANT = new Set(["glass", "screen", "opaque"]);
const relevant = (e) => RELEVANT.has(CLASSES[e.cls]?.grp);
const needConf = (e) => relevant(e) && (e.conf === "sedang" || e.conf === "rendah");
const TABS = [["sun", "Sun study", "Matahari", "☼"], ["surface", "Surface temperature", "Permukaan", "▤"], ["thermal", "Operative temperature", "Operative", "°C"],
  ["daylight", "Daylight", "Cahaya", "◐"], ["wind", "Angin & ventilasi", "Angin", "≋"], ["energy", "Efisiensi energi", "Energi", "kWh"]];
const DAYS = { mar: [80, "21 Mar"], jun: [172, "21 Jun"], sep: [264, "21 Sep"], des: [355, "21 Des"] };
const KLAS = ["klasifikasi", "Klasifikasi elemen", "Elemen", "◧"];
const TIMED = new Set(["sun", "surface", "thermal"]);

export const S = { step: "analysis", setupSub: null, time: { day: "design", hour: 12, play: false }, verdict: null, data: null, els: new Map(), tab: "sun", filt: "need", sel: null, rev: null, modelRev: null, engines: {}, legend: null, view: "3d", level: 1, cut: false,
  sheet: null, sun: { day: "design", hour: 9, play: false, rays: true, path: true, patches: true, neigh: 0, res: null, daily: null }, map: null, cmp: {}, epwQ: "", periods: {}, windStats: null, title: null, disp: "material", dispAuto: true, shadows: true };
let gl;

// ---------------------------------------------------------------- data
async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const j = await r.json(); if (!r.ok) throw new Error(j.error || r.status); return j;
}
async function loadProject() {
  S.data = await api("/api/project"); S.rev = S.data.rev; S.els = new Map(S.data.elements.map((e) => [e.eid, e]));
  const st = S.data.settings || {}; gl.setSite({ lat: st.lat ?? -6.2, lon: st.lon ?? 106.8, tz: st.tz ?? 7, north: st.north ?? 90 });
  if (S.data.model_rev !== S.modelRev) {
    const r = await fetch("/api/model_lite"); if (!r.ok) { $("#nomodel").hidden = false; render(); return; }
    $("#nomodel").hidden = true; gl.load(await r.json(), S.data.elements); S.modelRev = S.data.model_rev; S.engines = {}; gl.setPaint(paint);
  } else gl.parts.forEach((p) => (p.el = S.els.get(String(p.obj.pid)) || p.el));
  applyRoomNames();
  render();
}
async function poll() { try { const v = await api("/api/version"); live(true); if (v.rev !== S.rev) await loadProject(); } catch { live(false); } setTimeout(poll, 2500); }
function live(on) { $("#live-dot").className = "dot " + (on ? "on" : "off"); $("#live-text").textContent = (on ? "Tersambung" : "Server mati") + (S.data ? ` · ${S.data.elements.length} elemen · v${S.data.version}` + (S.data.lock && !S.data.lock.ok ? " · ⚠ versi tidak resmi (jalankan setup)" : "") : ""); }
export function consOf(e) { const st = S.data.settings || {}, lib = S.data.constructions, map = { ...(lib.defaults || {}), ...(st.constructions || {}) }; return e.construction || map[e.cls] || null; }
const ctxOf = () => ({ S, viewer: gl, gl, api, toast, render, setMode, setLegend, select, consOf, CLASSES, esc, card, $, setLabels, setTitle, report, roomName, setDisplay, fnd, setVerdict });
function setLabels(list) { gl.setLabels(list); updateSecLabels(); }
function setVerdict(text, tone) { S.verdict = text ? { text, tone } : null; const v = $("#verdict"); v.hidden = !text; if (text) { v.className = "verdict " + (tone || ""); v.innerHTML = text; } }
function setTitle(t) { S.title = t; renderTitle(); }
function report(html) { const c = $("#report-card"); c.hidden = !html; $("#report").innerHTML = html || ""; }
function roomName(r) { return r ? r.name : null; }
function setDisplay(d, auto) { if (auto && !S.dispAuto) return; if (!auto) S.dispAuto = false; S.disp = d; gl.setDisplay(d); syncRail(); }
function renderTitle() {
  const t = S.title, el = $("#titleblock"); el.hidden = !t || S.view === "map";
  if (t) el.innerHTML = `<h4>${esc(t.title)}</h4>${(t.rows || []).map(([k, v]) => `<div class="r"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("")}`;
}

// ---------------------------------------------------------------- warna 3D (klasifikasi)
function paint(part) {
  const e = S.els.get(String(part.obj.pid)); if (!e) return null;
  if (!relevant(e)) return { color: "#e9e7e2", opacity: 0.3 };
  if (S.sel === e.eid) return { color: "#0071e3", opacity: 0.9 };
  if (e.conf === "user") return { color: "#8fd19e", opacity: 0.7 };
  if (e.conf === "tinggi") return CLASSES[e.cls]?.grp === "glass" ? { color: "#9cc9ee", opacity: 0.45 } : { color: "#ece8e1", opacity: 1 };
  const c = CONF[e.conf] || CONF.rendah; return { color: c[1], opacity: 0.9 };
}
function setMode(m) { gl.setMode(m); renderLegend(); }
function setLegend(l) { S.legend = l; renderLegend(); layoutBottom(); }
const card = (v, u, k, s, cls = "") => `<div class="stat ${cls}"><div class="k">${k}</div><div class="v">${v}${u ? `<small>${u}</small>` : ""}</div><div class="s">${esc(s || "")}</div></div>`;
const fnd = (t, b, tone) => `<div class="fnd"><i style="background:${{ bad: "#ff3b30", warn: "#ff9f0a", ok: "#34c759" }[tone] || "#0071e3"}"></i><div><b>${esc(t)}</b><br><span>${esc(b)}</span></div></div>`;

// ---------------------------------------------------------------- render utama
function render() {
  if (!S.data) return; const st = S.data.settings || {};
  $("#p-title").textContent = st.title || "Proyek";
  const open = (S.data.comments || []).filter((c) => c.status === "open").length, n = $("#btn-notes .n"); if (n) { n.hidden = !open; n.textContent = open; }
  live(true);
  const ck = checks(), todo = ck.filter((c) => c.st !== "ok").length;
  document.querySelectorAll("[data-step]").forEach((b) => { b.classList.toggle("on", b.dataset.step === S.step); b.classList.toggle("done", b.dataset.step === "setup" && !todo && S.step !== "setup"); });
  $("#step1-sub").textContent = todo ? `${todo} hal perlu dicek` : "semua siap ✓";
  $("#setup").hidden = S.step !== "setup"; $("#analysis").hidden = S.step !== "analysis"; $("#elist-card").hidden = true;
  $("#views").innerHTML = [["3d", "3D"], ["split", "3D + Denah"], ["plan", "Denah"], ["section", "Potongan"], ["map", "Peta"]].map(([k, l]) => `<button data-view="${k}" class="${S.view === k ? "on" : ""}">${l}</button>`).join("");
  $("#levels").innerHTML = (S.data.levels || [800, 3800]).map((z, i) => `<button data-level="${i + 1}" class="${S.level === i + 1 ? "on" : ""}">Lt.${i + 1}</button>`).join("");
  if (S.step === "setup") renderSetup(ck);
  else {
    $("#tabs").innerHTML = TABS.map(([id, label, short, icon]) => `<button data-tab="${id}" class="${S.tab === id ? "on" : ""}" aria-label="${label}"><b>${icon}</b>${short}</button>`).join("");
    const T = TABS.find((x) => x[0] === S.tab) || TABS[0]; $("#tab-title").textContent = T[1]; $("#tab-sub").textContent = "";
    $("#find-card").hidden = true; S.verdict = null;
    if (S.tab === "sun") renderSun();
    else { const eng = S.engines[S.tab]; if (eng && eng.render) { try { eng.render(); } catch (e) { console.error(e); } } if (!eng || !eng.ownFindings) findingsFromResults(); }
    if (!S.verdict) { const f = $("#findings .fnd b"); setVerdict(f && !$("#find-card").hidden ? esc(f.textContent) : null); }
    $("#adv-card").hidden = !$("#advctl").innerHTML.trim();
    $("#table-card").hidden = !$("#rows").innerHTML.trim(); $("#method-card").hidden = !$("#method-box").textContent.trim();
  }
  if (S.sheet === "site") renderSite();
  applyView(); renderLegend(); renderTimeline(); layoutBottom();
}
function applyView() {
  const v = S.view, map = v === "map";
  gl.setView(map ? "3d" : v, S.level, S.cut);
  $("#map").hidden = !map; $("#labels").hidden = map; $("#toolrail").hidden = map; $("#secsvg").style.display = map ? "none" : "";
  const sp = v === "split" || v === "section"; $("#splitline").hidden = !sp; $("#splitline").style.left = gl.splitX * 100 + "%";
  $("#sl-a").textContent = v === "section" ? `Denah Lt.${S.level}` : "3D"; $("#sl-b").textContent = v === "section" ? "Potongan A–A" : `Denah Lt.${S.level}`;
  $("#ruler").hidden = map || !(v === "split" || v === "plan" || v === "section" || S.cut); renderRuler(); syncRail(); renderTitle();
  if (map) renderMap();
}
function renderLegend() {
  const el = $("#legend"), L = S.tab === "klasifikasi" ? { title: "Status elemen", bar: "linear-gradient(90deg,#ece8e1 25%,#8fd19e 25% 50%,#ff9f0a 50% 75%,#ff3b30 75%)", range: "yakin (netral) · dikonfirmasi · perlu cek · perlu konfirmasi" }
    : S.tab === "sun" ? { title: "Sinar langsung", bar: "linear-gradient(90deg,#ffc928 0 25%,#ff7a00 25% 50%,#c9c6bf 50% 75%,#4a4a4c 75%)", range: "lantai tersinari · berkas menembus kaca · tetangga · bayangan" }
    : S.tab === "wind" && gl.windOn ? { title: "Aliran udara (3D)", bar: "linear-gradient(90deg,#00a6ff,#3fd1c9,#ffd54a)", range: "lambat — cepat · denah: kecepatan LBM 0–1,5 m/s" }
    : S.legend ? { title: S.legend.title, bar: S.legend.lo != null ? legendCss(S.legend.map) : legendBg(S.legend.map), range: S.legend.lo != null ? null : `${S.legend.min} — ${S.legend.max}`, L: S.legend } : null;
  el.hidden = !L || S.view === "map"; if (!L) return;
  if (L.L && L.L.lo != null) { const { lo, hi, n = 6, d = 1 } = L.L, ticks = [...Array(n + 1)].map((_, i) => fmt(lo + (hi - lo) * i / n, d));
    el.innerHTML = `<b>${esc(L.title)}</b><div class="lg"><div class="bar" style="background:${L.bar}"></div><div class="ticks">${ticks.map((t) => `<span>${t}</span>`).join("")}</div></div>${L.L.note ? `<span>${esc(L.L.note)}</span>` : ""}`; }
  else el.innerHTML = `<b>${esc(L.title)}</b><div class="bar" style="background:${L.bar}"></div><span>${esc(L.range)}</span>`;
  if (["thermal", "daylight", "wind"].includes(S.tab)) el.insertAdjacentHTML("beforeend", `<label class="opa" title="Opasitas warna lantai di denah & 3D">Opasitas <input type="range" id="ov-op" min="0.1" max="1" step="0.05" value="${gl.ovOpacity ?? 0.55}"><b id="ov-v">${Math.round((gl.ovOpacity ?? 0.55) * 100)}%</b></label>`);
}
function legendBg(name) { const M = { heat: "#313695,#74add1,#ffffbf,#f46d43,#a50026", sun: "#282c4e,#7e3f8c,#ec703b,#fcec78", light: "#181828,#463c8c,#40aaa0,#c8e15a,#fffac8", wind: "#1e3c8c,#3caac8,#f0dc5a,#dc3c28" }; return `linear-gradient(90deg,${M[name] || M.heat})`; }
function findingsFromResults() {
  const R = S.data.results || {}, t = S.tab, out = [];
  if (t === "thermal" && R.thermal && R.thermal.rooms) { const w = R.thermal.rooms.slice().sort((a, b) => b.puncak_hari_desain - a.puncak_hari_desain)[0];
    if (w) out.push(fnd(`${w.ruang} paling panas (${fmt(w.puncak_hari_desain, 1)} °C)`, `${w.jam_diatas_batas_setahun ?? "–"} jam/tahun di atas batas nyaman. Coba peneduh / insulasi atap / kaca low-e di Konstruksi lalu hitung ulang.`, w.puncak_hari_desain > 35 ? "bad" : "warn")); }
  if (t === "daylight" && R.daylight && R.daylight.rooms) { const dark = R.daylight.rooms.filter((r) => r.df_rata < 1); out.push(fnd(dark.length ? `${dark.length} ruang gelap (DF < 1%)` : "Semua ruang cukup terang", dark.map((r) => r.ruang).join(", ") || "DF ≥ 1% di semua ruang.", dark.length ? "bad" : "ok")); }
  if (t === "energy" && R.energy && R.energy.ottv != null) { const e = R.energy; out.push(fnd(`OTTV ${fmt(e.ottv, 1)} W/m² ${e.ottv <= 35 ? "memenuhi" : "melebihi"} SNI (≤ 35)`, `RTTV ${fmt(e.rttv, 1)} W/m² · ${e.kwh_total ?? "–"} kWh/tahun · IKE ${fmt(e.ike, 0)}.`, e.ottv <= 35 && e.rttv <= 35 ? "ok" : "warn")); }
  if (t === "wind" && S.windStats) { const w = S.windStats; out.push(fnd(w.pairs ? `${w.pairs} jalur ventilasi silang` : "Belum ada ventilasi silang", w.pairs ? "Partikel cyan masuk dari bukaan menghadap angin dan keluar lewat bukaan berseberangan." : "Udara hanya berputar di dekat bukaan. Tambah bukaan/roster di sisi berseberangan, atau tandai jendela yang bisa dibuka.", w.pairs ? "ok" : "bad")); }
  $("#find-card").hidden = !out.length; $("#findings").innerHTML = out.join("");
}

// ---------------------------------------------------------------- tab Klasifikasi
function renderClass() {
  const E = S.data.elements, need = E.filter(needConf), glass = E.filter((e) => CLASSES[e.cls]?.grp === "glass"), done = E.filter((e) => relevant(e) && e.conf === "user").length, tot = need.length + done;
  const F = [["need", `Perlu cek (${need.length})`], ["glass", `Kaca (${glass.length})`], ["roster", "Roster"], ["done", `Selesai (${done})`], ["all", "Semua"]];
  const q = S.filt, list = E.filter((e) => q === "need" ? needConf(e) : q === "glass" ? CLASSES[e.cls]?.grp === "glass" : q === "roster" ? CLASSES[e.cls]?.grp === "screen" : q === "done" ? e.conf === "user" : relevant(e)).slice(0, 80);
  const opts = (v) => Object.entries(CLASSES).map(([k, c]) => `<option value="${k}" ${k === v ? "selected" : ""}>${c.label}</option>`).join("");
  const el = $("#setup-sub"); el.hidden = false;
  el.innerHTML = `<div class="ctl-head"><p class="h3">Elemen bangunan</p><button class="pill" data-sub="">Selesai</button></div>
    <p class="muted" style="margin:0">Warna di model: <b style="color:#ff3b30">merah</b> perlu konfirmasi · <b style="color:#ff9f0a">oranye</b> perlu cek · <b style="color:#34c759">hijau</b> sudah dikonfirmasi. Klik elemen di model untuk memilihnya.</p>
    <div class="prog"><i style="width:${tot ? Math.round(done / tot * 100) : 0}%"></i></div><span class="muted">${done} dari ${tot} elemen penting dikonfirmasi</span>
    <div class="line">${F.map(([k, l]) => `<button class="pill ${S.filt === k ? "on" : ""}" data-f="${k}">${l}</button>`).join("")}</div>
    <div id="setup-detail" class="inspector"></div>
    <div class="st-list" style="max-height:none">${list.map((e) => { const c = CONF[e.conf] || CONF.rendah, g = CLASSES[e.cls]?.grp;
    return `<div class="el-item ${S.sel === e.eid ? "sel" : ""}" data-el="${esc(e.eid)}"><div class="t"><span class="cdot" style="background:${c[1]}"></span><b>${esc(e.name)}</b><span class="muted">${(e.dims || []).map((x) => fmt(x, 2)).join("×")} m · +${fmt((e.bb?.[2] || 0) / 1000, 2)}</span></div>
      <div class="muted">${esc(e.why || "")}</div>
      <div class="a"><select data-cls="${esc(e.eid)}" aria-label="Jenis">${opts(e.cls)}</select>
      ${g === "glass" ? `<select data-op="${esc(e.eid)}" aria-label="Bukaan"><option value="">Bukaan (default)</option>${[["buka", "Bisa dibuka"], ["mati", "Kaca mati"], ["nako", "Nako"]].map(([k, l]) => `<option value="${k}" ${e.operable === k ? "selected" : ""}>${l}</option>`).join("")}</select>` : ""}
      ${g === "screen" ? `<span class="muted">porositas ${e.porosity != null ? Math.round(e.porosity * 100) + "%" : "–"}</span>` : ""}
      <button class="${e.conf === "user" ? "pill on" : "btn"}" data-ok="${esc(e.eid)}">${e.conf === "user" ? "✓ Dikonfirmasi" : "Benar"}</button>
      <button class="pill" data-look="${esc(e.eid)}">Lihat di 3D</button></div></div>`; }).join("")}</div>`;
  if (S.sel) inspector(S.sel);
}
function renderTable(head, rows) { $("#thead").innerHTML = `<tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr>`; $("#rows").innerHTML = rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join(""); }
function inspector(eid) {
  const e = S.els.get(eid), el = $("#setup-detail") || $("#detail"); if (!el) return; if (!e) { el.innerHTML = ""; return; }
  const c = CLASSES[e.cls] || CLASSES.lain, cf = CONF[e.conf] || CONF.rendah, notes = (S.data.comments || []).filter((x) => x.eid === eid);
  el.innerHTML = `<div class="i-meta"><span>${esc(e.eid)}</span><span class="bar">|</span><span class="conf" style="--c:${cf[1]}">${cf[0]}</span></div>
    <h2><i class="dot-k" style="background:${c.color}"></i>${c.label}</h2><p class="i-desc">${esc(e.why || "")}<br><span class="muted">${esc(e.path)}</span></p>
    <div class="block"><h3>Catatan untuk agen</h3>${notes.map((x) => `<div class="note ${x.status === "done" ? "done" : ""}"><div class="nt muted">${esc(x.at)} · ${x.status === "done" ? "selesai" : "terbuka"}</div>${esc(x.text)}${x.reply ? `<div class="hint">↳ ${esc(x.reply)}</div>` : ""}</div>`).join("")}
    <textarea id="i-note" rows="3" placeholder="Mis. ini kaca mati; roster ini porositas 50%; abaikan, ini lemari…"></textarea><div class="actions"><button class="btn ghost" id="i-send">Kirim catatan</button></div></div>`;
  $("#i-send").onclick = async () => { const t = $("#i-note").value.trim(); if (!t) return; await api("/api/comment", { eid, text: t, ctx: { cls: e.cls, name: e.name } }); toast("Catatan terkirim ke agen"); loadProject(); };
}
export function select(eid, fly = true) { S.sel = eid; if (S.tab === "klasifikasi") { gl.paint(); gl.highlight({ ids: [eid] }, fly); if (S.setupSub !== "elemen") { S.setupSub = "elemen"; } render(); } }
async function override(eid, body, msg) { toast("Menyimpan…"); const r = await api("/api/override", { eid, ...body }); toast(msg || "Tersimpan"); await loadProject(); return r; }

// ---------------------------------------------------------------- tab Matahari
async function sunDoy() { if (S.sun.day === "design") { try { const sc = getScene(ctxOf()); await sc.ready; const c = await sc.climate(); return [c.design.doy, c.design.label.replace("Hari desain panas ", "Hari desain ")]; } catch { return [253, "Hari desain"]; } } return [DAYS[S.sun.day][0], DAYS[S.sun.day][1]]; }
let sunBusy = false, Zc = null;
async function zonesCached() { if (!Zc || Zc.rev !== S.modelRev) { try { Zc = { rev: S.modelRev, Z: await zones(ctxOf()) }; publishRooms(Zc.Z); } catch (e) { console.warn(e); Zc = { rev: S.modelRev, Z: null }; } } return Zc.Z; }
// nama ruang dari env_project.json (diisi user di viewport atau agen lewat tools.py room-name) -> ruang hasil deteksi
function applyRoomNames() {
  const Z = Zc && Zc.Z, nm = (S.data.settings || {}).room_names || {}; if (!Z) return; let ch = false;
  Z.levels.forEach((L) => L.rooms.forEach((r) => { if (nm[r.id] && r.name !== nm[r.id]) { r.name = nm[r.id]; ch = true; } }));
  if (ch) { publishRooms(Z); gl.dirty = true; }
}
// daftar ruang hasil deteksi -> results/rooms.json (dibaca agen: tools.py rooms) untuk dicocokkan dengan denah
let roomsSent = "";
function publishRooms(Z) {
  if (!Z || !gl.origin) return; const o = gl.origin;
  const rooms = Z.levels.flatMap((L, li) => L.rooms.map((r) => ({ id: r.id, name: r.name, lantai: li + 1, ffl_m: +L.z.toFixed(2), luas_m2: +r.area.toFixed(1),
    pusat_mm: [Math.round(o[0] + r.cx * 1000), Math.round(o[1] + r.cy * 1000)], tinggi_m: +r.height.toFixed(2) })));
  const key = JSON.stringify(rooms); if (key === roomsSent) return; roomsSent = key;
  api("/api/results", { tab: "rooms", data: { catatan: "koordinat model SketchUp (mm); sumbu +Y model = atas denah", rooms } }).catch(() => {});
}
async function updateSun() {
  if (!gl.box || sunBusy) return; sunBusy = true;
  try {
    const [doy, label] = await sunDoy(); S.sun.doyLabel = label;
    const Z = await zonesCached(), roomOf = Z ? (p, li) => { const r = roomAt(Z, li, p.x, p.y); return r ? r.name : null; } : null;
    gl.setNeighbors(S.sun.neigh);
    S.sun.res = gl.updateSun({ doy, hour: S.sun.hour, path: S.sun.path, rays: S.sun.rays, patches: S.sun.patches, rooms: roomOf });
  } catch (e) { console.error(e); } finally { sunBusy = false; }
  if (S.tab === "sun") renderSun(true);
}
function renderSun(fromUpdate) {
  const s = S.sun, r = s.res, hh = `${String(Math.floor(s.hour)).padStart(2, "0")}:${String(Math.round((s.hour % 1) * 60)).padStart(2, "0")}`;
  $("#tab-sub").textContent = "bayangan & sinar langsung";
  if (!fromUpdate || !$("#sun-n")) {
    $("#tabctl").innerHTML = `<div class="row2"><label class="tog"><input type="checkbox" data-sunt="rays" ${s.rays ? "checked" : ""}>Berkas sinar matahari</label><label class="tog"><input type="checkbox" data-sunt="path" ${s.path ? "checked" : ""}>Lintasan matahari</label>
      <label class="tog"><input type="checkbox" data-sunt="patches" ${s.patches ? "checked" : ""}>Sinar masuk ke lantai</label></div>
      <p class="muted" style="margin:0">Atur jam & tanggal di bilah bawah viewport · ▶ untuk animasi.</p>`;
    $("#advctl").innerHTML = `<label class="fld2">Bangunan tetangga <b id="sun-nb">${s.neigh ? `tinggi ${s.neigh} m (kiri, kanan, belakang)` : "tidak ada"}</b><input type="range" id="sun-n" min="0" max="12" step="1" value="${s.neigh}"></label>
      <button class="btn ghost" data-sun="daily">Hitung jam sinar masuk sepanjang hari</button>`;
  }
  if (!r) { $("#cards").innerHTML = card("…", "", "Menghitung matahari", "memuat model & iklim"); return; }
  const lit = r.lit || { levels: [0, 0], per: {} }, top = Object.entries(lit.per).sort((a, b) => b[1] - a[1])[0];
  setTitle({ title: `Sun Study ${(S.data.settings.title || "").replace(/^\d+\s*·\s*/, "")}`, rows: [["Waktu", hh], ["Tanggal", s.doyLabel || ""], ["Matahari", r.alt > 0 ? `tinggi ${fmt(r.alt, 0)}° · azimut ${fmt(r.az, 0)}°` : "di bawah cakrawala"]] });
  $("#cards").innerHTML = [card(r.alt > 0 ? fmt(r.alt, 0) + "°" : "–", "", "Ketinggian matahari " + hh, r.alt > 0 ? `azimut ${fmt(r.az, 0)}°` : "di bawah cakrawala"),
    ...lit.levels.map((a, i) => card(fmt(a, 1), "m²", `Sinar masuk Lt.${i + 1}`, "lantai terkena sinar langsung", a > 4 ? "warn" : "")),
    card(top ? esc(top[0].replace(/^Lt\.\d · /, "")) : "–", "", "Ruang paling tersinari", top ? `${fmt(top[1], 1)} m² pukul ${hh}` : "tidak ada sinar masuk", top ? "warn" : "ok")].join("");
  setVerdict(r.alt <= 0 ? `Pukul ${hh} matahari di bawah cakrawala.` : top ? `Pukul ${hh} sinar matahari langsung masuk ke <b>${esc(top[0])}</b> (${fmt(top[1], 1)} m² lantai).` : `Pukul ${hh} tidak ada sinar langsung yang masuk ke ruang.`, r.alt <= 0 ? "" : top ? "warn" : "ok");
  $("#find-card").hidden = false;
  $("#findings").innerHTML = fnd(top ? `Sinar langsung masuk ke ${top[0]}` : `Tidak ada sinar langsung masuk pukul ${hh}`, top ? "Bidang kuning = lantai terkena sinar; garis oranye = berkas yang menembus kaca. Geser jam / ▶ untuk melihat polanya." : "Geser jam ke pagi/sore: sinar rendah lebih mudah masuk lewat bukaan.", top ? "warn" : "ok") +
    fnd(s.neigh ? `Bayangan tetangga ${s.neigh} m aktif` : "Bangunan tetangga belum aktif", s.neigh ? "Massa kiri, kanan & belakang ikut membayangi." : "Kawasan padat 2–3 lantai: aktifkan slider tetangga (±6–9 m) supaya bayangan realistis.", s.neigh ? "ok" : "warn");
  if (s.daily) renderTable(["Ruang", "Sinar masuk", "Rentang", "Luas maks"], Object.entries(s.daily).sort((a, b) => b[1].h - a[1].h).map(([k, v]) => [k, v.h + " jam", v.from ? v.from + "–" + v.to : "–", fmt(v.max, 1) + " m²"]));
  else renderTable(["Ruang", "Sinar masuk sekarang"], Object.entries(lit.per).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, fmt(v, 1) + " m²"]));
  $("#method-box").textContent = "Posisi matahari NOAA dari koordinat site. Bayangan shadow map real-time dari geometri model (kaca tidak membayangi). Sinar masuk: ray tracing dari tiap titik lantai (grid 22 cm, semua lantai) ke arah matahari — kuning bila tidak terhalang benda padat. Berkas oranye: sinar dari matahari yang menembus kaca sampai mengenai permukaan.";
  $("#detail").innerHTML = "";
}
async function sunDaily() {
  toast("Menghitung sinar masuk 06:00–18:00…"); const out = {};
  const [doy] = await sunDoy(), Z = await zonesCached();
  for (let h = 6; h <= 18; h += 0.5) { const v = gl.sunPos(doy, h); if (v.alt <= 0) continue; const r = gl.computePatches(true, gl.sunVec(v.az, v.alt), Z ? (p, li) => { const x = roomAt(Z, li, p.x, p.y); return x ? x.name : null; } : null);
    for (const [k, a] of Object.entries(r.per)) { const o = out[k] || (out[k] = { h: 0, from: null, to: null, max: 0 }); if (a > 0.2) { o.h += 0.5; const t = `${Math.floor(h)}:${h % 1 ? "30" : "00"}`; o.from = o.from || t; o.to = t; } o.max = Math.max(o.max, a); } await new Promise((r) => setTimeout(r, 0)); }
  S.sun.daily = out; await updateSun(); $("#table-card").open = true; toast("Selesai");
}
setInterval(() => { if (!S.time.play || S.step !== "analysis" || !TIMED.has(S.tab) || sunBusy) return; const st = S.tab === "sun" ? 0.25 : 1; let h = S.time.hour + st; if (h > (S.tab === "sun" ? 18.5 : 20)) h = S.tab === "sun" ? 5.5 : 6; setTime({ hour: h }); }, 600);

// ---------------------------------------------------------------- Lokasi & EPW
function km(a, b, c, d) { const dl = (c - a) * Math.PI / 180, dn = (d - b) * Math.PI / 180, x = Math.sin(dl / 2) ** 2 + Math.cos(a * Math.PI / 180) * Math.cos(c * Math.PI / 180) * Math.sin(dn / 2) ** 2; return 2 * 6371 * Math.asin(Math.sqrt(x)); }
function parseCoord(t) { const m = String(t).replace(/[°NSEW]/g, "").match(/(-?\d+(?:\.\d+)?)\s*[,; ]\s*(-?\d+(?:\.\d+)?)/); if (!m) return null; const a = +m[1], b = +m[2]; return Math.abs(a) <= 90 && Math.abs(b) <= 180 ? [a, b] : null; }
function stationOfFile(file) { for (const s of S.data.epw_catalog || []) for (const p of s.periods || []) if (p.file === file) return { s, p }; return null; }
const fmt6 = (x) => (+x).toFixed(6);
function renderSite() {
  const st = S.data.settings || {}, cat = S.data.epw_catalog || [], lat = st.lat ?? -6.2, lon = st.lon ?? 106.8, elev = st.elev === "" || st.elev == null ? null : +st.elev;
  const cur = stationOfFile(st.epw), have = new Set((S.data.epw_files || []).map((f) => f.file || f));
  const list = cat.map((s) => ({ s, km: km(lat, lon, s.lat, s.lon) })).sort((a, b) => a.km - b.km).filter((x) => !S.epwQ || (x.s.name + " " + x.s.prov).toLowerCase().includes(S.epwQ.toLowerCase())).slice(0, S.epwQ ? 30 : 10);
  const near = list[0], sel = cur ? { s: cur.s, km: km(lat, lon, cur.s.lat, cur.s.lon) } : null;
  const de = sel && elev != null && sel.s.elev ? sel.s.elev - elev : null;
  const warn = !sel ? ["note-warn", "Belum ada EPW katalog dipilih. Stasiun terdekat: " + (near ? near.s.name + " (" + fmt(near.km, 0) + " km)" : "–")] : sel.km > 50 ? ["note-warn", `Stasiun ${fmt(sel.km, 0)} km dari site — cek apakah iklimnya mewakili.`]
    : de != null && Math.abs(de) > 100 ? ["note-warn", `Selisih elevasi ${fmt(Math.abs(de), 0)} m → suhu site ±${fmt(Math.abs(de) * 0.0065, 1)} °C ${de > 0 ? "lebih hangat" : "lebih sejuk"}; dikoreksi otomatis (lapse rate 6,5 K/km).`]
    : ["note-info", `${sel.s.name} ${fmt(sel.km, 0)} km dari site${elev == null ? ". Isi elevasi site untuk cek selisih ketinggian." : ", elevasi sebanding."}`];
  const focused = document.activeElement && document.activeElement.id === "s-coord", coordTxt = focused ? $("#s-coord").value : `${fmt6(lat)}, ${fmt6(lon)}`, coordOk = parseCoord(coordTxt);
  const cmp = Object.keys(S.cmp).map((w) => cat.find((s) => s.wmo === w)).filter(Boolean), cols = ["#0071e3", "#ff9f0a", "#34c759"], MX = (m) => 26 + m * 26, TY = (v) => 8 + (31 - v) * 10;
  $("#sheet").hidden = false;
  $("#sheet").innerHTML = `<div class="ctl-head"><p class="h3">Lokasi site</p><button class="pill" data-close-sheet="1">Selesai</button></div>
    <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#6e6e73">Koordinat — tempel langsung dari Google Maps<input id="s-coord" type="text" value="${esc(coordTxt)}" placeholder="-6.513510, 106.809279" style="font-size:16px;font-variant-numeric:tabular-nums"></label>
    <div class="${coordOk ? "note-ok" : "note-bad"}" id="s-coord-msg">${coordOk ? `✓ Lintang ${fmt6(coordOk[0])} · bujur ${fmt6(coordOk[1])}` : "Format tidak dikenali. Contoh: -6.513510, 106.809279"}</div>
    <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
      <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#6e6e73">Elevasi site (m dpl, opsional)<input id="s-elev" type="number" value="${elev ?? ""}" placeholder="mis. 250"></label>
      <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:#6e6e73">Utara sejati <b id="s-nv" style="color:#1d1d1f">${fmt(st.north ?? 90, 0)}°</b><input id="s-north" type="range" min="0" max="359" step="1" value="${st.north ?? 90}" style="height:40px;accent-color:#0071e3"></label>
    </div>
    <label class="tog"><input type="checkbox" id="s-nok" ${st.north_ok ? "checked" : ""}>Arah utara sudah dicek terhadap denah / citra</label>
    <p class="muted" style="margin:0">Klik peta di kanan untuk memindah pin. Putar arah utara sampai kotak tapak (biru) sejajar kavling di citra satelit.</p>
    <div class="ctl-head" style="margin-top:6px"><p class="h3">File iklim (EPW)</p><span class="muted">${cat.length} stasiun TMYx · climate.onebuilding.org</span></div>
    <input id="s-q" type="text" value="${esc(S.epwQ)}" placeholder="Cari stasiun / provinsi">
    <div class="${warn[0]}">${esc(warn[1])}</div>
    <div class="st-list">${list.map((x, i) => { const s = x.s, d = elev == null || !s.elev ? null : s.elev - elev, isSel = sel && sel.s.wmo === s.wmo, per = S.periods[s.wmo] || (isSel ? cur.p.label : s.periods[0].label), pf = (s.periods.find((p) => p.label === per) || s.periods[0]).file;
      const tag = isSel ? '<span class="tag sel">Dipakai</span>' : i === 0 && !S.epwQ ? '<span class="tag near">Terdekat</span>' : x.km > 50 || (d != null && Math.abs(d) > 100) ? '<span class="tag far">Jauh</span>' : "";
      const used = isSel && cur.p.label === per;
      return `<div class="st-item ${isSel ? "sel" : ""}"><div class="t"><b>${esc(s.name)}</b>${tag}</div>
        <div class="muted">${esc(s.prov)} · ${fmt(x.km, 0)} km · ${s.elev ? `elevasi ${fmt(s.elev, 0)} m${d != null ? ` (Δ ${d > 0 ? "+" : ""}${fmt(d, 0)} m)` : ""}` : "elevasi tidak tercatat"} · T rata ${fmt(s.t.reduce((a, b) => a + b, 0) / 12, 1)} °C</div>
        <div class="line"><select data-per="${s.wmo}" style="width:auto;min-height:36px">${s.periods.map((p) => `<option ${p.label === per ? "selected" : ""}>${p.label}</option>`).join("")}</select>
        <button class="${used ? "pill on" : "btn"}" data-use="${s.wmo}">${used ? "✓ Dipakai" : have.has(pf) ? "Pakai" : "Unduh & pakai"}</button>
        <label class="tog"><input type="checkbox" data-cmp="${s.wmo}" ${S.cmp[s.wmo] ? "checked" : ""}>Bandingkan</label></div></div>`; }).join("")}</div>
    ${cmp.length ? `<div style="background:#fafafa;border-radius:12px;padding:10px"><div class="muted">Suhu rata-rata bulanan (°C, garis) & radiasi (kWh/m²·hari, batang)</div>
      <svg viewBox="0 0 340 150" style="width:100%;height:auto">${cmp.map((s, i) => s.g.map((v, m) => `<rect x="${MX(m) - 9 + i * 6}" y="${132 - v / 7 * 40}" width="5" height="${v / 7 * 40}" fill="${cols[i]}55"/>`).join("")).join("")}
      ${cmp.map((s, i) => `<polyline fill="none" stroke="${cols[i]}" stroke-width="2.2" points="${s.t.map((v, m) => MX(m) + "," + TY(v)).join(" ")}"/>`).join("")}
      ${"JFMAMJJASOND".split("").map((l, m) => `<text x="${MX(m) - 3}" y="146" font-size="9" fill="#86868b">${l}</text>`).join("")}${[31, 26, 21].map((v) => `<text x="0" y="${TY(v) + 3}" font-size="9" fill="#86868b">${v}°</text>`).join("")}</svg>
      <div class="line">${cmp.map((s, i) => `<span style="color:${cols[i]};font-size:12px">━ ${esc(s.name)} (${fmt(km(lat, lon, s.lat, s.lon), 0)} km)</span>`).join("")}</div></div>` : ""}
    <p class="muted" style="margin:0">Punya EPW sendiri (mis. EPW Tangsel)? Taruh file .epw di folder <code>_serasa_env/epw/</code>, lalu pilih di bawah.</p>
    ${(S.data.epw_files || []).map((f) => f.file || f).filter((f) => !stationOfFile(f)).map((f) => `<div class="st-item ${st.epw === f ? "sel" : ""}"><div class="t"><b>${esc(f)}</b>${st.epw === f ? '<span class="tag sel">Dipakai</span>' : ""}</div><div class="line"><button class="btn" data-usefile="${esc(f)}">Pakai</button></div></div>`).join("")}`;
  if (focused) { const n = $("#s-coord"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }
}
let saveT; function saveSettings(o, rerender = true) { Object.assign(S.data.settings, o); clearTimeout(saveT); saveT = setTimeout(async () => { try { await api("/api/settings", o); } catch (e) { toast("Gagal simpan: " + e.message, "err"); } S.engines = {}; S.sun.res = null; await loadProject(); if (S.tab === "sun") updateSun(); }, 500); if (rerender) render(); }

// ---------------------------------------------------------------- peta (tile lewat server lokal)
function tileXY(lat, lon, z) { const n = 2 ** z; return [(lon + 180) / 360 * n, (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n]; }
function untile(x, y, z) { const n = 2 ** z; return [Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI, x / n * 360 - 180]; }
function renderMap() {
  const st = S.data.settings || {}, lat = st.lat ?? -6.2, lon = st.lon ?? 106.8, el = $("#map");
  if (!S.map) { const [x, y] = tileXY(lat, lon, 19); S.map = { z: 19, cx: x, cy: y, layer: "sat" }; }
  const M = S.map, W = el.clientWidth, H = el.clientHeight; if (!W) return;
  const z = M.z, n = 2 ** z, x0 = M.cx - W / 512, y0 = M.cy - H / 512, tiles = [];
  for (let tx = Math.floor(x0); tx < x0 + W / 256 + 1; tx++) for (let ty = Math.floor(y0); ty < y0 + H / 256 + 1; ty++) { if (ty < 0 || ty >= n) continue; const wx = ((tx % n) + n) % n;
    tiles.push(`<img src="/api/tile/${M.layer}/${z}/${wx}/${ty}" style="left:${(tx - x0) * 256}px;top:${(ty - y0) * 256}px" alt="" draggable="false">`); }
  const P = (la, lo) => { const [a, b] = tileXY(la, lo, z); return [(a - x0) * 256, (b - y0) * 256]; }, [px, py] = P(lat, lon);
  const mpp = 156543.03 * Math.cos(lat * Math.PI / 180) / n, b = gl.box, bw = b ? b.max.x - b.min.x : 9.6, bh = b ? b.max.y - b.min.y : 14.7, brg = 90 - (st.north ?? 90);
  const cat = S.data.epw_catalog || [], cur = stationOfFile(st.epw);
  const stns = z <= 13 ? cat.map((s) => { const [sx, sy] = P(s.lat, s.lon); if (sx < -20 || sy < -20 || sx > W + 20 || sy > H + 20) return ""; const isSel = cur && cur.s.wmo === s.wmo;
    return `<button class="stn ${isSel ? "sel" : z >= 9 ? "lb" : ""}" style="left:${sx}px;top:${sy}px" data-use="${s.wmo}" title="${esc(s.name)} · ${fmt(km(lat, lon, s.lat, s.lon), 0)} km">${isSel || z >= 9 ? esc(s.name.split(" ")[0]) : ""}</button>`; }).join("") : "";
  el.innerHTML = `<div class="tiles">${tiles.join("")}</div>${stns}
    ${z >= 16 ? `<div class="foot" style="left:${px - bw / mpp / 2}px;top:${py - bh / mpp / 2}px;width:${bw / mpp}px;height:${bh / mpp}px;transform:rotate(${brg}deg)"></div>` : ""}
    <div class="pin" style="left:${px}px;top:${py}px"></div>
    <div class="mlayer"><button data-ml="sat" class="${M.layer === "sat" ? "on" : ""}">Satelit</button><button data-ml="osm" class="${M.layer === "osm" ? "on" : ""}">Peta</button><button data-mz="9">Wilayah</button><button data-mz="19">Site</button></div>
    <div class="mctl"><button data-mzd="1" aria-label="Perbesar">+</button><button data-mzd="-1" aria-label="Perkecil">−</button></div>
    <div class="mnote">${z >= 16 ? "Kotak biru = tapak model (sumbu +Y model). Putar arah utara sampai sejajar kavling." : "Titik oranye = stasiun EPW (klik untuk memakai) · biru = dipakai · klik peta = pindah pin"}</div>
    <div class="attr">${M.layer === "sat" ? "Citra © Esri, Maxar, Earthstar Geographics" : "© OpenStreetMap contributors"}</div>`;
}
(function mapInput() {
  let drag = null;
  document.addEventListener("pointerdown", (e) => { if (!e.target.closest("#map") || e.target.closest("button")) return; drag = { x: e.clientX, y: e.clientY, m: 0 }; });
  document.addEventListener("pointermove", (e) => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.m += Math.abs(dx) + Math.abs(dy); if (drag.m > 3) { S.map.cx -= dx / 256; S.map.cy -= dy / 256; renderMap(); } });
  document.addEventListener("pointerup", (e) => { if (!drag) return; const was = drag; drag = null; if (was.m > 3) return; const r = $("#map").getBoundingClientRect(), M = S.map, x = M.cx + (e.clientX - r.left - r.width / 2) / 256, y = M.cy + (e.clientY - r.top - r.height / 2) / 256, [la, lo] = untile(x, y, M.z);
    saveSettings({ lat: +la.toFixed(6), lon: +lo.toFixed(6) }); });
  document.addEventListener("wheel", (e) => { if (!e.target.closest("#map")) return; e.preventDefault(); zoomMap(e.deltaY < 0 ? 1 : -1); }, { passive: false });
})();
function zoomMap(d) { const M = S.map, z = Math.max(5, Math.min(19, M.z + d)), f = 2 ** (z - M.z); M.cx *= f; M.cy *= f; M.z = z; renderMap(); }
async function useStation(wmo) {
  const s = (S.data.epw_catalog || []).find((x) => x.wmo === wmo); if (!s) return; const per = S.periods[wmo] || s.periods[0].label, p = s.periods.find((q) => q.label === per) || s.periods[0];
  if (!(S.data.epw_files || []).some((f) => (f.file || f) === p.file)) { toast("Mengunduh EPW " + s.name + " " + p.label + "…"); try { const r = await api("/api/epw_fetch", { url: p.url }); if (r.file) p.file = r.file; } catch (e) { toast("Gagal unduh: " + e.message, "err"); return; } }
  saveSettings({ epw: p.file, epw_elev: s.elev || null }); toast("EPW dipakai: " + s.name + " · " + p.label);
}

// ---------------------------------------------------------------- tab & mesin
async function openTab(id) {
  const prev = S.engines[S.tab]; if (prev && prev.close && S.tab !== id) { try { prev.close(); } catch {} }
  if (S.tab !== id) { gl.setResult(null); S.legend = null; gl.setWind(null); gl.overlay3d = true; S.windStats = null; setLabels([]); S.title = null; report(""); renderTitle(); $("#advctl").innerHTML = ""; $("#rows").innerHTML = ""; $("#thead").innerHTML = ""; $("#method-box").textContent = ""; setVerdict(null);
    setDisplay(["thermal", "daylight", "wind"].includes(id) ? "transparent" : "material", true); }
  S.tab = id; S.sel = null; gl.highlight(null);
  const sun = id === "sun"; gl.patch.visible = sun && S.sun.patches; gl.gRays.visible = sun; gl.gPath.visible = sun; gl.dirty = true;
  if (id === "klasifikasi") { S.step = "setup"; gl.setMode("status"); render(); return; }
  S.step = "analysis";
  gl.setMode("material");
  if (sun) { $("#detail").innerHTML = ""; syncSunTime(); render(); updateSun(); return; }
  if (!S.engines[id]) { try { const mod = await import(`/engine/${id}.js`); S.engines[id] = mod.create(ctxOf()); } catch (e) { console.error(e); toast("Modul " + id + " gagal dimuat", "err"); S.engines[id] = null; } }
  $("#detail").innerHTML = ""; render();
  const eng = S.engines[id]; if (eng && eng.open) { try { eng.open(); } catch (e) { console.error(e); } }
}

// ---------------------------------------------------------------- langkah 1: Siapkan
function checks() {
  const st = S.data.settings || {}, E = S.data.elements, need = E.filter(needConf).length, done = E.filter((e) => relevant(e) && e.conf === "user").length;
  const stn = stationOfFile(st.epw), Z = Zc && Zc.Z, rooms = Z ? Z.levels.flatMap((L) => L.rooms) : [], named = rooms.filter((r) => (st.room_names || {})[r.id]).length;
  const custom = Object.keys(st.constructions || {}).length;
  return [
    { k: "site", t: "Lokasi & arah utara", v: `${fmt(st.lat, 4)}, ${fmt(st.lon, 4)} · utara ${fmt(st.north ?? 90, 0)}°${st.north_ok ? "" : " · belum dicek"}`, st: st.north_ok ? "ok" : "warn" },
    { k: "epw", t: "Data iklim (EPW)", v: stn ? `${stn.s.name} · ${stn.p.label} · ${fmt(km(st.lat, st.lon, stn.s.lat, stn.s.lon), 0)} km` : st.epw || "belum dipilih", st: st.epw ? "ok" : "todo" },
    { k: "elemen", t: "Elemen bangunan", v: `${done} dari ${need + done} elemen penting dikonfirmasi`, st: need ? "warn" : "ok" },
    { k: "cons", t: "Konstruksi dinding, atap, kaca", v: custom ? `${custom} kelas disesuaikan` : "default library (bisa diubah)", st: "ok" },
    { k: "rooms", t: "Nama ruang", v: rooms.length ? `${rooms.length} ruang · ${named} sesuai denah` : "mendeteksi ruang…", st: rooms.length && named === rooms.length ? "ok" : "warn" },
  ];
}
function renderSetup(ck) {
  $("#checklist").innerHTML = `<p class="h3">Sebelum analisis</p>` + ck.map((c) => `<div class="ck" data-ck="${c.k}" role="button" tabindex="0"><span class="st ${c.st}">${c.st === "ok" ? "✓" : c.st === "warn" ? "!" : "·"}</span><span><b>${esc(c.t)}</b><small>${esc(c.v)}</small></span><span class="go">Ubah ›</span></div>`).join("")
    + `<button class="btn ck-cta" data-step="analysis">Lanjut ke analisis →</button>`;
  if (S.setupSub === "elemen") renderClass(); else if (S.setupSub === "rooms") renderRooms(); else $("#setup-sub").hidden = true;
}
function openCheck(k) {
  S.setupSub = null; $("#setup-sub").hidden = true;
  if (k === "site" || k === "epw") { S.sheet = "site"; S.view = "map"; return render(); }
  S.sheet = null; $("#sheet").hidden = true; if (S.view === "map") S.view = "3d";
  if (k === "cons") { render(); return consModal(); }
  if (k === "elemen") { S.setupSub = "elemen"; S.tab = "klasifikasi"; gl.setMode("status"); return render(); }
  if (k === "rooms") { S.setupSub = "rooms"; S.view = "plan"; roomNameLabels(); return render(); }
}
function goStep(st) {
  if (st === S.step) return; S.step = st; S.sheet = null; $("#sheet").hidden = true; S.setupSub = null; if (S.view === "map") S.view = "3d";
  if (st === "analysis") { const t = S.lastTab || "sun"; S.tab = "klasifikasi"; return openTab(t); }
  const prev = S.engines[S.tab]; if (prev && prev.close) { try { prev.close(); } catch {} }
  if (S.tab !== "klasifikasi") S.lastTab = S.tab;
  S.tab = "klasifikasi"; gl.setResult(null); gl.setWind(null); setLabels([]); S.legend = null; S.title = null; gl.patch.visible = gl.gRays.visible = gl.gPath.visible = false; gl.setMode("material"); render();
}
function roomNameLabels() { const Z = Zc && Zc.Z; if (!Z) return; setLabels(Z.levels.flatMap((L, li) => L.rooms.map((r) => ({ p: [r.cx, r.cy, r.z + 0.1], t: r.name.replace(/^Lt\.\d · /, ""), v: fmt(r.area, 1) + " m²", key: r.id, level: li })))); }
function renderRooms() {
  const Z = Zc && Zc.Z, el = $("#setup-sub"); el.hidden = false; if (!Z) { el.innerHTML = `<p class="muted">Mendeteksi ruang…</p>`; zonesCached().then(() => { roomNameLabels(); render(); }); return; }
  el.innerHTML = `<div class="ctl-head"><p class="h3">Nama ruang</p><button class="pill" data-sub="">Selesai</button></div>
    <p class="muted" style="margin:0">Ruang dideteksi otomatis dari potongan denah. Samakan namanya dengan denah — nama ini dipakai di label, tabel & PNG. Arahkan kursor ke denah untuk melihat ruangnya.</p>
    <div class="roomlist">${Z.levels.map((L, li) => L.rooms.map((r) => `<div class="rr"><span>Lt.${li + 1}</span><input data-rname="${esc(r.id)}" value="${esc(r.name.replace(/^Lt\.\d · /, ""))}" aria-label="Nama ruang"><em>${fmt(r.area, 1)} m²</em></div>`).join("")).join("")}</div>`;
}

// ---------------------------------------------------------------- timeline jam & tanggal (dipakai Matahari, Permukaan, Operative)
const TDAYS = [["design", "Hari desain"], ["mar", "21 Mar"], ["jun", "21 Jun"], ["sep", "21 Sep"], ["des", "21 Des"]];
function hhmm(h) { return `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round((h % 1) * 60)).padStart(2, "0")}`; }
function renderTimeline() {
  const el = $("#timeline"), on = S.step === "analysis" && TIMED.has(S.tab) && S.view !== "map"; el.hidden = !on; if (!on) return layoutBottom();
  const t = S.time, sun = S.tab === "sun", step = sun ? 0.25 : 1;
  if (document.activeElement && document.activeElement.id === "tl-h") { $("#tl-time").textContent = hhmm(t.hour); return; }
  el.innerHTML = `<div class="days">${TDAYS.map(([k, l]) => `<button data-tday="${k}" class="${t.day === k ? "on" : ""}">${l}</button>`).join("")}</div>
    <button class="tl-play" id="tl-play" aria-label="${t.play ? "Jeda" : "Putar"}">${t.play ? "❚❚" : "▶"}</button>
    <div class="tl-track"><input type="range" id="tl-h" min="0" max="${24 - step}" step="${step}" value="${t.hour}" aria-label="Jam"><div class="tl-ticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
    <span class="tl-time" id="tl-time">${hhmm(t.hour)}</span>`;
  layoutBottom();
}
function syncSunTime() { S.sun.day = S.time.day; S.sun.hour = S.time.hour; }
function setTime(o) {
  const dayChanged = "day" in o && o.day !== S.time.day; Object.assign(S.time, o); if (S.tab !== "sun") S.time.hour = Math.round(S.time.hour);
  syncSunTime(); if (dayChanged) S.sun.daily = null; renderTimeline();
  if (S.tab === "sun") return updateSun();
  const eng = S.engines[S.tab]; if (eng && eng.onTime) eng.onTime(S.time, dayChanged);
}
function layoutBottom() {
  const bb = $("#bottombar"), empty = $("#timeline").hidden && $("#legend").hidden; bb.classList.toggle("empty", empty);
  const off = empty ? 12 : bb.offsetHeight + 22; $("#titleblock").style.bottom = off + "px"; $("#ruler").style.bottom = off + "px";
}

// ---------------------------------------------------------------- penggaris tinggi potong (kanan)
function renderRuler() {
  const el = $("#rtrack"); if ($("#ruler").hidden || !gl.box) return; const zmax = Math.ceil(gl.box.max.z), Y = (z) => (1 - z / zmax) * 100;
  const lv = gl.levelZ.map((z, i) => `<div class="lvl ${S.level === i + 1 ? "on" : ""}" data-rl="${i + 1}" style="top:${Y(z)}%"><span>Lt.${i + 1} +${fmt(z, 2)}</span></div>`).join("");
  el.innerHTML = `<div class="rt-title">Potong</div>${lv}<div class="lvl" style="top:${Y(gl.box.max.z)}%"><span>Atap</span></div><div class="hdl" id="rhdl" style="top:${Y(gl.cutZ())}%">+${fmt(gl.cutH, 2)}</div>`;
}
(function rulerDrag() {
  let on = false;
  const setZ = (e) => { const r = $("#rtrack").getBoundingClientRect(), zmax = Math.ceil(gl.box.max.z), z = Math.max(0.2, Math.min(zmax - 0.1, (1 - (e.clientY - r.top) / r.height) * zmax));
    const lv = z >= gl.levelZ[1] ? 2 : 1; gl.cutH = z - gl.levelZ[lv - 1]; if (lv !== S.level) { S.level = lv; gl.level = lv; document.querySelectorAll("[data-level]").forEach((b) => b.classList.toggle("on", +b.dataset.level === lv)); }
    $("#sl-a").textContent = S.view === "section" ? `Denah Lt.${S.level}` : "3D"; if (S.view !== "section") $("#sl-b").textContent = `Denah Lt.${S.level}`; gl.dirty = true; renderRuler(); };
  document.addEventListener("pointerdown", (e) => { const l = e.target.closest("[data-rl]"); if (l) { S.level = +l.dataset.rl; gl.cutH = 1.25; return applyView(); } if (e.target.closest("#rtrack")) { on = true; setZ(e); e.preventDefault(); } });
  document.addEventListener("pointermove", (e) => { if (on) setZ(e); });
  document.addEventListener("pointerup", () => (on = false));
})();

// ---------------------------------------------------------------- garis potongan A–A (denah) + label di potongan
function updateSecLabels() {
  const Z = Zc && Zc.Z; if (!Z || !gl.box || S.view !== "section") { gl.secLabels = []; return; }
  const s = gl.sec, d = [Math.cos(s.a), Math.sin(s.a)], b = gl.box, Lh = Math.hypot(b.max.x - b.min.x, b.max.y - b.min.y) / 2 + 1, out = [], src = new Map((gl.labels || []).filter((l) => l.key).map((l) => [l.key, l]));
  Z.levels.forEach((L, li) => { const runs = new Map();
    for (let t = -Lh; t <= Lh; t += 0.1) { const r = roomAt(Z, li, s.x + d[0] * t, s.y + d[1] * t); if (!r) continue; const q = runs.get(r.id) || { r, a: t, b: t, n: 0 }; q.b = t; q.n++; runs.set(r.id, q); }
    for (const q of runs.values()) { if (q.n < 4) continue; const tm = (q.a + q.b) / 2, l = src.get(q.r.id);
      out.push({ p: [s.x + d[0] * tm, s.y + d[1] * tm, L.z + 1.3], t: q.r.name.replace(/^Lt\.\d · /, ""), v: l ? l.v : undefined, c: l ? l.c : undefined, key: q.r.id }); }
    out.push({ p: [s.x - d[0] * (Lh - 0.6), s.y - d[1] * (Lh - 0.6), L.z + 0.15], t: `Lt.${li + 1} +${fmt(L.z, 2)}`, k: "lvl" }); });
  gl.secLabels = out; gl.dirty = true;
}
function drawSecUI() {
  const svg = $("#secsvg"), plan = (gl.panes || []).find((p) => p.type === "plan");
  if (!plan || !gl.box || S.view === "map" || !(S.view === "section" || gl.sec3d)) { if (svg.innerHTML) svg.innerHTML = ""; return; }
  const s = gl.sec, b = gl.box, Lh = Math.hypot(b.max.x - b.min.x, b.max.y - b.min.y) / 2 + 1, d = [Math.cos(s.a), Math.sin(s.a)], n = [-Math.sin(s.a), Math.cos(s.a)];
  const A = gl.planScreen(s.x - d[0] * Lh, s.y - d[1] * Lh), B = gl.planScreen(s.x + d[0] * Lh, s.y + d[1] * Lh), C = gl.planScreen(s.x, s.y), ns = [n[0], -n[1]];
  const arrow = (P) => { const tip = [P[0] + ns[0] * 22, P[1] + ns[1] * 22], l = [P[0] - ns[1] * 7 + ns[0] * 8, P[1] + ns[0] * 7 + ns[1] * 8], r = [P[0] + ns[1] * 7 + ns[0] * 8, P[1] - ns[0] * 7 + ns[1] * 8];
    return `<polygon class="sarrow" data-sh="flip" points="${tip.join(",")} ${l.join(",")} ${r.join(",")}"><title>Klik untuk membalik arah pandang</title></polygon>`; };
  const html = `<defs><clipPath id="secclip"><rect x="${plan.x}" y="0" width="${plan.w}" height="100%"/></clipPath></defs><g clip-path="url(#secclip)">
    <line class="sline" x1="${A[0]}" y1="${A[1]}" x2="${B[0]}" y2="${B[1]}"/>${arrow(A)}${arrow(B)}
    <text x="${A[0] - d[0] * 14 - 4}" y="${A[1] + d[1] * 14 + 4}">A</text><text x="${B[0] + d[0] * 14 - 4}" y="${B[1] - d[1] * 14 + 4}">A</text>
    <circle class="sh" data-sh="rotA" cx="${A[0]}" cy="${A[1]}" r="7"><title>Seret untuk memutar</title></circle><circle class="sh" data-sh="rotB" cx="${B[0]}" cy="${B[1]}" r="7"><title>Seret untuk memutar</title></circle>
    <circle class="sc" data-sh="move" cx="${C[0]}" cy="${C[1]}" r="8"><title>Seret untuk memindah garis potong</title></circle></g>`;
  if (svg._h !== html) { svg.innerHTML = html; svg._h = html; }
}
(function secDrag() {
  let mode = null, off = null, t0 = 0;
  document.addEventListener("pointerdown", (e) => { const h = e.target.closest && e.target.closest("[data-sh]"); if (!h) return; mode = h.dataset.sh; t0 = Date.now(); e.preventDefault(); e.stopPropagation();
    const w = gl.planWorld(e); off = w ? { x: gl.sec.x - w.x, y: gl.sec.y - w.y } : { x: 0, y: 0 }; }, true);
  document.addEventListener("pointermove", (e) => { if (!mode || mode === "flip") return; const w = gl.planWorld(e); if (!w) return; const s = gl.sec;
    if (mode === "move") { s.x = w.x + off.x; s.y = w.y + off.y; }
    else { let a = Math.atan2(w.y - s.y, w.x - s.x) + (mode === "rotA" ? Math.PI : 0); if (!e.shiftKey) { const q = Math.PI / 12, sn = Math.round(a / q) * q; if (Math.abs(sn - a) < 0.05) a = sn; } s.a = a; }
    gl.dirty = true; clearTimeout(secT); secT = setTimeout(updateSecLabels, 120); });
  document.addEventListener("pointerup", () => { if (mode === "flip" && Date.now() - t0 < 400) { gl.sec.a += Math.PI; gl.dirty = true; updateSecLabels(); } mode = null; });
})();
let secT;

// ---------------------------------------------------------------- toast, modal & event
let tt; function toast(t, cls = "") { const el = $("#toast"); el.textContent = t; el.className = "toast show " + cls; clearTimeout(tt); tt = setTimeout(() => (el.className = "toast"), 2600); }
function modal(html) { const m = $("#modal"); m.innerHTML = `<div class="sheet">${html}</div>`; m.hidden = false; }
function closeModal() { $("#modal").hidden = true; }
function consModal() {
  const lib = S.data.constructions, st = S.data.settings || {}, map = { ...(lib.defaults || {}), ...(st.constructions || {}) };
  const used = [...new Set(S.data.elements.map((e) => e.cls))].filter((k) => ["opaque", "glass", "screen"].includes(CLASSES[k]?.grp));
  const opts = (k) => { const c = CLASSES[k], src = c.grp === "glass" ? lib.glazing : c.grp === "screen" ? lib.screens : Object.fromEntries(Object.entries(lib.opaque).filter(([, v]) => !c.cons || v.group === c.cons || (c.cons === "dinding" && v.group === "pintu")));
    return Object.entries(src || {}).map(([id, v]) => { const p = consProps(lib, id, c.cons === "atap" ? "roof" : "wall"); const tag = p.kind === "glass" ? `U ${fmt(p.U, 1)} · SHGC ${fmt(p.SHGC, 2)} · VLT ${fmt(p.VLT, 2)}` : p.kind === "screen" ? `porositas ${Math.round(p.porosity * 100)}%` : `U ${fmt(p.U, 2)} · ${fmt(p.mass, 0)} kg/m²`;
      return `<option value="${id}" ${map[k] === id ? "selected" : ""}>${esc(v.label)} — ${tag}</option>`; }).join(""); };
  modal(`<div class="sh-head"><div><b>Konstruksi per kelas elemen</b><span class="muted">Default untuk semua elemen di kelas itu</span></div><button class="x" data-close>×</button></div>
    <div class="sh-body">${used.map((k) => `<label class="fld"><span><i class="dot-k" style="background:${CLASSES[k].color}"></i>${CLASSES[k].label}</span><select class="sel" data-cons="${k}">${opts(k)}</select></label>`).join("")}</div>
    <div class="sh-foot"><span></span><div class="actions"><button class="btn ghost" data-close>Batal</button><button class="btn" id="c-save">Simpan</button></div></div>`);
  $("#c-save").onclick = async () => { const c = {}; document.querySelectorAll("[data-cons]").forEach((s) => (c[s.dataset.cons] = s.value)); await api("/api/settings", { constructions: c }); closeModal(); S.engines = {}; toast("Konstruksi disimpan"); loadProject(); };
}
function notesModal() {
  const cm = (S.data.comments || []).slice().reverse();
  modal(`<div class="sh-head"><div><b>Catatan untuk agen</b><span class="muted">Agen membaca catatan terbuka, mengerjakannya, lalu menandai selesai</span></div><button class="x" data-close>×</button></div>
    <div class="sh-body">${cm.map((x) => `<div class="note ${x.status === "done" ? "done" : ""}"><div class="nt muted">#${x.id} · ${esc(x.at)} · ${esc(x.ctx?.name || x.eid || "umum")} · ${x.status === "done" ? "selesai" : "terbuka"}</div>${esc(x.text)}${x.reply ? `<div class="hint">↳ ${esc(x.reply)}</div>` : ""}</div>`).join("") || `<p class="muted">Belum ada catatan.</p>`}
    <textarea id="n-gen" rows="3" placeholder="Catatan umum untuk agen…"></textarea><div class="actions"><button class="btn ghost" id="n-send">Kirim</button></div></div>`);
  $("#n-send").onclick = async () => { const t = $("#n-gen").value.trim(); if (!t) return; await api("/api/comment", { text: t, ctx: { tab: S.tab } }); closeModal(); toast("Catatan terkirim"); loadProject(); };
}

document.addEventListener("click", async (ev) => {
  const t = ev.target, d = (sel) => t.closest(sel);
  if (d("[data-close]") || t.id === "modal") return closeModal();
  if (d("[data-tab]")) return openTab(d("[data-tab]").dataset.tab);
  if (d("[data-view]")) { const v = d("[data-view]").dataset.view; S.view = v; if (v === "map") { S.sheet = "site"; if (S.step !== "setup") goStep("setup"); } render(); updateSecLabels(); return; }
  if (d("[data-level]")) { S.level = +d("[data-level]").dataset.level; render(); return; }
  if (d("[data-step]")) return goStep(d("[data-step]").dataset.step);
  if (d("[data-ck]")) return openCheck(d("[data-ck]").dataset.ck);
  if (d("[data-sub]")) { S.setupSub = d("[data-sub]").dataset.sub || null; S.sel = null; gl.highlight(null); if (!S.setupSub) { $("#setup-sub").hidden = true; gl.setMode("material"); } render(); return; }
  if (d("[data-tday]")) return setTime({ day: d("[data-tday]").dataset.tday });
  if (d("#tl-play")) { S.time.play = !S.time.play; renderTimeline(); return; }
  if (d("[data-open]")) { S.sheet = S.sheet === "site" ? null : "site"; if (S.sheet) S.view = "map"; else { $("#sheet").hidden = true; if (S.view === "map") S.view = "3d"; } render(); return; }
  if (d("[data-close-sheet]")) { S.sheet = null; $("#sheet").hidden = true; if (S.view === "map") S.view = "3d"; render(); return; }
  if (d("#btn-cons")) return consModal();
  if (d("#btn-notes")) return notesModal();
  if (d("#fold-table")) { const b = $("#table-box"); b.hidden = !b.hidden; $("#fold-table-i").textContent = b.hidden ? "▼" : "▲"; return; }
  if (d("#fold-method")) { const b = $("#method-box"); b.hidden = !b.hidden; $("#fold-method-i").textContent = b.hidden ? "▼" : "▲"; return; }
  if (d("[data-f]")) { S.filt = d("[data-f]").dataset.f; renderClass(); return; }
  if (d("[data-ok]")) { const eid = d("[data-ok]").dataset.ok, e = S.els.get(eid); return override(eid, { cls: e.cls }, "Dikonfirmasi"); }
  if (d("[data-look]")) { if (S.view === "map" || S.view === "plan") S.view = "3d"; render(); return select(d("[data-look]").dataset.look, true); }
  if (d("[data-el]") && !d("select,button")) return select(d("[data-el]").dataset.el, false);
  if (d("[data-sun]")) { if (d("[data-sun]").dataset.sun === "daily") return sunDaily(); return; }
  if (d("[data-use]")) return useStation(d("[data-use]").dataset.use);
  if (d("[data-usefile]")) return saveSettings({ epw: d("[data-usefile]").dataset.usefile, epw_elev: null });
  if (d("[data-ml]")) { S.map.layer = d("[data-ml]").dataset.ml; return renderMap(); }
  if (d("[data-mz]")) { const st = S.data.settings, z = +d("[data-mz]").dataset.mz, [x, y] = tileXY(st.lat, st.lon, z); Object.assign(S.map, { z, cx: x, cy: y }); return renderMap(); }
  if (d("[data-mzd]")) return zoomMap(+d("[data-mzd]").dataset.mzd);
});
document.addEventListener("input", (ev) => {
  const t = ev.target;
  if (t.id === "tl-h") return setTime({ hour: +t.value });
  if (t.id === "ov-op") { setOverlayOpacity(gl, +t.value); $("#ov-v").textContent = Math.round(+t.value * 100) + "%"; return; }
  if (t.id === "sun-n") { S.sun.neigh = +t.value; $("#sun-nb").textContent = S.sun.neigh ? `tinggi ${S.sun.neigh} m (kiri, kanan, belakang)` : "tidak ada"; return updateSun(); }
  if (t.id === "s-coord") { const p = parseCoord(t.value); $("#s-coord-msg").className = p ? "note-ok" : "note-bad"; $("#s-coord-msg").textContent = p ? `✓ Lintang ${fmt6(p[0])} · bujur ${fmt6(p[1])}` : "Format tidak dikenali. Contoh: -6.513510, 106.809279";
    if (p) { if (S.map) { const [x, y] = tileXY(p[0], p[1], S.map.z); S.map.cx = x; S.map.cy = y; } Object.assign(S.data.settings, { lat: p[0], lon: p[1] }); if (S.view === "map") renderMap(); saveSettings({ lat: p[0], lon: p[1] }, false); } return; }
  if (t.id === "s-north") { $("#s-nv").textContent = t.value + "°"; S.data.settings.north = +t.value; if (S.view === "map") renderMap(); saveSettings({ north: +t.value }, false); return; }
  if (t.id === "s-elev") return saveSettings({ elev: t.value === "" ? null : +t.value }, false);
  if (t.id === "s-q") { S.epwQ = t.value; const pos = t.selectionStart; renderSite(); const n = $("#s-q"); n.focus(); n.setSelectionRange(pos, pos); }
});
document.addEventListener("change", (ev) => {
  const t = ev.target;
  if (t.dataset.sunt) { S.sun[t.dataset.sunt] = t.checked; return updateSun(); }
  if (t.dataset.cutt) { S.cut = t.checked; return render(); }
  if (t.id === "s-nok") return saveSettings({ north_ok: t.checked });
  if (t.dataset.per) { S.periods[t.dataset.per] = t.value; return renderSite(); }
  if (t.dataset.cmp) { const c = S.cmp; if (c[t.dataset.cmp]) delete c[t.dataset.cmp]; else if (Object.keys(c).length < 3) c[t.dataset.cmp] = 1; return renderSite(); }
  if (t.dataset.cls) return override(t.dataset.cls, { cls: t.value }, "Kelas diubah");
  if (t.dataset.op) { gl.openings = null; return override(t.dataset.op, { operable: t.value || null }, "Bukaan disimpan"); }
  if (t.dataset.rname) { const id = t.dataset.rname, nm = t.value.trim(); if (!nm) return; api("/api/settings", { room_names: { [id]: nm } }).then(() => { S.data.settings.room_names = { ...(S.data.settings.room_names || {}), [id]: nm };
    const Z = Zc && Zc.Z; if (Z) Z.levels.forEach((L) => L.rooms.forEach((r) => { if (r.id === id) r.name = nm; })); roomNameLabels(); publishRooms(Z); toast("Nama ruang disimpan"); }); }
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

gl = new GL($("#gl"), { labels: $("#labels"),
  onPick: (part) => { if (S.tab === "klasifikasi") select(String(part.obj.pid), false); },
  onQuery: (hit, part) => { const eng = S.engines[S.tab]; if (eng && eng.query) eng.query(hit, part); },
});
// kursor: nama ruang + nilai analisis (bukan nama grup geometri)
gl.onHover = (part, hit, e) => {
  const h = $("#hud"); if (!part || !hit) { h.hidden = true; if (gl.hoverKey) { gl.hoverKey = null; gl.dirty = true; } return; }
  const r = $("#stage").getBoundingClientRect(), Z = Zc && Zc.Z; let room = null;
  if (Z) { const p = hit.point.clone(), d = hit.face ? hit.face.normal.clone().transformDirection(hit.object.matrixWorld) : null;
    const tryAt = (q) => { const li = levelOf(Z, q.z + 0.05); return roomAt(Z, li, q.x, q.y); };
    room = gl.display === "transparent" ? null : tryAt(p) || (d ? tryAt(p.clone().addScaledVector(d, 0.25)) || tryAt(p.clone().addScaledVector(d, -0.25)) : null);
    if (!room) {   // mode transparan / kena atap: cari pelat lantai ruang pertama di sepanjang sinar kursor
      const ray = gl.ray.ray, cand = [], P = gl.castPane, lim = P && P.type === "plan" ? gl.cutZ() : P && P.type === "persp" && gl.cut ? gl.cutZ() : 1e9;
      Z.levels.forEach((L, li) => { if (Math.abs(ray.direction.z) < 1e-6 || L.z > lim) return; const t = (L.z + 0.04 - ray.origin.z) / ray.direction.z; if (t <= 0) return;
        const q = ray.origin.clone().addScaledVector(ray.direction, t), rm = roomAt(Z, li, q.x, q.y); if (rm) cand.push([t, rm]); });
      cand.sort((a, b) => a[0] - b[0]); if (cand.length) room = cand[0][1]; } }
  const key = room ? room.id : null; if (gl.hoverKey !== key) { gl.hoverKey = key; gl.dirty = true; }
  const eng = S.engines[S.tab]; let val = null; try { val = eng && eng.hoverValue ? eng.hoverValue(hit, part, room) : null; } catch {}
  const cls = CLASSES[part.cls]?.label || part.cls, el = S.els.get(String(part.obj.pid));
  const lines = [room ? room.name : (S.tab === "klasifikasi" ? part.name : "Luar ruang"), val, S.tab === "klasifikasi" || val ? null : cls].filter(Boolean);
  h.hidden = false; h.style.left = e.clientX - r.left + 14 + "px"; h.style.top = e.clientY - r.top + 14 + "px"; h.innerHTML = lines.map((x, i) => i ? `<div style="opacity:${i === 1 && val ? 1 : .7}">${esc(x)}</div>` : `<b>${esc(x)}</b>`).join(""); };

// alat viewport (rail kiri) + ekspor
document.addEventListener("click", (ev) => {
  const t = ev.target.closest("[data-tool],#btn-png"); if (!t) { if (!ev.target.closest("#helppop")) $("#helppop").hidden = true; return; }
  if (t.id === "btn-png") return exportPng();
  const k = t.dataset.tool;
  if (k === "disp") return setDisplay(gl.display === "transparent" ? "material" : "transparent");
  if (k === "shadow") { S.shadows = !S.shadows; gl.setShadows(S.shadows); return syncRail(); }
  if (k === "label") { const M = ["num", "name", "off"]; gl.labelMode = M[(M.indexOf(gl.labelMode) + 1) % 3]; gl.dirty = true; return syncRail(); }
  if (k === "cut") { S.cut = !S.cut; return applyView(); }
  if (k === "sec3d") { gl.sec3d = !gl.sec3d; gl.dirty = true; if (gl.sec3d && S.view === "3d") S.view = "split"; return render(); }
  if (k === "reset") { gl.resetCam(); return; }
  if (k === "help") { $("#helppop").hidden = !$("#helppop").hidden; ev.stopPropagation(); }
});
function syncRail() {
  const on = (k, v) => { const b = document.querySelector(`[data-tool="${k}"]`); if (b) b.classList.toggle("on", !!v); };
  on("disp", gl.display === "transparent"); on("shadow", S.shadows); on("cut", S.cut); on("sec3d", gl.sec3d); on("label", gl.labelMode !== "off");
  $("#t-disp").textContent = gl.display === "transparent" ? "Transparan" : "Material"; $("#t-label").textContent = { num: "Angka", name: "Nama", off: "Mati" }[gl.labelMode];
}
(function splitDrag() { let on = false; const st = () => $("#stage");
  document.addEventListener("pointerdown", (e) => { if (e.target.closest("#splitline")) { on = true; e.preventDefault(); } });
  document.addEventListener("pointermove", (e) => { if (!on) return; const r = st().getBoundingClientRect(); gl.splitX = Math.max(0.2, Math.min(0.8, (e.clientX - r.left) / r.width)); $("#splitline").style.left = gl.splitX * 100 + "%"; gl.dirty = true; });
  document.addEventListener("pointerup", () => (on = false)); })();
async function exportPng() {
  toast("Menyiapkan PNG…"); const url = gl.snapshot(), img = new Image(); await new Promise((r) => { img.onload = r; img.src = url; });
  const stage = $("#stage").getBoundingClientRect(), k = img.width / stage.width, cv = document.createElement("canvas"); cv.width = img.width; cv.height = img.height;
  const c = cv.getContext("2d"); c.fillStyle = "#fbfbfc"; c.fillRect(0, 0, cv.width, cv.height); c.drawImage(img, 0, 0); c.scale(k, k);
  const font = (w, sz) => `${w} ${sz}px -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif`, rr = (x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
  if (S.view === "split") { c.fillStyle = "#c7c7cc"; c.fillRect(stage.width * gl.splitX, 0, 1, stage.height); }
  for (const L of gl.lastLabels) {   // label ruang/nilai
    let y = L.y; const parts = [L.t && [L.t, font(600, 11), "rgba(255,255,255,.9)"], L.v != null && [String(L.v).replace(/<[^>]+>/g, ""), font(700, L.k === "val" ? 10 : 11), L.c || "rgba(255,255,255,.92)"]].filter(Boolean);
    y -= (parts.length - 1) * 8; for (const [txt, f, bg] of parts) { c.font = f; const w = c.measureText(txt).width + 12; c.fillStyle = bg; rr(L.x - w / 2, y - 8, w, 16, 5); c.fillStyle = "#1d1d1f"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(txt, L.x, y); y += 17; }
  }
  c.textAlign = "left"; c.textBaseline = "alphabetic";
  const t = S.title; if (t && S.view !== "map") {   // title block
    const rows = t.rows || [], w = 260, h = 30 + rows.length * 18, x = 16, y = stage.height - 74 - h;
    c.fillStyle = "rgba(255,255,255,.95)"; rr(x, y, w, h, 10); c.fillStyle = "#1d1d1f"; c.font = font(600, 15); c.fillText(t.title, x + 14, y + 22);
    rows.forEach(([a, b], i) => { c.font = font(400, 12); c.fillStyle = "#6e6e73"; c.fillText(a, x + 14, y + 42 + i * 18); c.fillStyle = "#1d1d1f"; c.font = font(600, 12); c.fillText(b, x + 80, y + 42 + i * 18); }); }
  const Lg = S.legend; if (Lg && Lg.lo != null) {   // legenda
    const x = 16, y = stage.height - 58, w = stage.width - 32; c.fillStyle = "rgba(255,255,255,.95)"; rr(x, y, w, 46, 12);
    c.fillStyle = "#1d1d1f"; c.font = font(600, 12); c.fillText(Lg.title, x + 14, y + 20); const bx = x + 14 + Math.min(260, c.measureText(Lg.title).width + 20), bw = w - (bx - x) - 18;
    const g = c.createLinearGradient(bx, 0, bx + bw, 0), css = legendCss(Lg.map).match(/rgb\([^)]+\) [\d.]+%/g) || []; css.forEach((q) => { const m = q.match(/(rgb\([^)]+\)) ([\d.]+)%/); g.addColorStop(+m[2] / 100, m[1]); });
    c.fillStyle = g; rr(bx, y + 11, bw, 10, 5); c.fillStyle = "#6e6e73"; c.font = font(400, 10); const n = Lg.n || 6;
    for (let i = 0; i <= n; i++) { const tx = fmt(Lg.lo + (Lg.hi - Lg.lo) * i / n, Lg.d ?? 1); c.textAlign = i === 0 ? "left" : i === n ? "right" : "center"; c.fillText(tx, bx + bw * i / n, y + 36); } c.textAlign = "left"; }
  c.fillStyle = "#8e8e93"; c.font = font(500, 10); c.textAlign = "right"; c.fillText("Serasa · " + (S.data.settings.title || ""), stage.width - 16, 16); c.textAlign = "left";
  const a = document.createElement("a"), T = TABS.find((x) => x[0] === S.tab), hh = S.title && (S.title.rows || []).find((r) => /Waktu|Jam/.test(r[0]));
  a.download = `${(S.data.settings.title || "proyek").replace(/[^\w]+/g, "_")}_${T[2]}${hh ? "_" + hh[1].replace(/[^\d]/g, "") : ""}.png`; a.href = cv.toDataURL("image/png"); a.click(); toast("PNG tersimpan ke Downloads");
}
window.S = S; window.gl = gl; gl.ovOpacity = 0.55;
gl.onRendered = drawSecUI;
window.addEventListener("resize", () => { if (S.view === "map") renderMap(); });
loadProject().then(() => { openTab(S.tab); poll(); zonesCached(); }).catch((e) => document.body.insertAdjacentHTML("beforeend", `<pre class="fatal">${esc(e.stack || e)}</pre>`));
