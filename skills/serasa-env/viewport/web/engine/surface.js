// engine/surface.js - Surface temperature: suhu permukaan luar & sisi dalam selubung per jam (gaya laporan bioklimatik).
// Konduksi 1D transien beda hingga per konstruksi (lapisan library), dilinearkan: respons impuls 24 jam per konstruksi & kelas sky-view,
// lalu dijumlahkan dengan radiasi ray-traced tiap titik sampel (bayangan nyata). Kaca: neraca panas tunak.
// Tampilan: warna per bidang (25–40 °C biru→ungu→merah→oranye→kuning), angka suhu tiap bidang, snapshot per jam, tabel & grafik 24 jam.
import { getScene } from "/engine/scene.js";
import { wallFD } from "/engine/thermalcore.js";
import { cmap, fmt } from "/engine/common.js";
import { lineChart, cell, PALETTE, hh } from "/engine/charts.js";

const SNAP = [8, 10, 12, 14, 15, 17];
const RANGES = { rep: [25, 40, 10, 1], full: [25, 60, 7, 0] };

export function create(ctx) {
  const { S, viewer, $, card, esc, setMode, setLegend, api, toast, setLabels, setTitle, report, fnd } = ctx;
  const T = { day: "design", hour: 12, metric: "out", range: "rep", res: null, busy: false, labels: true, play: false, sel: null };

  const DAYMAP = { design: "design", mar: "2", jun: "5", sep: "8", des: "11" };
  function syncTime() { T.hour = Math.round(S.time.hour) % 24; T.day = DAYMAP[S.time.day] || "design"; }
  function controls() {
    syncTime();
    const el = $("#tabctl");
    el.innerHTML = `<div class="line"><button class="pill ${T.metric === "out" ? "on" : ""}" data-sfm="out">Permukaan luar</button><button class="pill ${T.metric === "in" ? "on" : ""}" data-sfm="in">Sisi dalam (ke ruang)</button></div>
      ${T.res ? "" : `<button class="btn" id="sf-run">${T.busy ? "Menghitung…" : "Hitung"}</button>`}`;
    $("#advctl").innerHTML = `<div class="line"><span class="muted">Skala warna</span><button class="pill ${T.range === "rep" ? "on" : ""}" data-sfr="rep">25–40 °C (laporan)</button><button class="pill ${T.range === "full" ? "on" : ""}" data-sfr="full">25–60 °C</button></div>
      <p class="muted" style="margin:0">Angka di model menampilkan bidang terpanas & terdingin saja; arahkan kursor ke bidang mana pun untuk nilainya. "21 Mar/Jun/Sep/Des" = rata-rata bulan tersebut.</p>`;
    $("#adv-card").hidden = false;
    if ($("#sf-run")) $("#sf-run").onclick = run;
    const clk = (e) => { const b = e.target.closest("[data-sfm],[data-sfr]"); if (!b) return;
      if (b.dataset.sfm) T.metric = b.dataset.sfm; if (b.dataset.sfr) T.range = b.dataset.sfr; controls(); paint(); ctx.render(); };
    el.onclick = clk; $("#advctl").onclick = clk;
  }
  function setHour(h) { T.hour = h; paint(); panel(); }
  function onTime(t, dayChanged) { const d0 = T.day; syncTime(); if (dayChanged && T.day !== d0) { T.res = null; T.sel = null; controls(); return run(); } if (T.res) { paint(); panel(); } }
  async function run() {
    if (T.busy) return; T.busy = true; controls();
    const prog = (p) => { const b = $("#sf-run"); if (b) b.textContent = `Menghitung… ${Math.round(p * 100)}%`; };
    try {
      const sc = getScene(ctx); await sc.ready; await sc.climate();
      const irr = await sc.irradiance(T.day, prog), sky = await sc.sky(), d = irr.d, sm = sc.samples, n = sm.n, lib = S.data.constructions;
      const te = d.T, ti = te.map((t) => t + 1.5);
      const so = new Float32Array(n * 24).fill(NaN), si = new Float32Array(n * 24).fill(NaN), resp = new Map();
      const getResp = (cons, svfBin) => {
        const k = cons.id + "|" + svfBin; if (resp.has(k)) return resp.get(k);
        const c = { ...cons, _lib: lib }, z = new Array(24).fill(0), base = wallFD(c, z, te, ti, svfBin);
        const G = []; for (let h = 0; h < 24; h++) { const I = z.slice(); I[h] = 100; const r = wallFD(c, I, te, ti, svfBin); G.push({ o: r.so.map((v, j) => (v - base.so[j]) / 100), i: r.si.map((v, j) => (v - base.si[j]) / 100) }); }
        const out = { base, G }; resp.set(k, out); return out;
      };
      for (let i = 0; i < n; i++) {
        const P = sc.props[sm.E[i]], g = P.grp, c = P.cons; if (!c) continue;
        if (g === "glass") { const ag = Math.max(0.05, 1 - c.SHGC - 0.07), ho = 15, hi = 7.7;
          for (let h = 0; h < 24; h++) { const v = (ho * te[h] + hi * ti[h] + ag * irr.I[i * 24 + h]) / (ho + hi); so[i * 24 + h] = v; si[i * 24 + h] = v; } continue; }
        if (g !== "opaque" || !c.layers || sky.svf[i] < 0.02) continue;
        const R = getResp(c, Math.round(sky.svf[i] * 4) / 4);
        for (let h = 0; h < 24; h++) { let vo = R.base.so[h], vi = R.base.si[h]; for (let k = 0; k < 24; k++) { const I = irr.I[i * 24 + k]; if (I) { vo += R.G[k].o[h] * I; vi += R.G[k].i[h] * I; } } so[i * 24 + h] = vo; si[i * 24 + h] = vi; }
      }
      // per bidang (elemen × arah normal) -> angka di model; per kelas·orientasi -> tabel
      const B = new Map(), agg = {};
      for (let i = 0; i < n; i++) {
        if (isNaN(so[i * 24])) continue; const b = sm.B[i], A = sm.A[i], P = sc.props[sm.E[i]], o = sc.orient(i); if (o.name === "Bawah") continue;
        let q = B.get(b); if (!q) B.set(b, (q = { b, ei: sm.E[i], A: 0, c: [0, 0, 0], nrm: [sm.N[i * 3], sm.N[i * 3 + 1], sm.N[i * 3 + 2]], so: new Float64Array(24), si: new Float64Array(24) }));
        q.A += A; for (let k = 0; k < 3; k++) q.c[k] += sm.P[i * 3 + k] * A; for (let h = 0; h < 24; h++) { q.so[h] += so[i * 24 + h] * A; q.si[h] += si[i * 24 + h] * A; }
        const key = (ctx.CLASSES[P.e.cls]?.label || P.e.cls) + " · " + o.name; const a = agg[key] || (agg[key] = { k: key, cls: P.e.cls, A: 0, cons: P.cons.label, so: new Float64Array(24), si: new Float64Array(24) });
        a.A += A; for (let h = 0; h < 24; h++) { a.so[h] += so[i * 24 + h] * A; a.si[h] += si[i * 24 + h] * A; }
      }
      const planes = [...B.values()].map((q) => { for (let k = 0; k < 3; k++) q.c[k] /= q.A; for (let h = 0; h < 24; h++) { q.so[h] /= q.A; q.si[h] /= q.A; } return q; });
      const rows = Object.values(agg).filter((a) => a.A > 0.5).map((a) => { for (let h = 0; h < 24; h++) { a.so[h] /= a.A; a.si[h] /= a.A; } const pk = Math.max(...a.so); return { ...a, pk, ph: [...a.so].indexOf(pk), pki: Math.max(...a.si) }; }).sort((a, b) => b.pk - a.pk);
      T.res = { so, si, d, te, planes, rows };
      api("/api/results", { tab: "surface", data: { day: d.label, rows: rows.slice(0, 40).map((r) => ({ permukaan: r.k, luas: +r.A.toFixed(1), puncak_luar: +r.pk.toFixed(1), jam_puncak: r.ph, puncak_dalam: +r.pki.toFixed(1), konstruksi: r.cons, per_jam_luar: [...r.so].map((v) => +v.toFixed(1)) })) } });
      paint();
    } catch (e) { toast("Gagal: " + e.message, "err"); console.error(e); }
    T.busy = false; controls(); ctx.render();
  }
  const rng = () => RANGES[T.range];
  const arr = (q) => (T.metric === "in" ? q.si : q.so);
  function paint() {
    if (!T.res || S.tab !== "surface") return; const sc = getScene(ctx), [lo, hi, n, d] = rng(), src = T.metric === "in" ? T.res.si : T.res.so, N = src.length / 24, v = new Float32Array(N);
    for (let i = 0; i < N; i++) v[i] = src[i * 24 + T.hour];
    viewer.setResult(sc.toColors(v, (x) => cmap("surf", (x - lo) / (hi - lo)))); setMode("result");
    setLegend({ title: `Suhu ${T.metric === "in" ? "sisi dalam" : "permukaan"} (°C)`, map: "surf", lo, hi, n, d, note: hh(T.hour) });
    // hanya bidang ekstrem (6 terpanas + 2 terdingin, luas ≥ 2 m²) supaya tidak menutupi model
    const big = T.res.planes.filter((q) => q.A >= 2).sort((a, b) => arr(b)[T.hour] - arr(a)[T.hour]), pick = [...big.slice(0, 6), ...big.slice(-2)];
    setLabels(pick.map((q) => ({ p: [q.c[0] + q.nrm[0] * 0.12, q.c[1] + q.nrm[1] * 0.12, q.c[2] + q.nrm[2] * 0.12], n: q.nrm, v: fmt(arr(q)[T.hour], 1) + "°", k: "val", plan: false })));
    setTitle({ title: `Suhu Permukaan ${(S.data.settings.title || "").replace(/^\d+\s*·\s*/, "")}`, rows: [["Waktu", hh(T.hour)], ["Tanggal", T.res.d.label.replace(/^Hari desain panas \((.*)\)$/, "$1 · hari desain")], ["Sisi", T.metric === "in" ? "dalam (ke ruang)" : "luar"]] });
  }
  function panel() {
    if (!T.res || S.tab !== "surface") return; const { rows, te, d } = T.res, h = T.hour, now = rows.map((r) => ({ r, v: arr(r)[h] })).sort((a, b) => b.v - a.v), [lo, hi] = rng();
    const roof = rows.find((r) => /atap/.test(r.cls)), wall = rows.find((r) => r.cls === "dinding");
    $("#cards").innerHTML = [card(fmt(te[h], 1), "°C", "Udara luar " + hh(h), d.label.replace("Hari desain panas ", "hari desain ")),
      card(now[0] ? fmt(now[0].v, 1) : "–", "°C", `Terpanas ${hh(h)}`, now[0] ? now[0].r.k : "", now[0] && now[0].v > 45 ? "bad" : now[0] && now[0].v > 36 ? "warn" : ""),
      card(roof ? fmt(roof.pk, 1) : "–", "°C", "Atap luar puncak", roof ? `${roof.k} · ${hh(roof.ph)}` : "", roof && roof.pk > 50 ? "bad" : "warn"),
      card(roof ? fmt(roof.pki, 1) : "–", "°C", "Plafon / sisi dalam atap", "radiasi panas ke penghuni", roof && roof.pki > 36 ? "bad" : roof && roof.pki > 32 ? "warn" : "ok")].join("");
    ctx.setVerdict(`Pukul ${hh(h)} permukaan terpanas <b>${esc(now[0] ? now[0].r.k : "–")}</b> ${now[0] ? fmt(now[0].v, 1) : "–"} °C${roof ? `; sisi dalam atap (plafon) mencapai ${fmt(roof.pki, 1)} °C` : ""}.`, now[0] && now[0].v > 45 ? "bad" : "warn");
    const out = [];
    if (roof) out.push(fnd(`${roof.k} mencapai ${fmt(roof.pk, 1)} °C (pukul ${hh(roof.ph)})`, `Sisi dalamnya ${fmt(roof.pki, 1)} °C, ${roof.pki > 33 ? "memanaskan ruang di bawahnya lewat radiasi. Pertimbangkan insulasi/aluminium foil di bawah atap, plafon berventilasi, atau atap warna terang." : "masih wajar."}`, roof.pki > 36 ? "bad" : "warn"));
    if (wall) out.push(fnd(`Dinding terpanas: ${wall.k} ${fmt(wall.pk, 1)} °C`, `Puncak pukul ${hh(wall.ph)}. ${/Barat/.test(wall.k) ? "Fasad barat menerima matahari sore; tambah sirip/kanopi atau vegetasi." : /Timur/.test(wall.k) ? "Fasad timur terkena matahari pagi; peneduh vertikal efektif." : "Perhatikan peneduh pada sisi ini."}`, wall.pk > 45 ? "bad" : "warn"));
    $("#find-card").hidden = !out.length; $("#findings").innerHTML = out.join("");
    const top = rows.filter((r) => r.A >= 1).slice(0, 14), cl = (v) => cell("surf", (v - lo) / (hi - lo));
    const lines = rows.filter((r) => r.A >= 2).slice(0, 6).map((r, i) => ({ name: r.k, color: PALETTE[i], data: [...arr(r)] }));
    report(`<div><div class="rtitle">SUHU ${T.metric === "in" ? "SISI DALAM" : "PERMUKAAN LUAR"} PER JAM (°C)</div><div class="rwrap"><table class="rtab"><thead><tr><th>Permukaan · orientasi</th><th>Luas</th>${SNAP.map((s) => `<th>${hh(s)}</th>`).join("")}<th>Puncak</th><th>Jam</th></tr></thead><tbody>
      ${top.map((r) => { const a = arr(r), pk = Math.max(...a); return `<tr><td>${esc(r.k)}</td><td>${fmt(r.A, 0)} m²</td>${SNAP.map((s) => `<td class="hm" style="${cl(a[s])}${s === h ? ";outline:2px solid #1d1d1f;outline-offset:-2px" : ""}">${fmt(a[s], 1)}</td>`).join("")}<td class="hm" style="${cl(pk)}">${fmt(pk, 1)}</td><td>${hh([...a].indexOf(pk))}</td></tr>`; }).join("")}
      </tbody></table></div><p class="muted" style="margin:6px 0 0">Rata-rata tertimbang luas per kelompok bidang · ${esc(d.label)} · konstruksi dari library (tombol Konstruksi).</p></div>
      <div><h4>Profil 24 jam · ${T.metric === "in" ? "sisi dalam" : "permukaan luar"}</h4>${lineChart([...lines, { name: "Udara luar", color: "#8e8e93", data: [...te], dash: "4 3", width: 1.4 }], { vline: h })}</div>`);
    $("#method-box").innerHTML = "Konduksi transien 1D beda hingga per lapisan konstruksi (k, ρ, c dari library), periodik 4 hari. Batas luar: konveksi (angin 2,5 m/s), radiasi surya ray-traced per titik (bayangan nyata dari model & tetangga, albedo tanah 0,2), radiasi gelombang panjang ke langit sesuai sky view. Sisi dalam: udara ≈ luar + 1,5 K. Kaca: neraca tunak dengan absorptansi 1 − SHGC − 0,07. Angka di model = rata-rata tertimbang luas tiap bidang (≥ 1,2 m²). Skala 25–40 °C mengikuti laporan bioklimatik; nilai di atas 40 °C tampil kuning.";
  }
  function render() {
    if (!T.res) { $("#cards").innerHTML = card("…", "", "Suhu permukaan", T.busy ? "menghitung" : "klik Hitung"); report(""); return; }
    panel(); if (T.sel) query(T.sel.hit, T.sel.part);
  }
  function sampleAt(hit, part) {
    const sc = getScene(ctx), r = sc.partRange.get(part); if (!r || !T.res) return null; const g = r[0] + hit.faceIndex, sm = sc.samples; const s0 = sm.triS[g];
    if (s0 >= 0 && !isNaN(T.res.so[s0 * 24])) return { so: T.res.so.slice(s0 * 24, s0 * 24 + 24), si: T.res.si.slice(s0 * 24, s0 * 24 + 24), s0, ei: r[2] };
    const q = T.res.planes.find((p) => p.b === sm.bucketOf[g]); return q ? { so: q.so, si: q.si, s0: -1, ei: r[2] } : null;
  }
  function hoverValue(hit, part) { const s = sampleAt(hit, part); if (!s) return null; return `Permukaan luar ${fmt(s.so[T.hour], 1)} °C · dalam ${fmt(s.si[T.hour], 1)} °C (${hh(T.hour)})`; }
  function query(hit, part) {
    const s = sampleAt(hit, part); if (!s) return; T.sel = { hit, part }; const sc = getScene(ctx), e = sc.els[s.ei], P = sc.props[s.ei];
    $("#detail").innerHTML = `<div class="i-meta"><span>Bidang terpilih</span></div><h2>${esc(ctx.CLASSES[e.cls]?.label || e.cls)}${s.s0 >= 0 ? " · " + esc(sc.orient(s.s0).name) : ""}</h2><p class="i-desc">${esc(P.cons?.label || "")}</p>
      <div class="kpis">${card(fmt(Math.max(...s.so), 1), "°C", "Puncak luar", hh([...s.so].indexOf(Math.max(...s.so))), "warn")}${card(fmt(Math.max(...s.si), 1), "°C", "Puncak sisi dalam", hh([...s.si].indexOf(Math.max(...s.si))))}</div>
      ${lineChart([{ name: "Permukaan luar", color: "#ff3b30", data: [...s.so], width: 2.2 }, { name: "Sisi dalam", color: "#30b0c7", data: [...s.si] }, { name: "Udara luar", color: "#8e8e93", data: [...T.res.te], dash: "4 3", width: 1.4 }], { vline: T.hour, h: 160 })}`;
  }
  function open() { controls(); if (T.res) paint(); else { setMode("material"); getScene(ctx).ready.then(() => getScene(ctx).climate()).then(() => { controls(); run(); }); } }
  function close() { T.play = false; }
  return { render, open, close, query, hoverValue, onTime, ownFindings: true };
}
