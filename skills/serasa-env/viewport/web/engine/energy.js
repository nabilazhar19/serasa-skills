// engine/energy.js - Efisiensi energi: OTTV & RTTV (SNI 6389:2020) + energi pendinginan (5R1C, setpoint) + pencahayaan + IKE + biaya PLN.
import { getScene } from "/engine/scene.js";
import { roomModel, simulate, DEF } from "/engine/thermalcore.js";
import { zones, sampleRooms, roomAt, levelOf } from "/engine/zones.js";
import { sunPos, compassVec, fmt } from "/engine/common.js";

// SNI 6389:2020 Tabel 8 (W/m2): U, TL, T, TG, S, BD, B, BL, atap
const SF = { Jakarta: [148, 161, 171, 138, 112, 152, 197, 181, 427], Tangerang: [146, 151, 156, 129, 111, 152, 197, 183, 376], Bandung: [150, 157, 164, 135, 113, 154, 198, 183, 426] };
const CITY = { Jakarta: [-6.2, 106.82], Tangerang: [-6.18, 106.63], Bandung: [-6.91, 107.61] };
const ORI = ["Utara", "Timur Laut", "Timur", "Tenggara", "Selatan", "Barat Daya", "Barat", "Barat Laut"];
const TDEK_W = (m) => (m < 125 ? 15 : m <= 195 ? 12 : 10), TDEK_R = (m) => (m < 50 ? 24 : m <= 230 ? 20 : 16);
const TARIF = { "R-1 1.300–2.200 VA": 1444.7, "R-2 3.500–5.500 VA": 1699.53, "R-3 ≥ 6.600 VA": 1699.53, "R-1 900 VA": 1352 };

