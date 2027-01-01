// Perekam: gambar satu-satu frame lalu langsung diencode di GPU (H.264) jadi .mp4. Semua di komputer ini.
import { Output, Mp4OutputFormat, BufferTarget, StreamTarget, CanvasSource, AudioBufferSource, canEncodeVideo } from 'mediabunny';
// jeda antar frame yang tidak diperlambat browser walau tabnya di belakang
const nafas = () => new Promise((r) => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); r(); }; c.port2.postMessage(0); });
/** o: {kanvas, fps, jumlah, gambar(i,t), mbps, audio:AudioBuffer|null, maju({i,jumlah,sisa}), batal():bool, berkas:FileSystemFileHandle|null} */
export async function rekam(o) {
  const { kanvas, fps = 30, jumlah, gambar, mbps = 24, audio = null, maju, batal, berkas = null } = o; let tulis = null, target;
  if (berkas) { tulis = await berkas.createWritable(); target = new StreamTarget(new WritableStream({ write: (c) => tulis.write({ type: 'write', position: c.position, data: c.data }) }), { chunked: true }); } else target = new BufferTarget();
  let hw = 'prefer-hardware'; if (!(await canEncodeVideo('avc', { width: kanvas.width, height: kanvas.height, bitrate: mbps * 1e6, hardwareAcceleration: hw }).catch(() => false))) hw = 'no-preference'; // tanpa encoder GPU tetap jalan, cuma lebih lambat
  const out = new Output({ format: new Mp4OutputFormat({ fastStart: berkas ? false : 'in-memory' }), target }), v = new CanvasSource(kanvas, { codec: 'avc', bitrate: mbps * 1e6, keyFrameInterval: 1, latencyMode: 'quality', hardwareAcceleration: hw }); out.addVideoTrack(v, { frameRate: fps }); let a = null; if (audio) { a = new AudioBufferSource({ codec: 'aac', bitrate: 192000 }); out.addAudioTrack(a); } await out.start(); if (a) { await a.add(audio); a.close(); }
  const t0 = performance.now(); for (let i = 0; i < jumlah; i++) { if (batal?.()) { await out.cancel(); if (tulis) await tulis.abort?.(); return null; } await gambar(i, i / fps); await v.add(i / fps, 1 / fps); const l = (performance.now() - t0) / 1000; maju?.({ i: i + 1, jumlah, lewat: l, sisa: (l / (i + 1)) * (jumlah - i - 1) }); if (i % 2 === 0) await nafas(); }
  v.close(); await out.finalize(); if (tulis) { await tulis.close(); return true; } return new Blob([target.buffer], { type: 'video/mp4' });
}
