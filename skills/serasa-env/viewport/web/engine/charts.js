// engine/charts.js - grafik SVG ringan untuk panel laporan (garis 24 jam, batang horizontal) + warna sel tabel.
import { cmap, fmt } from "/engine/common.js";

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const rgb = (k) => `rgb(${k.map((x) => Math.round(x * 255)).join(",")})`;
// warna latar sel + warna teks yang kontras
export function cell(map, t, alpha = 1) {
  const k = cmap(map, t), L = 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2];
  return `background:${alpha < 1 ? `rgba(${k.map((x) => Math.round(x * 255)).join(",")},${alpha})` : rgb(k)};color:${L < 0.5 && alpha > 0.6 ? "#fff" : "#1d1d1f"}`;
}
export const PALETTE = ["#0071e3", "#ff9f0a", "#34c759", "#af52de", "#ff3b30", "#5ac8fa", "#a2845e", "#ff2d55", "#30b0c7", "#8e8e93", "#ffcc00", "#5856d6", "#64d2ff", "#bf5af2"];

// series: [{ name, color, data[24], width, dash }]; opt: { lo, hi, limit, limitLabel, vline, unit, h }
export function lineChart(series, opt = {}) {
  const W = 420, H = opt.h || 190, l = 30, r = 8, t = 10, b = 22, all = series.flatMap((s) => s.data).filter(isFinite).concat(opt.limit != null ? [opt.limit] : []);
  const lo = opt.lo ?? Math.floor(Math.min(...all) - 0.5), hi = opt.hi ?? Math.ceil(Math.max(...all) + 0.5), n = series[0] ? series[0].data.length : 24;
  const X = (h) => l + h * (W - l - r) / (n - 1), Y = (v) => t + (hi - v) * (H - t - b) / (hi - lo || 1);
  const step = (hi - lo) > 12 ? 4 : (hi - lo) > 6 ? 2 : 1;
  let g = "";
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) g += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="#ececf0"/><text x="${l - 4}" y="${Y(v) + 3}" text-anchor="end">${v}</text>`;
  for (let h = 0; h < n; h += 3) g += `<text x="${X(h)}" y="${H - 6}" text-anchor="middle">${String(h).padStart(2, "0")}:00</text>`;
  if (opt.limit != null) g += `<rect x="${l}" y="${t}" width="${W - l - r}" height="${Math.max(0, Y(opt.limit) - t)}" fill="rgba(255,59,48,.06)"/><line x1="${l}" x2="${W - r}" y1="${Y(opt.limit)}" y2="${Y(opt.limit)}" stroke="#ff3b30" stroke-dasharray="4 3"/><text x="${W - r}" y="${Y(opt.limit) - 3}" text-anchor="end" style="fill:#ff3b30">${esc(opt.limitLabel || "batas " + fmt(opt.limit, 1))}</text>`;
  if (opt.vline != null) g += `<line x1="${X(opt.vline)}" x2="${X(opt.vline)}" y1="${t}" y2="${H - b}" stroke="#1d1d1f" stroke-width="1" stroke-dasharray="2 2"/>`;
  for (const s of series) g += `<polyline fill="none" stroke="${s.color}" stroke-width="${s.width || 1.8}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""} stroke-linejoin="round" points="${s.data.map((v, h) => `${X(h).toFixed(1)},${Y(v).toFixed(1)}`).join(" ")}"/>`;
  return `<svg class="chart" viewBox="0 0 ${W} ${H}">${g}</svg><div class="lgd">${series.filter((s) => s.name).map((s) => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("")}</div>`;
}

// rows: [{ name, vals:[v1, v2?] }], colors per seri, opt: { limit, lo, hi, names:[seri] }
export function barChart(rows, opt = {}) {
  const W = 420, rowH = opt.two ? 18 : 15, l = 118, r = 30, t = 6, H = t + rows.length * (rowH + 5) + 22, cols = opt.colors || ["#149b86", "#ff9f0a"];
  const lo = opt.lo ?? 0, hi = opt.hi ?? Math.ceil(Math.max(...rows.flatMap((x) => x.vals).filter(isFinite)) + 1), X = (v) => l + (v - lo) * (W - l - r) / (hi - lo);
  let g = "";
  for (let v = Math.ceil(lo / 5) * 5; v <= hi; v += 5) g += `<line x1="${X(v)}" x2="${X(v)}" y1="${t}" y2="${H - 20}" stroke="#ececf0"/><text x="${X(v)}" y="${H - 6}" text-anchor="middle">${v}</text>`;
  rows.forEach((x, i) => { const y = t + i * (rowH + 5), bh = opt.two ? rowH / 2 - 1 : rowH;
    g += `<text x="${l - 6}" y="${y + rowH / 2 + 3}" text-anchor="end" style="fill:#3a3a3c">${esc(x.name.length > 20 ? x.name.slice(0, 19) + "…" : x.name)}</text>`;
    x.vals.forEach((v, k) => { if (!isFinite(v)) return; const over = opt.limit != null && v > opt.limit; g += `<rect x="${l}" y="${y + k * (bh + 2)}" width="${Math.max(1, X(v) - l)}" height="${bh}" rx="2" fill="${over && !opt.two ? "#ff3b30" : cols[k]}"/>`;
      if (!opt.two || k === x.vals.length - 1) g += `<text x="${X(v) + 3}" y="${y + k * (bh + 2) + bh / 2 + 3}" style="fill:#1d1d1f">${fmt(v, 1)}</text>`; }); });
  if (opt.limit != null) g += `<line x1="${X(opt.limit)}" x2="${X(opt.limit)}" y1="${t - 2}" y2="${H - 20}" stroke="#ff3b30" stroke-dasharray="4 3"/>`;
  return `<svg class="chart" viewBox="0 0 ${W} ${H}">${g}</svg>${opt.names ? `<div class="lgd">${opt.names.map((n, k) => `<span><i style="background:${cols[k]}"></i>${esc(n)}</span>`).join("")}${opt.limit != null ? `<span><i style="background:#ff3b30"></i>batas ${fmt(opt.limit, 1)} °C</span>` : ""}</div>` : ""}`;
}

export const hh = (h) => `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round((h % 1) * 60)).padStart(2, "0")}`;
// ringkas daftar jam: [10,11,12,15] -> "10:00–12:00, 15:00"
export function hourRanges(hs) {
  if (!hs.length) return "Tidak ada"; const out = []; let a = hs[0], p = hs[0];
  for (const h of hs.slice(1).concat([null])) { if (h === p + 1) { p = h; continue; } out.push(a === p ? hh(a) : `${hh(a)}–${hh(p)}`); a = p = h; }
  return out.join(", ");
}