export function create(ctx) {
  const { S, viewer, $, card, esc, setMode, setLegend, api, toast } = ctx;
  const st = () => S.data.settings || {};
  const T = { res: null, busy: false, sched: "kamar", sp: 26, cop: 3.2, tarif: "R-2 3.500–5.500 VA", history: [] };
  const city = () => { if (st().sf_city) return st().sf_city; const n = (st().site_name || "").toLowerCase(); for (const c of Object.keys(SF)) if (n.includes(c.toLowerCase())) return c;
    let b = "Jakarta", bd = 1e9; for (const [c, [la, lo]] of Object.entries(CITY)) { const d = (la - (st().lat ?? -6.2)) ** 2 + (lo - (st().lon ?? 106.8)) ** 2; if (d < bd) { bd = d; b = c; } } return b; };

  function controls() {
    const el = $("#tabctl"); el.hidden = false;
    el.innerHTML = `<select id="en-s"><option value="kamar">AC ruang tidur malam (19–07)</option><option value="siang">AC semua ruang 08–22</option><option value="24">AC semua ruang 24 jam</option></select>
      <span class="lbl">Setpoint</span><input id="en-sp" type="number" value="${T.sp}" style="width:52px" class="sel">°C
      <span class="lbl">COP</span><input id="en-cop" type="number" step="0.1" value="${T.cop}" style="width:52px" class="sel">
      <select id="en-t">${Object.keys(TARIF).map((k) => `<option ${k === T.tarif ? "selected" : ""}>${k}</option>`).join("")}</select>
      <button class="btn" id="en-run">${T.busy ? "Menghitung…" : T.res ? "Hitung ulang" : "Hitung"}</button>`;
    $("#en-s").value = T.sched;
    $("#en-s").onchange = (e) => (T.sched = e.target.value); $("#en-sp").onchange = (e) => (T.sp = +e.target.value); $("#en-cop").onchange = (e) => (T.cop = +e.target.value);
    $("#en-t").onchange = (e) => { T.tarif = e.target.value; ctx.render(); };
    $("#en-run").onclick = run;
  }

  async function run() {
    if (T.busy) return; T.busy = true; controls();
    const prog = (p) => { const b = $("#en-run"); if (b) b.textContent = `Menghitung… ${Math.round(p * 100)}%`; };
    try {
      const sc = getScene(ctx); await sc.ready; const epw = await sc.climate(), Z = await zones(ctx), sm = sc.samples, sr = sampleRooms(sc, Z), sky = await sc.sky();
      // radiasi tahunan aktual per sampel (12 hari rata-rata × jumlah hari) & tanpa peneduh (bidang bebas, orientasi sama)
      const act = new Float64Array(sm.n), free = new Float64Array(sm.n);
      for (let m = 0; m < 12; m++) {
        prog(m / 14); const r = await sc.irradiance(String(m)), d = sc.day(String(m)), sv = sc.suns(d.doy).vec;
        for (let i = 0; i < sm.n; i++) {
          if (sc.props[sm.E[i]].grp !== "glass") continue; let a = 0, f = 0; const nx = sm.N[i * 3], ny = sm.N[i * 3 + 1], nz = sm.N[i * 3 + 2];
          for (let h = 0; h < 24; h++) { a += r.I[i * 24 + h]; const c = sv[h * 3] * nx + sv[h * 3 + 1] * ny + sv[h * 3 + 2] * nz; f += (c > 0 && sv[h * 3 + 2] > 0 ? d.DNI[h] * c : 0) + d.DHI[h] * (1 + nz) / 2 + d.GHI[h] * 0.2 * (1 - nz) / 2; }
          act[i] += a * d.n; free[i] += f * d.n;
        }
      }
      // OTTV per orientasi
      const sfc = SF[city()], ori = ORI.map((name, k) => ({ name, k, Aw: 0, Ag: 0, aU: 0, U: 0, mass: 0, alpha: 0, Ug: 0, shgc: 0, act: 0, free: 0 }));
      let roof = { Ar: 0, Ur: 0, alpha: 0, mass: 0, As: 0, Us: 0, shgc: 0, act: 0, free: 0 };
      const ext = (i) => { const nz = sm.N[i * 3 + 2]; if (nz > 0.3) return true; const px = sm.P[i * 3] + sm.N[i * 3] * 0.3, py = sm.P[i * 3 + 1] + sm.N[i * 3 + 1] * 0.3; return !roomAt(Z, levelOf(Z, sm.P[i * 3 + 2]), px, py); };
      for (let i = 0; i < sm.n; i++) {
        if (sr[i] < 0 || sky.svf[i] < 0.02 || !ext(i)) continue; const P = sc.props[sm.E[i]], c = P.cons, A = sm.A[i], nz = sm.N[i * 3 + 2]; if (!c || !["opaque", "glass"].includes(P.grp)) continue;
        if (nz > 0.3) { if (P.grp === "glass") { roof.As += A; roof.Us += c.U * A; roof.shgc += c.SHGC * A; roof.act += act[i] * A; roof.free += free[i] * A; } else { roof.Ar += A; roof.Ur += c.U * A; roof.alpha += c.alpha * A; roof.mass += c.mass * A; } continue; }
        if (nz < -0.3) continue;
        const o = sc.orient(i), k = Math.round(o.az / 45) % 8, O = ori[k];
        if (P.grp === "glass") { O.Ag += A; O.Ug += c.U * A; O.shgc += c.SHGC * A; O.act += act[i] * A; O.free += free[i] * A; }
        else { O.Aw += A; O.U += c.U * A; O.alpha += c.alpha * A; O.mass += c.mass * A; }
      }
      for (const O of ori) {
        const A = O.Aw + O.Ag; O.A = A; if (!A) continue; const wwr = O.Ag / A;
        const U = O.Aw ? O.U / O.Aw : 0, al = O.Aw ? O.alpha / O.Aw : 0, ms = O.Aw ? O.mass / O.Aw : 200, Uf = O.Ag ? O.Ug / O.Ag : 0;
        const SCk = O.Ag ? O.shgc / O.Ag / 0.87 : 0, SCeff = O.free ? Math.min(1, O.act / O.free) : 1;
        O.wwr = wwr; O.Uw = U; O.al = al; O.tdek = TDEK_W(ms); O.Uf = Uf; O.SCk = SCk; O.SCeff = SCeff; O.sf = sfc[O.k];
        O.ottv = al * U * (1 - wwr) * O.tdek + Uf * wwr * 5 + SCk * SCeff * wwr * O.sf;
      }
      const OA = ori.filter((o) => o.A), ottv = OA.reduce((a, o) => a + o.ottv * o.A, 0) / OA.reduce((a, o) => a + o.A, 0);
      const Ao = roof.Ar + roof.As, rttv = Ao ? (roof.alpha / (roof.Ar || 1) * roof.Ar * (roof.Ur / (roof.Ar || 1)) * TDEK_R(roof.mass / (roof.Ar || 1)) + roof.Us * 5 + (roof.As ? roof.shgc / roof.As / 0.87 * Math.min(1, roof.act / (roof.free || 1)) * roof.As * sfc[8] : 0)) / Ao : 0;
      // energi AC per ruang
      const RM = await roomModel(ctx, prog);
      const isBed = (RR) => RR.r.level > 0 || /tidur|kamar|bed/i.test(RR.r.name);
      const acH = T.sched === "24" ? () => true : T.sched === "siang" ? (h) => h >= 8 && h < 22 : (h) => h >= 19 || h < 7;
      const dl = S.data.results && S.data.results.daylight;
      let qTot = 0, light = 0, plug = 0; const rooms = [];
      RM.R.forEach((RR, ix) => {
        prog(0.8 + 0.2 * ix / RM.R.length);
        const ac = T.sched === "kamar" ? isBed(RR) : true;
        let q = 0, peak = 0;
        if (ac) { const s = simulate(RM, epw, RR, { mode: "ac", acHours: acH, setpoint: T.sp, north: st().north ?? 90, warmup: true }); for (const x of s.q) { q += x; peak = Math.max(peak, x); } }
        const dlr = dl && dl.rooms ? dl.rooms.find((x) => x.id === RR.r.id) : null, dayLight = dlr ? dlr.df_rata < 1 ? 8 : dlr.df_rata < 2 ? 3 : 0 : 2;
        const L = DEF.lpd * RR.Af * (5 + dayLight) * 365 / 1000, Pl = 2.5 * RR.Af * 24 * 365 / 1000;
        qTot += q / 1000; light += L; plug += Pl;
        rooms.push({ RR, ac, q: q / 1000, peak, L, Pl });
      });
      const ac = qTot / T.cop, tot = ac + light + plug, Af = RM.R.reduce((a, r) => a + r.Af, 0);
      T.res = { ori: OA, ottv, rttv, roof, Ao, rooms, ac, light, plug, tot, Af, ike: tot / Af, city: city(), qTot };
      T.history.unshift({ at: new Date().toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" }), cons: JSON.stringify(st().constructions || {}), ottv, rttv, tot, ike: tot / Af, sched: T.sched, sp: T.sp });
      api("/api/results", { tab: "energy", data: { kota_SF: city(), ottv: +ottv.toFixed(1), rttv: +rttv.toFixed(1), batas: 35, orientasi: OA.map((o) => ({ arah: o.name, luas: +o.A.toFixed(1), wwr: +o.wwr.toFixed(2), Uw: +o.Uw.toFixed(2), SC: +(o.SCk * o.SCeff).toFixed(2), ottv: +o.ottv.toFixed(1) })),
        jadwal_ac: T.sched, setpoint: T.sp, cop: T.cop, kwh_ac: Math.round(ac), kwh_lampu: Math.round(light), kwh_lain: Math.round(plug), kwh_total: Math.round(tot), ike: +(tot / Af).toFixed(1), luas: +Af.toFixed(1), tarif: TARIF[T.tarif] } });
    } catch (e) { toast("Gagal: " + e.message, "err"); console.error(e); }
    T.busy = false; controls(); ctx.render();
  }

  function render() {
    $("#filt").hidden = true;
    if (!T.res) { $("#cards").innerHTML = card("–", "", "OTTV / energi", "klik Hitung"); $("#total").textContent = ""; $("#total-label").textContent = ""; $("#thead").innerHTML = ""; $("#rows").innerHTML = `<tr><td class="muted" style="padding:20px">Klik <b>Hitung</b>: OTTV & RTTV menurut SNI 6389:2020 (SF ${city()}), energi AC per ruang (simulasi 8.760 jam), lampu & beban lain → IKE & biaya listrik.</td></tr>`; $("#detail").innerHTML = method(); return; }
    const r = T.res, tarif = TARIF[T.tarif];
    $("#total").textContent = `${fmt(r.ottv, 1)} W/m²`; $("#total-label").textContent = `OTTV · batas SNI 35`;
    $("#cards").innerHTML = [
      card(fmt(r.ottv, 1), "W/m²", "OTTV (SNI 6389:2020)", r.ottv <= 35 ? "memenuhi ≤ 35" : "melebihi 35", r.ottv > 35 ? "warn" : ""),
      card(fmt(r.rttv, 1), "W/m²", "RTTV atap", `batas ${r.roof.As ? 35 : 10} (${r.roof.As ? "ada skylight" : "tanpa fenestrasi"})`, r.rttv > (r.roof.As ? 35 : 10) ? "warn" : ""),
      card(fmt(r.tot, 0), "kWh/th", "Konsumsi listrik", `AC ${fmt(r.ac, 0)} · lampu ${fmt(r.light, 0)} · lain ${fmt(r.plug, 0)}`),
      card(fmt(r.ike, 0), "kWh/m²·th", "IKE", `${fmt(r.Af, 0)} m² ruang beratap`),
      card("Rp" + fmt(r.tot * tarif / 12 / 1000, 0), "rb", "Biaya listrik / bulan", `${T.tarif} · Rp${fmt(tarif, 2)}/kWh`),
    ].join("");
    $("#thead").innerHTML = `<tr><th>Fasad / ruang</th><th class="c-num">Luas</th><th class="c-num">WWR</th><th class="c-num">U dinding</th><th class="c-num">SC×SCeff</th><th class="c-num">SF</th><th class="c-num">OTTV / kWh</th></tr>`;
    $("#rows").innerHTML = r.ori.map((o) => `<tr class="row"><td>Fasad ${o.name}</td><td class="c-num">${fmt(o.A, 1)} m²</td><td class="c-num">${fmt(o.wwr * 100, 0)}%</td><td class="c-num">${fmt(o.Uw, 2)}</td><td class="c-num">${fmt(o.SCk, 2)}×${fmt(o.SCeff, 2)}</td><td class="c-num">${o.sf}</td><td class="c-num"><b>${fmt(o.ottv, 1)}</b> W/m²</td></tr>`).join("")
      + `<tr class="row"><td>Atap (RTTV)</td><td class="c-num">${fmt(r.Ao, 1)} m²</td><td class="c-num">${fmt(r.roof.As / (r.Ao || 1) * 100, 0)}%</td><td class="c-num">${fmt(r.roof.Ur / (r.roof.Ar || 1), 2)}</td><td class="c-num">–</td><td class="c-num">${SF[r.city][8]}</td><td class="c-num"><b>${fmt(r.rttv, 1)}</b> W/m²</td></tr>`
      + r.rooms.map((x) => `<tr class="row"><td>${esc(x.RR.r.name)} ${x.ac ? "· AC" : ""}</td><td class="c-num">${fmt(x.RR.Af, 1)} m²</td><td></td><td></td><td></td><td></td><td class="c-num">${fmt(x.q / T.cop + x.L + x.Pl, 0)} kWh/th</td></tr>`).join("");
    $("#count").textContent = `SF kota: ${r.city}`;
    $("#detail").innerHTML = `<div class="i-meta"><span>Efisiensi energi</span></div><h2>OTTV ${fmt(r.ottv, 1)} W/m²</h2>
      <div class="big">${fmt(r.ike, 0)}<small>kWh/m²·tahun</small></div>
      <div class="block"><h3>Rincian energi / tahun</h3>
        <p class="kv">Beban pendinginan <b>${fmt(r.qTot, 0)} kWh termal</b> → listrik AC <b>${fmt(r.ac, 0)} kWh</b> (COP ${fmt(T.cop, 1)}, setpoint ${T.sp} °C)</p>
        <p class="kv">Pencahayaan <b>${fmt(r.light, 0)} kWh</b> (${DEF.lpd} W/m²; siang hanya di ruang DF rendah)</p>
        <p class="kv">Beban lain (estimasi 2,5 W/m²) <b>${fmt(r.plug, 0)} kWh</b></p>
        <p class="kv">Biaya <b>Rp${fmt(r.tot * TARIF[T.tarif] / 1e6, 2)} jt/tahun</b></p></div>
      <div class="block"><h3>Riwayat skenario</h3>${T.history.slice(0, 6).map((h) => `<p class="kv">${h.at} · OTTV <b>${fmt(h.ottv, 1)}</b> · <b>${fmt(h.tot, 0)} kWh</b> · IKE ${fmt(h.ike, 0)}<br><span class="muted">${esc(h.cons === "{}" ? "konstruksi default" : h.cons)}</span></p>`).join("")}
        <p class="hint">Ganti konstruksi (tombol Konstruksi di atas) lalu Hitung ulang untuk membandingkan skenario.</p></div>` + method().replace(/<div class="i-meta">.*?<\/h2>/s, "");
  }
  function method() {
    return `<div class="i-meta"><span>Efisiensi energi</span></div><h2>OTTV, RTTV & energi</h2>
      <p class="method"><b>Metode.</b> OTTV/RTTV per SNI 6389:2020: α·Uw·(1−WWR)·TDEK + Uf·WWR·ΔT(5 K) + SC·WWR·SF; SF tabel 8 (kota terdekat), TDEK dari massa konstruksi, SC = SHGC/0,87 × SCeff (rasio radiasi tahunan ber-peneduh vs tanpa peneduh dari ray tracing). Energi AC: 5R1C per ruang dengan setpoint & jadwal (8.760 jam EPW). Indikatif; bukan audit energi.</p>`;
  }
  function open() { controls(); setMode("material"); }
  return { render, open };
}
