/* Uji cek_logika.cjs dengan rumah buatan. Rumah yang benar tidak boleh punya temuan; tiap kesalahan harus ketangkap sebagai jenisnya sendiri.
   node skills/serasa-os/tests/test_logika.cjs */
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const SKRIP = path.join(__dirname, '..', 'scripts', 'cek_logika.cjs'), { periksa, sidik } = require(SKRIP);

/* kotak -> 12 segitiga; tanpa: 'atas' atau 'bawah' = muka itu tidak digambar, seperti dinding di model arsitek */
const kotak = ([x0, y0, z0, x1, y1, z1], tanpa = []) => {
  const P = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], M = { bawah: [0, 1, 2, 3], atas: [4, 5, 6, 7], a: [0, 1, 5, 4], b: [1, 2, 6, 5], c: [2, 3, 7, 6], d: [3, 0, 4, 7] };
  return Object.entries(M).filter(([n]) => !tanpa.includes(n)).flatMap(([, [p, q, r, s]]) => [p, q, r, p, r, s].flatMap(i => P[i]));
};
/* rumah 4 x 3 m satu lantai dengan dak: sloof, plat, dinding di atas plat, balok di atas dinding, dak, toilet di pojok, dan tangga ke dak di luar */
const rumah = () => ({
  'PD-1': ['pondasi', 'PD-P1', [-20, -20, -120, 35, 35, -90]], 'K1-1': ['kolom', 'K1', [0, 0, -90, 15, 15, 310]],
  'SL-1': ['sloof', 'SL-1', [0, 0, -35, 400, 15, -17]], 'PL-0': ['plat', 'PL-1', [0, 0, -17, 400, 300, -5]], 'F-1': ['keramik', 'F-HT', [15, 15, -5, 385, 285, 0]],
  'W-1': ['dinding', 'W-HB10', [15, 0, -5, 400, 15, 280]], 'W-2': ['dinding', 'W-HB10', [0, 285, -5, 400, 300, 280]], 'W-3': ['dinding', 'W-HB10', [0, 15, -5, 15, 285, 280]], 'W-4': ['dinding', 'W-HB10', [385, 15, -5, 400, 285, 280]],
  'W-5': ['dinding', 'W-HB10', [150, 15, -5, 165, 285, 280]],
  'B-1': ['balok', 'B1', [15, 0, 280, 400, 15, 310]], 'B-2': ['balok', 'B1', [0, 285, 280, 400, 300, 310]], 'B-3': ['balok', 'B1', [0, 15, 280, 15, 285, 310]], 'B-4': ['balok', 'B1', [385, 15, 280, 400, 285, 310]], 'B-5': ['balok', 'B1', [150, 15, 280, 165, 285, 310]],
  'PL-1': ['plat', 'PL-1', [0, 0, 310, 400, 300, 322]], 'PB-RD-1': ['plumbing', 'PB-RD', [20, 20, 318, 30, 30, 323]], 'PB-AH': ['plumbing', 'PB-AH3', [21, 21, -60, 29, 29, 319], { sys: 'air-hujan', D: 8 }],
  'PB-BK-1': ['plumbing', 'PB-BK', [10, 10, -100, 60, 60, -50]],
  'SN-KD-1': ['sanitair', 'SN-KD', [20, 200, 0, 87, 236, 74]], 'PB-FD-1': ['plumbing', 'PB-FD', [22, 268, -2, 32, 278, 0]], 'PB-ABK': ['plumbing', 'PB-ABK3', [23, 269, -60, 31, 277, -2], { sys: 'air-bekas', D: 8 }], 'PB-ABK-2': ['plumbing', 'PB-ABK3', [23, 40, -64, 31, 277, -56], { sys: 'air-bekas', D: 8 }],
  'P1-1': ['kusen', 'P1', [385, 120, 0, 400, 210, 240], { r: 'depan (tertutup)' }],
});
const cek = (ubah = () => {}, o = {}, tanpa = {}) => { const M = rumah(); ubah(M); const E = [], T = []; for (const [k, [c, t, b, x]] of Object.entries(M)) { T.push([E.length, Float32Array.from(kotak(b, tanpa[k]))]); E.push({ i: E.length, k, t, n: k, c, b, ...x }); } return periksa(E, T, o); };
const jenis = r => [...new Set(r.temuan.filter(q => !q.boleh).map(q => q.jenis))].sort(), uji = [];
const T = (n, f) => uji.push([n, f]), ada = (j, ubah, o, tanpa) => { const r = cek(ubah, o, tanpa); assert.deepStrictEqual(jenis(r), [].concat(j), JSON.stringify(r.temuan, null, 1)); return r; };

