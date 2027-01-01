// Pemuat aset: semua aset disimpan sebagai skrip berisi base64 supaya bisa dibuka langsung dari folder (file://)
import { THREE } from './inti.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { clone as klonKerangka } from 'three/addons/utils/SkeletonUtils.js';
const G = (globalThis.__ASET = globalThis.__ASET || {});
const biner = async (k) => { const a = G[k]; if (!a) throw new Error('Aset belum dimuat: ' + k); const r = await fetch(a.startsWith('data:') ? a : 'data:application/octet-stream;base64,' + a); let b = await r.arrayBuffer(); const u = new Uint8Array(b, 0, 2); if (u[0] === 0x1f && u[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); return b; };
const simpan = new Map(), sekali = (k, f) => { if (!simpan.has(k)) simpan.set(k, f()); return simpan.get(k); };
export const punya = (k) => !!G[k];
export const gambar = (k, balik = true) => sekali('g:' + k + balik, async () => { if (!G[k]) throw new Error('Tekstur belum dimuat: ' + k); return createImageBitmap(new Blob([await biner(k)]), { imageOrientation: balik ? 'flipY' : 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); });
/** gltf:true untuk tekstur yang dipakai mesh GLB (sumbu v terbalik) */
const TX = new Map();
export const tekstur = (k, o = {}) => { const kk = k + JSON.stringify(o); if (!TX.has(kk)) TX.set(kk, buatTekstur(k, o)); return TX.get(kk); };
async function buatTekstur(k, { warna = false, ulang = null, saring = 16, jepitU = false, gltf = false } = {}) { const b = await gambar(k, !gltf), t = new THREE.Texture(b); t.flipY = false; t.colorSpace = warna ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = jepitU ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.anisotropy = saring; if (ulang) t.repeat.set(ulang[0], ulang[1]); t.needsUpdate = true; return t; }
/** rerata warna tekstur dalam ruang linear, supaya albedo bisa dipatok ke nilai nyata */
export const rerata = (k) => sekali('r:' + k, async () => { const b = await gambar(k, true), c = new OffscreenCanvas(48, 48), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0, 48, 48); const d = g.getImageData(0, 0, 48, 48).data, o = [0, 0, 0]; let n = 0; const f = (x) => ((x /= 255) <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4)); for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 128) { o[0] += f(d[i]); o[1] += f(d[i + 1]); o[2] += f(d[i + 2]); n++; } return o.map((x) => x / Math.max(1, n)); });
export const glb = (k) => sekali('m:' + k, async () => new Promise(async (ok, gagal) => { try { new GLTFLoader().parse(await biner(k), '', ok, gagal); } catch (e) { gagal(e); } }));
export const klon = (o) => klonKerangka(o);
export async function lingkungan(r) { return sekali('env', async () => { const L = new HDRLoader(), d = L.parse(await biner('env')), t = new THREE.DataTexture(d.data, d.width, d.height, THREE.RGBAFormat, d.type); t.mapping = THREE.EquirectangularReflectionMapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.flipY = true; t.needsUpdate = true; const p = new THREE.PMREMGenerator(r), e = p.fromEquirectangular(t).texture; p.dispose(); return e; }); }
export const langit = () => sekali('langit', async () => JSON.parse(new TextDecoder().decode(await biner('langit'))));
/** suara dari pak aset (mp3/wav/m4a base64) → AudioBuffer */
export const suara = (k) => sekali('s:' + k, async () => new OfflineAudioContext(2, 48000, 48000).decodeAudioData((await biner(k)).slice(0)));
/** gabung potongan suara jadi satu trek. L: [{k atau buffer, mulai, keras, masuk, keluar}] */
export async function rakitSuara(L, lama) { const c = new OfflineAudioContext(2, Math.ceil(lama * 48000), 48000), km = c.createDynamicsCompressor(); km.threshold.value = -14; km.ratio.value = 3; km.connect(c.destination); for (const x of L) { const s = c.createBufferSource(), g = c.createGain(), k = x.keras ?? 1; s.buffer = x.buffer || (await suara(x.k)); const l = s.buffer.duration, m = x.mulai || 0; g.gain.setValueAtTime(x.masuk ? 0 : k, m); if (x.masuk) g.gain.linearRampToValueAtTime(k, m + x.masuk); if (x.keluar) { const e = Math.min(lama, m + l); g.gain.setValueAtTime(k, Math.max(m, e - x.keluar)); g.gain.linearRampToValueAtTime(0, e); } s.connect(g).connect(km); s.start(m); } return c.startRendering(); }
