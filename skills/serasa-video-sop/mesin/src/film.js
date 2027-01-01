// Film dari data. SOP = daftar shot: resep adegan + tulisan + suara. Angkanya lewat kamus SNI, kameranya dari resep.
import { jepit, rentang, campur, keluar } from './inti.js';
/** resep adegan: SVS.resep['sengkang.kait'] = {gaya, kam, mulai, kabur, tangan, fokus, f, foto, lama, layar(L,a,t,v)} . Diisi berkas di folder resep/ */
export const resep = {};
const m = (t, a, d = 0.35) => keluar(rentang(t, a, a + d)), KT = /\s+/;
/** taksiran lama bicara kalau suaranya belum ada: sekitar 2,7 kata per detik, dibulatkan ke ketukan 0,6 detik */
export const taksir = (teks = '', min = 3) => Math.ceil(Math.max(min, String(teks).split(KT).filter(Boolean).length / 2.7 + 0.9) / 0.6) * 0.6;
const kataKira = (teks, lama) => { const W = String(teks || '').split(KT).filter(Boolean), d = Math.max(0.8, lama - 1.0), o = W.map((_, i) => 0.5 + (d * i) / Math.max(1, W.length)); return [...o, 0.5 + d]; };
/** susun film dari data SOP (globalThis.SOPD) dan waktu suara (globalThis.WAKTU = {lama:{no:detik}, kata:{no:[...]}}) */
export function susun(S = globalThis.SOPD, Wk = globalThis.WAKTU || {}) {
  const KM = globalThis.KAMUS_SNI, pakai = new Set(), isi = (x) => (x == null ? x : Array.isArray(x) ? x.map(isi) : typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, isi(v)])) : typeof x === 'string' ? KM.isi(x, pakai) : x);
  const Q = S.shot.map((s, i) => { const no = i + 1, r = resep[s.resep]; if (!r) throw new Error(`Resep "${s.resep}" belum ada (shot ${no}). Yang ada: ${Object.keys(resep).join(', ')}`); const lama = Wk.lama?.[no] ?? s.lama ?? Math.max(r.minimal || r.lama || 0, taksir(s.suara)); return { ...s, no, r, lama, v: isi(s.label || {}), judul: isi(s.judul), alasan: isi(s.alasan), kata: Wk.kata?.[no] ?? kataKira(s.suara, lama) }; });
  let t0 = 0; for (const q of Q) { q.awal = t0; t0 += q.lama; } const nB = (S.bab || []).length, tepi = {}; for (const q of Q) if (q.bab) { const b = (tepi[q.bab] ??= { a: q.awal, z: 0, no: q.no }); b.z = q.awal + q.lama; }
  const shot = Q.map((q) => { const { r } = q, sk = r.lama ? q.lama / r.lama : 1, kam = (q.kam || r.kam).map((k) => (Array.isArray(k) ? [k[0] * (r.lama ? sk : 1), k[1], k[2]] : k));
    return { no: q.no, resep: q.resep, gaya: r.gaya, lama: q.lama, mulai: q.mulai ?? r.mulai ?? 0, kam, ...(r.kabur ? { kabur: r.kabur } : {}), ...(r.tangan ? { tangan: r.tangan } : {}), ...(r.fokus ? { fokus: r.fokus } : {}), f: { ...r.f, ...q.f }, foto: q.foto ?? r.foto ?? 0.72, penting: q.penting ?? false, sidik: JSON.stringify([q.resep, q.lama, q.mulai, q.kam, q.f, q.v, q.judul, q.alasan, q.bab, q.kata, S.ukuran, S.bab]),
      layar(L, a, t) { r.layar ? r.layar(L, a, t, q.v, q) : L.bayang(); if (q.bab) { const b = tepi[q.bab]; L.progres({ bab: q.bab, jumlah: nB, isi: jepit((q.awal + t - b.a) / (b.z - b.a), 0.02) }); if (b.no === q.no) { const e = m(t, 0.04, 0.34); L.judul({ label: 'Bab ' + q.bab, teks: S.bab[q.bab - 1], a: e, dy: (1 - e) * -26, ...(r.hurufBab ? { u: r.hurufBab } : {}) }); } else L.judulKecil({ label: 'Bab ' + q.bab, teks: S.bab[q.bab - 1] }); }
        if (q.judul) { const e = m(t, 0.10, 0.30), K = q.kata; let n = -1; for (let i = 0; i < K.length - 1; i++) if (t >= K[i] - 0.03) n = i; n = n < 0 ? -1 : t > K[K.length - 1] + 0.10 ? 999 : q.peta ? q.peta[n] : n; L.langkah({ no: q.langkah, teks: q.judul, alasan: q.alasan, a: e, dy: (1 - e) * 34, aktif: n }); } } }; });
  let n = 0; for (const q of Q) if (q.judul) q.langkah = ++n; for (const d of S.dasar || []) { KM.dasar(d); pakai.add(d); }
  return { nama: S.judul, kode: S.kode, fps: 30, shot, lama: t0, dasar: [...pakai].map((d) => KM.dasar(d)) };
}