T('rumah yang benar tidak punya temuan', () => ada([]));
T('muka atas dan bawah dinding tidak digambar, tetap kebaca', () => ada([], () => {}, {}, { 'W-1': ['atas', 'bawah'], 'W-3': ['atas'], 'W-5': ['bawah'] }));
T('dinding berhenti di plafon', () => { const r = ada('dinding', M => { M['W-5'][2][5] = 260; }); assert.strictEqual(r.temuan.length, 1); assert.strictEqual(r.temuan[0].cm, 20); assert.ok(Math.abs(r.temuan[0].m - 2.7) < .3, r.temuan[0].ket); });
T('dinding di bawah jendela atau pintu bukan dinding pendek', () => ada([], M => { M['W-4'][2][5] = 0; M['W-4b'] = ['dinding', 'W-HB10', [385, 15, 240, 400, 285, 280]]; M['P1-1'][2] = [385, 15, 0, 400, 285, 240]; }));
T('parapet yang tidak punya atap boleh berhenti di mana saja', () => ada([], M => { M['W-9'] = ['dinding', 'W-HB10', [0, 0, 322, 400, 10, 422]]; }));
T('dinding mulai dari lantai jadi', () => { const r = ada('alas', M => { M['W-5'][2][2] = 0; }); assert.strictEqual(r.temuan[0].cm, 5); });
T('dinding ngambang', () => ada('ngambang', M => { M['W-5'][2][2] = 15; }));
T('lantai tanpa plat', () => { const r = ada('beton', M => { M['PL-0'][2] = [0, 0, -17, 165, 300, -5]; M['SL-2'] = ['sloof', 'SL-1', [165, 285, -35, 400, 300, -5]]; M['SL-3'] = ['sloof', 'SL-1', [385, 0, -35, 400, 285, -5]]; M['SL-4'] = ['sloof', 'SL-1', [165, 0, -17, 385, 15, -5]]; }); assert.ok(r.temuan[0].m2 > 4 && r.temuan[0].m2 < 7, r.temuan[0].ket); });
T('tangga cuma keramik', () => ada('beton', M => { for (let i = 0; i < 8; i++) M['FT-' + i] = ['lantai', 'FT-TG', [420 + i * 28, 40, 20 + i * 18, 448 + i * 28, 140, 38 + i * 18]]; }));
T('tangga dengan betonnya', () => ada([], M => { for (let i = 0; i < 8; i++) { M['FT-' + i] = ['lantai', 'FT-TG', [420 + i * 28, 40, 33 + i * 18, 448 + i * 28, 140, 38 + i * 18]]; M['TG-' + i] = ['tangga', 'TG-B1', [420 + i * 28, 40, 5 + i * 18, 448 + i * 28, 140, 33 + i * 18]]; } }));
T('balok tidak ketemu kolom', () => ada('celah', M => { M['B-1'][2][0] = 17; }));
T('floor drain belum ada', () => { const r = ada('fd', M => { delete M['PB-FD-1']; }); assert.ok(r.temuan.some(q => /belum ada benda floor drain/.test(q.ket))); });
T('kamar mandi tanpa buangan sama sekali', () => { const r = ada('fd', M => { delete M['PB-FD-1']; delete M['PB-ABK']; delete M['PB-ABK-2']; }); assert.ok(/belum punya floor drain/.test(r.temuan[0].ket)); });
T('floor drain di tengah ruang', () => ada('fd', M => { for (const k of ['PB-FD-1', 'PB-ABK']) { M[k][2][0] += 50; M[k][2][3] += 50; M[k][2][1] -= 120; M[k][2][4] -= 120; } M['PB-ABK-2'][2] = [73, 40, -64, 81, 157, -56]; M['PB-BK-1'][2][3] = 90; }));
T('dak tanpa roof drain', () => ada('rd', M => { delete M['PB-RD-1']; delete M['PB-AH']; }));
T('pipa buntu', () => { const r = ada('pipa', M => { M['PB-AK'] = ['plumbing', 'PB-AK4', [200, 100, -60, 211, 220, -49], { sys: 'air-kotor', D: 11 }]; }); assert.strictEqual(r.temuan.length, 2); });
T('pipa keluar persil berakhir di sambungan saluran kota', () => {
  const keluar = M => { M['PB-KL'] = ['plumbing', 'PB-ABK4', [60, 30, -90, 460, 41, -79], { sys: 'air-bekas', D: 11 }]; }; ada('pipa', keluar); ada([], M => { keluar(M); M['PB-SK-1'] = ['plumbing', 'PB-SK', [455, 10, -110, 515, 60, -60]]; });
});
T('pipa air bersih tanpa kran', () => ada('pipa', M => { M['PB-AB'] = ['plumbing', 'PB-AB12', [300, 280, -30, 302, 282, 60], { sys: 'air-bersih', D: 2 }]; }));
const vent = z => M => { M['PB-VT'] = ['plumbing', 'PB-VT', [200, 100, -60, 205, 105, z], { sys: 'vent', D: 5 }]; M['PB-BK-2'] = ['plumbing', 'PB-BK', [180, 80, -100, 230, 130, -58]]; };
T('vent di atas dak yang dipakai orang', () => { ada([], vent(540)); const r = ada('vent', vent(360)); assert.ok(/minimal 200/.test(r.temuan[0].ket), r.temuan[0].ket); });
T('vent berhenti di atas plafon', () => { const r = ada('vent', vent(290)); assert.ok(/di bawah atap/.test(r.temuan[0].ket), r.temuan[0].ket); });
T('kusen terbuka dan tertutup', () => ada('ganda', M => { M['P1-1b'] = ['kusen', 'P1', [310, 120, 0, 385, 125, 240], { r: 'depan (terbuka)' }]; }));
const tipe = n => ({ tipe: Object.fromEntries([...Array(n)].map((_, i) => ['K1-' + i, { g: 'kolom', b: 150, h: 300, n: 6 + 2 * i, d: 13, sk: [8, 150, 200] }])) });
T('tiga variasi besi boleh, empat tidak', () => { ada([], () => {}, { struktur: tipe(3) }); ada('besi', () => {}, { struktur: tipe(4) }); ada([], () => {}, { struktur: tipe(4), boleh: { besi: { 'kolom 150x300': 'disetujui PA' } } }); });
T('tipe yang tidak dipasang tidak dihitung', () => ada([], () => {}, { struktur: { ...tipe(4), batang: [{ s: 'K1-0' }, { s: 'x' }], penampang: { x: { tipe: 'K1-1' } } } }));
/* ---------- yang sah tidak boleh dilaporkan, dan pasangannya yang salah tetap harus ketangkap ---------- */
const atap = z => M => { M['W-9'] = ['dinding', 'W-HB10', [0, 0, 322, 400, 10, 422]]; M['R-1'] = ['atap', 'R-AT', [-20, -20, z, 420, 14, z + 4]]; };
T('kepala dinding di bawah genteng: setebal rangkanya boleh, lebih dari itu celah', () => { ada([], atap(432)); ada('dinding', atap(444)); });
T('dinding yang kepalanya ring balok sudah selesai di situ', () => { const M = b => m => { m['W-5'][2][5] = 260; if (b) m['B-6'] = ['balok', 'B2', [150, 15, 245, 165, 285, 260]]; }; ada([], M(1)); ada('dinding', M(0)); });
const dek = n => M => { M['DK-1'] = ['lantai', 'F-DK', [430, 40, 2, 630, 240, 5]]; for (let i = 0; i < n; i++) M['TB-' + i] = ['plat', 'PL-TB', [430 + i * 63, 40, -10, 441 + i * 63, 240, 2]]; };
T('decking di atas tumpuan beton boleh, tanpa tumpuan tidak', () => { ada([], dek(4)); ada('beton', dek(0)); });
const rak = z => M => { M['W-1 · kayu'] = ['dinding', 'W-HB10', [165, 15, z, 385, z > 60 ? 285 : 75, z + 5]]; };
T('bangku yang menyatu dengan dinding bukan lantai, lantai di 85 cm tanpa beton iya', () => { ada([], rak(30)); assert.ok(jenis(cek(rak(80))).includes('beton')); });
const tirai = t => M => { M['X-1'] = ['dinding', undefined, [250, 150, 0, 350, 150 + t, 200]]; };
T('bidang tanpa kode dan tanpa tebal diabaikan, dinding tanpa kode tetap diperiksa', () => { ada([], tirai(0)); ada('dinding', tirai(10)); });
const akses = p => M => { M['W-5'][2][5] = 210; M['W-5b'] = ['dinding', 'W-HB10', [150, 15, 210, 165, 100, 280]]; M['W-5c'] = ['dinding', 'W-HB10', [150, 160, 210, 165, 285, 280]]; if (p) M['P-LK-1'] = ['lain', 'P-LK', [150, 100, 210, 152.5, 160, 280]]; };
T('pintu akses di satu muka dinding dihitung bukaan', () => { ada([], akses(1)); ada('dinding', akses(0)); });
T('dinding mulai dari lantai jadi cuma dilaporkan kalau panjangnya 1 m lebih', () => ada([], M => { M['W-5'][2][4] = 225; M['W-5b'] = ['dinding', 'W-HB10', [150, 225, 0, 165, 285, 280]]; }));
const talang = n => M => { M[n] = ['lantai', 'F-TL', [430, 40, 200, 480, 200, 215]]; M['K9'] = ['kolom', 'K1', [430, 40, -90, 445, 55, 200]]; };
T('talang beton menopang dirinya, talang seng tidak', () => { ada([], talang('Talang beton 1')); ada('beton', talang('Talang seng 1')); });
T('taman dan jalan di luar tidak butuh plat', () => ada([], M => { M['F-LL-1'] = ['lantai', 'F-LL', [430, 40, -20, 630, 240, -15]]; }));

