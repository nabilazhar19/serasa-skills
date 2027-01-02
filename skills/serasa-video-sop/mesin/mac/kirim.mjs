// Kirim video jadi dari Mac ke Telegram lewat link unggah sekali pakai (dari alat kirim_berkas konektor Markas Telegram, url dan isi dikosongkan).
//   ego_run : const T = await import('file:///…/_mesin/v2/kirim.mjs'); await T.kirim('03 Kait Sengkang', LINK);
//   terminal: node kirim.mjs "../../03 Kait Sengkang/keluar/final.mp4" "LINK"
// Batas bot Telegram 50 MB. Yang lebih besar dikompres dulu ke berkas sementara, berkas asli tidak disentuh.
import fs from 'node:fs/promises'; import os from 'node:os'; import path from 'node:path'; import { execFile } from 'node:child_process'; import { promisify } from 'node:util'; import { fileURLToPath, pathToFileURL } from 'node:url';
const AKAR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), BATAS = 49e6, jalan = promisify(execFile);

/** durasi (detik) dari kotak mvhd di mp4, 0 kalau tidak ketemu */
export function durasi(b) { const i = b.indexOf('mvhd'); if (i < 0) return 0; const v1 = b[i + 4] === 1, s = b.readUInt32BE(i + (v1 ? 24 : 16)), d = v1 ? Number(b.readBigUInt64BE(i + 28)) : b.readUInt32BE(i + 20); return s ? Math.round(d / s) : 0; }

async function kecilkan(f, detik, map) {
  const k = path.join(map, 'kirim.mp4'), kbps = Math.floor((BATAS * 0.9 * 8) / Math.max(detik, 1) / 1000) - 160;
  try { await jalan('ffmpeg', ['-v', 'error', '-y', '-i', f, '-c:v', 'libx264', '-preset', 'medium', '-b:v', `${kbps}k`, '-maxrate', `${kbps}k`, '-bufsize', `${kbps * 2}k`, '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', k]); }
  catch (e) { if (e.code !== 'ENOENT') throw e; await jalan('/usr/bin/avconvert', ['--source', f, '--output', k, '--preset', 'Preset1280x720', '--replace']); } // ffmpeg tidak ada: pakai bawaan macOS
  return fs.readFile(k);
}

/** berkas: nama folder proyek (diambil keluar/final.mp4) atau path .mp4. link: sekali pakai, berlaku 30 menit */
export async function kirim(berkas, link, { lebar = 1080, tinggi = 1920 } = {}) {
  if (!/^https:\/\/hq\.serasa\.cloud\/unggah\/\w+$/.test(link || '')) throw new Error('Link unggah salah. Minta lewat kirim_berkas tanpa url dan isi.');
  const f = berkas.endsWith('.mp4') ? path.resolve(berkas) : `${AKAR}/${berkas}/keluar/final.mp4`, asli = await fs.readFile(f), detik = durasi(asli), map = await fs.mkdtemp(path.join(os.tmpdir(), 'kirim-sop-'));
  try {
    const isi = asli.length > BATAS ? await kecilkan(f, detik, map) : asli; if (isi.length > BATAS) throw new Error(`Masih ${(isi.length / 1e6).toFixed(1)} MB sesudah dikompres, batasnya 49 MB.`);
    const u = new URL(link); u.searchParams.set('w', lebar); u.searchParams.set('h', tinggi); if (detik) u.searchParams.set('d', detik);
    const r = await fetch(u, { method: 'PUT', headers: { 'content-type': 'video/mp4' }, body: isi }), j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) throw new Error(`Gagal kirim (${r.status}): ${j.salah || 'jembatan tidak menjawab'}`);
    console.log(`terkirim ke Telegram: ${path.basename(f)}, ${detik} detik, ${(isi.length / 1e6).toFixed(1)} MB${isi === asli ? '' : ' (dikompres dari ' + (asli.length / 1e6).toFixed(1) + ' MB)'}`); return true;
  } finally { await fs.rm(map, { recursive: true, force: true }); }
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) kirim(process.argv[2] || '', process.argv[3]).catch((e) => { console.error(e.message); process.exit(1); });