const lepas = (n, c, b, x = {}) => M => { M[n] = [c, null, b, { k: null, n: n + ' (belum berkode)', ...x }]; };
T('kipas yang menggantung tanpa kode ketangkap, apa pun kelas tebakannya', () => { for (const c of ['lain', 'lantai', 'rangka']) { const r = ada('gantung', lepas('kipas', c, [200, 80, 240, 340, 220, 270])); assert.strictEqual(r.temuan.length, 1); assert.ok(/140 x 140 x 30 cm di \+2.40, 240 cm di atas lantai/.test(r.temuan[0].ket), r.temuan[0].ket); } });
T('lampu berkode, kap yang nempel ke titik berkode, kursi, dan bidang tipis bukan temuan', () => ada([], M => {
  M['E40-1'] = ['listrik', 'E40', [200, 80, 240, 340, 220, 270]]; M['E17-1'] = ['listrik', 'E17', [60, 120, 276, 72, 132, 280]]; lepas('kap', 'lain', [56, 116, 230, 76, 136, 276])(M);
  lepas('kursi', 'lain', [300, 200, 0, 345, 245, 90])(M); lepas('garis', 'lain', [200, 60, 250, 340, 60, 270])(M); }));

T('yang disetujui PA tetap dicatat tapi tidak dihitung', () => { const M = M => { M['W-5'][2][5] = 260; }, r = ada('dinding', M), l = r.temuan[0].letak; ada([], M, { boleh: { dinding: { [l]: 'sekat rendah' } } }); assert.strictEqual(cek(M, { boleh: { dinding: { [l]: 'sekat rendah' } } }).temuan.length, 1); });

T('satu jenis diizinkan semua, misalnya rumah kayu', () => ada([], M => { M['PL-0'][2] = [0, 0, -17, 165, 300, -5]; M['SL-3'] = ['sloof', 'SL-1', [385, 0, -35, 400, 285, -5]]; }, { boleh: { beton: { '*': 'rumah kayu' }, dinding: { '*': 'x' }, ngambang: { '*': 'x' }, alas: { '*': 'x' } } }));
T('perintahnya: tulis hasil, catat izin atas nama orang, tolak AI', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'logika-')), M = rumah(); M['W-5'][2][5] = 260; fs.mkdirSync(path.join(d, 'viewport')); const E = [], v = [], ch = [];
  for (const [k, [c, t, b, x]] of Object.entries(M)) { const p = kotak(b); v.push(...p); ch.push([E.length, 0, p.length / 3, p.length / 3]); E.push({ i: E.length, k, t, n: k, c, b, ...x }); }
  // bentuk model.json dari paket.py: letak titik dalam 0,1 cm, lalu nomor titik per elemen
  const b = Buffer.concat([Buffer.from(Int16Array.from(v.map(q => Math.round(q * 10))).buffer), ...ch.map(([, , n]) => Buffer.from(Uint16Array.from({ length: n }, (_, i) => i).buffer))]).toString('base64');
  fs.writeFileSync(path.join(d, 'viewport/elemen.json'), JSON.stringify(E)); fs.writeFileSync(path.join(d, 'viewport/model.json'), JSON.stringify({ b, np: v.length * 2, o: [0, 0, 0], u: .1, ch, mats: [{}] }));
  const jalan = (...a) => { const r = spawnSync('node', [SKRIP, d, ...a], { encoding: 'utf8' }); return [r.status, r.stdout + r.stderr]; }, J = () => JSON.parse(fs.readFileSync(path.join(d, 'logika.json')));
  let [s, t] = jalan('--lihat'); assert.strictEqual(s, 0, t); assert.ok(/1 hal harus dilihat/.test(t), t); assert.ok(!fs.existsSync(path.join(d, 'logika.json')));
  jalan(); assert.strictEqual(J().temuan.length, 1); assert.strictEqual(J().sidik, sidik(d)); const l = J().temuan[0].letak;
  for (const x of [['--boleh', `dinding ${l}`], ['--boleh', `dinding ${l}`, '--oleh', 'AI', '--bukti', 'x'], ['--boleh', 'dindng 1:1,1', '--oleh', 'Rani', '--bukti', 'x'], ['--boleh', 'dinding sana', '--oleh', 'Rani', '--bukti', 'x']]) assert.strictEqual(jalan(...x)[0], 2, x.join(' '));
  [s, t] = jalan('--boleh', `dinding ${l}`, '--oleh', 'Rani', '--bukti', 'sekat rendah'); assert.ok(/Tidak ada temuan. 1 lagi sengaja begitu/.test(t), t); assert.strictEqual(J().sidik, sidik(d)); fs.rmSync(d, { recursive: true });
});

let gagal = 0; for (const [n, f] of uji) try { f(); console.log('ok   ' + n); } catch (e) { gagal++; console.log('GAGAL ' + n + '\n' + String(e.message).split('\n').slice(0, 40).join('\n')); }
console.log(gagal ? `${gagal} dari ${uji.length} gagal` : `semua lulus (${uji.length})`); process.exit(gagal ? 1 : 0);
