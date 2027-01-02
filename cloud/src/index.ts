/*
 * Worker Serasa OS.
 *
 * klien.serasa.cloud/<slug>-<token>          halaman klien (analisis lingkungan) satu proyek
 * klien.serasa.cloud/<slug>-<token>/data/... berkas rilis env proyek itu, dibaca dari R2
 * klien.serasa.cloud/_terbit/...              kiriman rilis dari komputer kantor (token terbit)
 * klien.serasa.cloud/_kerja/<proyek>/...      AI membaca catatan dan menandai sudah dikerjakan (token terbit)
 * os.serasa.cloud/api/...                    API tim (wajib lolos Cloudflare Access)
 * os.serasa.cloud/...                        aplikasi tim (aset statis), juga wajib lolos Access
 *
 * Link klien: token acak 16 huruf/angka. Token salah, dicabut, atau kedaluwarsa dijawab sama persis
 * (404 "Link tidak aktif"), supaya tidak membocorkan proyek mana yang ada.
 */

import { type Elemen, beda } from "./beda.ts";
import { gambarLapangan, layaniBersama, rilisSah, tutupHarga } from "./bersama.ts";

type Identitas = { akun: string; jenis: "orang" | "mesin" };

const TOKEN = /^[A-Za-z0-9]{16}$/;
const BERKAS_AMAN = /^[A-Za-z0-9][A-Za-z0-9._/-]{0,180}$/;
const RILIS_DISIMPAN = 2;

/* ---------- alat kecil ---------- */
const json = (data: unknown, status = 200): Response =>
	new Response(JSON.stringify(data), {
		status,
		headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
	});

const esc = (s: string): string =>
	s.replace(
		/[&<>"']/g,
		(c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] ?? c,
	);

const HURUF = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
export const buatToken = (panjang = 16): string => {
	let t = "";
	while (t.length < panjang) {
		for (const b of crypto.getRandomValues(new Uint8Array(panjang + 8))) {
			if (b < 248 && t.length < panjang) t += HURUF[b % 62];
		}
	}
	return t;
};

export const buatSlug = (nama: string): string =>
	nama
		.toLowerCase()
		.normalize("NFKD")
		.replace(/[^a-z0-9]+/g, "-")
		.replace(/^-+|-+$/g, "")
		.slice(0, 40)
		.replace(/-+$/g, "") || "proyek";

const tipeBerkas = (nama: string): string => {
	const ext = nama.split(".").pop()?.toLowerCase() ?? "";
	return (
		{
			json: "application/json; charset=utf-8",
			gz: "application/gzip",
			bin: "application/octet-stream",
			glb: "model/gltf-binary",
			png: "image/png",
			jpg: "image/jpeg",
			webp: "image/webp",
			pdf: "application/pdf",
			epw: "text/plain; charset=utf-8",
			txt: "text/plain; charset=utf-8",
		}[ext] ?? "application/octet-stream"
	);
};

/* ---------- Cloudflare Access: periksa JWT di header Cf-Access-Jwt-Assertion ---------- */
type Jwk = JsonWebKey & { kid?: string };
let kunciCache: { tim: string; sampai: number; kunci: Jwk[] } | null = null;

const b64url = (s: string): Uint8Array => {
	const b = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
	return Uint8Array.from(b, (c) => c.charCodeAt(0));
};

const ambilKunci = async (tim: string, paksa = false): Promise<Jwk[]> => {
	if (!paksa && kunciCache && kunciCache.tim === tim && kunciCache.sampai > Date.now())
		return kunciCache.kunci;
	const r = await fetch(`https://${tim}.cloudflareaccess.com/cdn-cgi/access/certs`);
	if (!r.ok) throw new Error("kunci Access tidak bisa diambil");
	const isi = (await r.json()) as { keys?: Jwk[] };
	kunciCache = { tim, sampai: Date.now() + 3600_000, kunci: isi.keys ?? [] };
	return kunciCache.kunci;
};

export const periksaAccess = async (req: Request, env: Env): Promise<Identitas | null> => {
	const jwt = req.headers.get("cf-access-jwt-assertion");
	if (!jwt || !env.ACCESS_AUD || env.ACCESS_AUD.startsWith("ISI-")) return null;
	const [h, p, s] = jwt.split(".");
	if (!h || !p || !s) return null;
	let kepala: { alg?: string; kid?: string };
	let isi: {
		aud?: string | string[];
		exp?: number;
		nbf?: number;
		iss?: string;
		email?: string;
		common_name?: string;
	};
	try {
		kepala = JSON.parse(new TextDecoder().decode(b64url(h)));
		isi = JSON.parse(new TextDecoder().decode(b64url(p)));
	} catch {
		return null;
	}
	if (kepala.alg !== "RS256") return null;
	const aud = Array.isArray(isi.aud) ? isi.aud : [isi.aud];
	const kini = Math.floor(Date.now() / 1000);
	if (!aud.includes(env.ACCESS_AUD)) return null;
	if (!isi.exp || isi.exp < kini - 30 || (isi.nbf && isi.nbf > kini + 30)) return null;
	if (isi.iss !== `https://${env.ACCESS_TIM}.cloudflareaccess.com`) return null;
	const cocok = async (paksa: boolean): Promise<boolean> => {
		const k = (await ambilKunci(env.ACCESS_TIM, paksa)).find((x) => x.kid === kepala.kid);
		if (!k) return false;
		const kunci = await crypto.subtle.importKey(
			"jwk",
			k,
			{ name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
			false,
			["verify"],
		);
		return crypto.subtle.verify(
			"RSASSA-PKCS1-v1_5",
			kunci,
			b64url(s),
			new TextEncoder().encode(`${h}.${p}`),
		);
	};
	let sah = false;
	try {
		sah = (await cocok(false)) || (await cocok(true)); // kunci Access dirotasi: ambil ulang sekali
	} catch {
		return null;
	}
	if (!sah) return null;
	if (isi.email) return { akun: isi.email.toLowerCase(), jenis: "orang" };
	if (isi.common_name) return { akun: `mesin:${isi.common_name}`, jenis: "mesin" };
	return null;
};

/* ---------- data ---------- */
type BarisTautan = {
	token: string;
	proyek_id: string;
	modul: string;
	peran: string | null;
	pin_hash: string | null;
	pin_gagal: number;
	pin_blokir: string | null;
	kedaluwarsa: string | null;
	dicabut: string | null;
	nama: string;
	slug: string;
};

const sha256 = async (teks: string): Promise<string> => {
	const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(teks));
	return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
};

// Token terbit: dipakai sync di komputer kantor untuk mengirim rilis tanpa login Access.
// Yang disimpan cuma sidik SHA-256-nya, jadi token aslinya tidak bisa dibaca lagi dari D1.
const periksaToken = async (req: Request, env: Env): Promise<Identitas | null> => {
	const h = /^Bearer ([A-Za-z0-9_-]{24,120})$/.exec(req.headers.get("authorization") ?? "");
	if (!h) return null;
	const t = await env.DB.prepare("SELECT id, nama, dicabut FROM token WHERE hash = ?")
		.bind(await sha256(h[1]))
		.first<{ id: string; nama: string; dicabut: string | null }>();
	if (!t || t.dicabut) return null;
	return { akun: `mesin:${t.nama}`, jenis: "mesin" };
};

const cariTautan = async (env: Env, token: string): Promise<BarisTautan | null> => {
	const t = await env.DB.prepare(
		"SELECT t.token, t.proyek_id, t.modul, t.peran, t.pin_hash, t.pin_gagal, t.pin_blokir, t.kedaluwarsa, t.dicabut, p.nama, p.slug FROM tautan t JOIN proyek p ON p.id = t.proyek_id WHERE t.token = ?",
	)
		.bind(token)
		.first<BarisTautan>();
	if (!t || t.dicabut) return null;
	if (t.kedaluwarsa && Date.parse(t.kedaluwarsa) < Date.now()) return null;
	return t;
};

/* ---------- peran link ---------- */
// Tim buka os.serasa.cloud dengan login email bersama. Lapangan dan klien tidak login:
// mereka dikirimi link rahasia per proyek. Pembatasannya ada di server: link lapangan
// yang memaksa membuka rab.json tetap ditolak, bukan cuma disembunyikan di tampilan.
const PERAN = ["lapangan", "klien"] as const;
type Peran = (typeof PERAN)[number];
const perann = (x: string | null | undefined): Peran =>
	(PERAN as readonly string[]).includes(x ?? "") ? (x as Peran) : "klien";

// Link klien cuma membaca rilis modul env, dan dari situ cuma tiga jenis berkas.
// Link lapangan membaca rilis viewport, yang memuat RAB, jadi daftarnya ditutup:
// cuma berkas yang sudah dipastikan bersih setelah bersihHarga. Berkas modul baru
// harus ditambahkan di sini dulu, supaya harga tidak ikut bocor diam-diam.
// Gambar kerja (lembar DED) boleh: gambar tidak memuat harga.
const BERKAS_LAPANGAN =
	/^(elemen|model|struktur|bentrok|rab|bidang)-[A-Za-z0-9_-]+\.json$|^(env|konstruksi|lembar|besi|proyek)\.json$|^gambar\/[A-Za-z0-9_-]+\.webp$/;
const BERKAS_KLIEN = /^(elemen|model)-[A-Za-z0-9_-]+\.json$|^env\.json$/;
const bolehBerkas = (peran: Peran, berkas: string): boolean =>
	(peran === "klien" ? BERKAS_KLIEN : BERKAS_LAPANGAN).test(berkas);

// Lapangan boleh lihat pekerjaan, spesifikasi, dan volume, tapi tidak harganya.
// Angka uang dibuang di server, per jenis berkas, bukan disembunyikan di tampilan.
const buang = (o: unknown, kunci: string[]): void => {
	if (!o || typeof o !== "object" || Array.isArray(o)) return;
	for (const k of kunci) delete (o as Record<string, unknown>)[k];
};
// Harga juga bisa tertulis di kalimat bebas (riwayat sync, catatan baris RAB), jadi semua teks disaring.
const teksTanpaHarga = (_kunci: string, v: unknown): unknown =>
	typeof v === "string" ? tutupHarga(v) : v;
const bersihHarga = (berkas: string, teks: string): string => {
	let d: unknown;
	try {
		d = JSON.parse(teks);
	} catch {
		return teks; // bukan JSON yang bisa dibaca: lebih aman tidak dikirim apa adanya
	}
	if (!d || typeof d !== "object") return teks;
	const o = d as Record<string, unknown>;
	if (berkas.startsWith("rab-")) {
		buang(o, ["analisa", "rekap", "total", "per_m2"]);
		for (const r of Array.isArray(o.baris) ? o.baris : []) buang(r, ["h", "t", "up", "sm"]);
	} else if (berkas === "konstruksi.json") {
		buang(o, ["total"]);
		for (const t of Array.isArray(o.tahap) ? o.tahap : []) buang(t, ["nilai", "kum"]);
	} else if (berkas === "proyek.json") {
		buang(o, ["rab", "target", "batas", "per_m2", "rekap"]);
		// batas biaya klien dan target ada di dalam tiap gedung
		for (const g of Object.values((o.gedung ?? {}) as Record<string, unknown>))
			buang(g, ["batas", "target", "rab", "per_m2"]);
	}
	// model 3D isinya geometri base64: menyaringnya bisa merusak model
	return JSON.stringify(d, berkas.startsWith("model-") ? undefined : teksTanpaHarga);
};

// Ringkasan proyek memuat total RAB dan checklist perencanaan; untuk lapangan dan klien dua-duanya dibuang.
// Checklist (tahapan.json) juga sengaja tidak ada di BERKAS_LAPANGAN: isinya catatan kerja tim.
const tanpaHarga = (p: Record<string, unknown>): Record<string, unknown> => {
	const { rab: _rab, tahap: _tahap, ...sisa } = p;
	const siap = sisa.siap;
	if (siap && typeof siap === "object" && !Array.isArray(siap)) {
		const { rab: _s, ...sisaSiap } = siap as Record<string, unknown>;
		sisa.siap = sisaSiap;
	}
	return sisa;
};

const PIN_OK = /^[0-9]{4,8}$/;
const pinSidik = (token: string, pin: string): Promise<string> => sha256(`pin:${token}:${pin}`);
const pinKuki = (token: string, sidik: string): Promise<string> => sha256(`kuki:${token}:${sidik}`);
const KUKI_UMUR = 60 * 24 * 3600; // 60 hari
const namaKuki = (token: string): string => `sp${token}`;
const kukiDari = (req: Request, nama: string): string | null => {
	for (const bagian of (req.headers.get("cookie") ?? "").split(";")) {
		const i = bagian.indexOf("=");
		if (i > 0 && bagian.slice(0, i).trim() === nama) return bagian.slice(i + 1).trim();
	}
	return null;
};

const rilisAktif = (
	env: Env,
	proyek: string,
	modul: string,
): Promise<{ id: string; label: string | null; dibuat: string } | null> =>
	env.DB.prepare(
		"SELECT id, label, dibuat FROM rilis WHERE proyek_id = ? AND modul = ? AND aktif = 1 AND dihapus = 0 ORDER BY dibuat DESC, rowid DESC LIMIT 1",
	)
		.bind(proyek, modul)
		.first();

const catat = (
	env: Env,
	akun: string | null,
	aksi: string,
	target: string,
	rinci?: unknown,
): Promise<unknown> =>
	env.DB.prepare("INSERT INTO log (akun, aksi, target, rinci) VALUES (?, ?, ?, ?)")
		.bind(akun, aksi, target, rinci === undefined ? null : JSON.stringify(rinci))
		.run();

/* ---------- klien.serasa.cloud ---------- */
const AMAN_KLIEN = {
	"x-robots-tag": "noindex, nofollow",
	"referrer-policy": "no-referrer",
	"x-content-type-options": "nosniff",
	"cache-control": "no-store",
};

const halaman = (judul: string, isi: string, status = 200): Response =>
	new Response(
		`<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>${esc(judul)}</title>` +
			`<style>body{margin:0;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#f5f5f7;color:#1d1d1f;display:grid;place-items:center;min-height:100vh}main{max-width:560px;padding:32px 24px}h1{font-size:24px;line-height:1.25;margin:0 0 8px}p{color:#6e6e73;margin:0 0 6px}.logo{font-weight:700;color:#248a3d;letter-spacing:.02em;margin-bottom:18px}</style></head>` +
			`<body><main><div class="logo">SERASA</div>${isi}</main></body></html>`,
		{ status, headers: { "content-type": "text/html; charset=utf-8", ...AMAN_KLIEN } },
	);

const tidakAktif = (): Response =>
	halaman(
		"Link tidak aktif",
		"<h1>Link ini tidak aktif.</h1><p>Minta link baru ke tim Serasa.</p>",
		404,
	);

const lihat = (env: Env, token: string): Promise<unknown> =>
	env.DB.prepare(
		"UPDATE tautan SET dilihat = dilihat + 1, terakhir_dilihat = datetime('now') WHERE token = ?",
	)
		.bind(token)
		.run();

const halamanPin = (t: BarisTautan, keadaan: "" | "salah" | "kunci"): Response =>
	halaman(
		t.nama,
		`<h1>${esc(t.nama)}</h1><p>Masukkan PIN dari tim Serasa. Cukup sekali di HP ini.</p>` +
			`<form method="post" action="/${esc(t.slug)}-${esc(t.token)}/_pin" style="display:flex;gap:8px;margin:18px 0">` +
			`<input name="pin" inputmode="numeric" pattern="[0-9]{4,8}" maxlength="8" required autofocus aria-label="PIN" ` +
			`style="font:600 20px/1 ui-monospace,Menlo,monospace;letter-spacing:.3em;padding:12px 14px;border:1px solid #d2d2d7;border-radius:12px;width:9em">` +
			`<button style="font:inherit;font-weight:600;border:0;border-radius:980px;padding:0 20px;background:#0071e3;color:#fff">Buka</button></form>` +
			(keadaan === "salah"
				? '<p style="color:#b3261e">PIN salah. Coba lagi.</p>'
				: keadaan === "kunci"
					? '<p style="color:#b3261e">Terlalu banyak percobaan. Coba lagi 15 menit lagi, atau minta link baru ke tim Serasa.</p>'
					: ""),
		keadaan ? 403 : 401,
	);

// index.html viewport dipakai lagi di jalur link, jadi app.js diambil dari /_app/ (path mutlak).
let viewportHtml: string | null = null;
const halamanViewport = async (env: Env, url: URL): Promise<Response> => {
	if (viewportHtml === null) {
		const a = new URL(url.toString());
		a.pathname = "/index.html";
		a.search = "";
		const r = await env.ASSETS.fetch(new Request(a.toString()));
		if (!r.ok) return tidakAktif();
		viewportHtml = (await r.text()).replace('src="app.js"', 'src="/_app/app.js"');
	}
	return new Response(viewportHtml, {
		headers: { "content-type": "text/html; charset=utf-8", ...AMAN_KLIEN },
	});
};

const layaniKlien = async (
	req: Request,
	env: Env,
	ctx: ExecutionContext,
	url: URL,
): Promise<Response> => {
	const bagian = url.pathname.split("/").filter(Boolean);
	// Kiriman rilis dari sync di komputer kantor. Dipakai di host ini karena os.serasa.cloud
	// dijaga Cloudflare Access untuk SEMUA jalurnya, dan penjagaan itu tidak dilonggarkan.
	// Jalur ini dijaga token terbit: tanpa token yang cocok, tidak ada yang bisa dibaca atau ditulis.
	if (bagian[0] === "_terbit") {
		const mesin = await periksaToken(req, env);
		if (!mesin) return json({ galat: "token terbit tidak cocok" }, 403);
		const dalam = new URL(url.toString());
		dalam.pathname = "/api/terbit/" + bagian.slice(1).join("/");
		return layaniApi(req, env, mesin, dalam);
	}
	// Catatan dan log untuk AI. Cuma data bersama: link, token, dan rilis tidak bisa disentuh dari sini.
	if (bagian[0] === "_kerja") {
		const mesin = await periksaToken(req, env);
		if (!mesin) return json({ galat: "token terbit tidak cocok" }, 403);
		if (bagian.length === 1) {
			const r = await env.DB.prepare(
				`SELECT p.slug id, p.kode, p.nama, (SELECT count(*) FROM catatan c WHERE c.proyek_id = p.id AND c.status = 'baru') catatan_baru,
				 (SELECT count(*) FROM catatan c WHERE c.proyek_id = p.id AND c.status = 'masuk') catatan_lapangan FROM proyek p ORDER BY p.nama`,
			).all();
			return json(r.results);
		}
		return layaniBersama(
			req,
			env,
			{ jenis: "mesin", akun: mesin.akun },
			bagian[1],
			bagian.slice(2),
		);
	}
	// PIN dikirim lewat POST dari halaman PIN; selain itu host ini cuma melayani baca.
	const kirimPin = req.method === "POST" && bagian.length === 2 && bagian[1] === "_pin";
	const kirimBersama = req.method === "POST" && bagian[1] === "api" && bagian[2] === "bersama";
	if (!kirimPin && !kirimBersama && req.method !== "GET" && req.method !== "HEAD")
		return new Response("Metode tidak didukung", { status: 405, headers: AMAN_KLIEN });
	if (bagian.length === 0)
		return halaman(
			"Serasa",
			"<h1>Halaman Serasa</h1><p>Buka halaman proyek Anda lewat link yang dikirim tim Serasa.</p>",
		);
	if (bagian[0] === "_klien") return env.ASSETS.fetch(req); // kode tampilan klien (tanpa data proyek)
	if (bagian[0] === "_app") {
		// kode viewport (app.js). Bukan rahasia: yang dijaga datanya, bukan tampilannya.
		const a = new URL(url.toString());
		a.pathname = "/" + bagian.slice(1).join("/");
		return env.ASSETS.fetch(new Request(a.toString(), req));
	}
	const token = bagian[0].slice(bagian[0].lastIndexOf("-") + 1);
	if (!TOKEN.test(token)) return tidakAktif();
	const t = await cariTautan(env, token);
	if (!t) return tidakAktif();
	if (bagian[0] !== `${t.slug}-${t.token}`)
		return Response.redirect(
			`${url.origin}/${t.slug}-${t.token}${bagian.length > 1 ? "/" + bagian.slice(1).join("/") : ""}`,
			301,
		);
	const peran = perann(t.peran);
	const awal = `/${t.slug}-${t.token}`;

	// Gerbang PIN, mati kecuali diminta waktu link dibuat. Sekali benar, perangkat ini dapat
	// kuki 60 hari, jadi mandor cukup mengetik sekali. Salah 10 kali: link dikunci 15 menit.
	const kuki = t.pin_hash ? await pinKuki(t.token, t.pin_hash) : null;
	const lolos = !t.pin_hash || kukiDari(req, namaKuki(t.token)) === kuki;
	if (kirimPin) {
		if (!t.pin_hash) return Response.redirect(`${url.origin}${awal}/`, 303);
		const terkunci = t.pin_blokir && Date.parse(t.pin_blokir) > Date.now();
		if (terkunci) return halamanPin(t, "kunci");
		const isi = await req.formData().catch(() => null);
		const dikirim = isi?.get("pin"); // FormDataEntryValue: bisa File kalau dikirim aneh
		const pin = typeof dikirim === "string" ? dikirim : "";
		if (PIN_OK.test(pin) && (await pinSidik(t.token, pin)) === t.pin_hash) {
			await env.DB.prepare("UPDATE tautan SET pin_gagal = 0, pin_blokir = NULL WHERE token = ?")
				.bind(t.token)
				.run();
			const h = new Headers({ location: `${url.origin}${awal}/`, ...AMAN_KLIEN });
			h.append(
				"set-cookie",
				`${namaKuki(t.token)}=${kuki}; Path=${awal}; Max-Age=${KUKI_UMUR}; HttpOnly; Secure; SameSite=Lax`,
			);
			return new Response(null, { status: 303, headers: h });
		}
		const n = (t.pin_gagal ?? 0) + 1;
		await env.DB.prepare(
			"UPDATE tautan SET pin_gagal = ?, pin_blokir = CASE WHEN ? >= 10 THEN datetime('now', '+15 minutes') ELSE pin_blokir END WHERE token = ?",
		)
			.bind(n, n, t.token)
			.run();
		return halamanPin(t, n >= 10 ? "kunci" : "salah");
	}
	if (!lolos)
		return bagian[1] === "api" ? json({ galat: "PIN belum diisi" }, 401) : halamanPin(t, "");

	// Peran klien: viewport yang isinya analisis lingkungan saja, dari rilis modul env.
	// Rilis itu disusun terbit.py --klien: model arsitektur, tanpa struktur, MEP, spek, dan harga.
	if (peran === "klien") {
		const r = await rilisAktif(env, t.proyek_id, t.modul);
		if (bagian.length === 1) {
			ctx.waitUntil(lihat(env, token));
			if (!r)
				return halaman(
					t.nama,
					`<h1>${esc(t.nama)}</h1><p>Analisis lingkungan sedang disiapkan tim Serasa.</p>`,
				);
			if (!url.pathname.endsWith("/")) return Response.redirect(`${url.origin}${awal}/`, 302);
			return halamanViewport(env, url);
		}
		if (bagian[1] !== "data" || !r) return tidakAktif();
		const sisa = bagian.slice(2);
		if (sisa.length === 1 && sisa[0] === "proyek.json")
			return daftarProyek(env, { slug: t.slug, peran });
		const berkas = sisa.slice(1).join("/");
		if (sisa[0] !== t.slug || !bolehBerkas(peran, berkas)) return tidakAktif();
		return berkasViewport(env, t.slug, berkas, peran);
	}

	// Peran lapangan: viewport lima mode tanpa harga, datanya dari versi terakhir yang disahkan orang.
	if (bagian.length === 1) {
		ctx.waitUntil(lihat(env, token));
		if (!(await rilisSah(env, t.proyek_id)))
			return halaman(
				t.nama,
				`<h1>${esc(t.nama)}</h1><p>Belum ada versi yang disahkan buat lapangan. Tanya PA proyek ini.</p>`,
			);
		// app.js dan data dipanggil dengan path relatif, jadi alamatnya harus berakhir garis miring
		if (!url.pathname.endsWith("/")) return Response.redirect(`${url.origin}${awal}/`, 302);
		return halamanViewport(env, url);
	}
	if (bagian[1] === "api") {
		if (bagian[2] !== "bersama" || bagian[3] !== t.slug)
			return json({ galat: "tidak ditemukan" }, 404);
		return layaniBersama(
			req,
			env,
			{ jenis: "lapangan", akun: `link:${t.token.slice(0, 6)}`, tautan: t.token },
			t.proyek_id,
			bagian.slice(4),
		);
	}
	if (bagian[1] !== "data") return tidakAktif();
	const sisa = bagian.slice(2);
	if (sisa.length === 1 && sisa[0] === "proyek.json")
		return daftarProyek(env, { slug: t.slug, peran });
	if (sisa.length < 2 || sisa.length > 3 || sisa[0] !== t.slug) return tidakAktif();
	const nama = sisa.slice(1).join("/");
	if (!bolehBerkas(peran, nama))
		return json({ galat: "peran ini tidak boleh membuka berkas itu" }, 403);
	return berkasViewport(env, t.slug, nama, peran, req.headers.get("if-none-match"));
};

/* ---------- os.serasa.cloud: API tim ---------- */
const ambilJson = async <T>(req: Request): Promise<T | null> => {
	try {
		return (await req.json()) as T;
	} catch {
		return null;
	}
};

// Isi log perubahan dari beda dua rilis. Gagal di sini tidak membatalkan terbitan: modelnya sudah tampil.
const catatPerubahan = async (
	env: Env,
	proyek: string,
	dulu: string | null,
	kini: string,
	berkas: string[],
	akun: string,
	alasan?: string,
): Promise<number | null> => {
	try {
		const baca = async (rilis: string, nama: string): Promise<Elemen[] | null> => {
			const o = await env.BERKAS.get(`proyek/${proyek}/rilis/${rilis}/${nama}`);
			const d = o ? await o.json<unknown>() : null;
			return Array.isArray(d) ? (d as Elemen[]) : null;
		};
		let n = 0;
		for (const nama of berkas) {
			const g = /^elemen-([A-Za-z0-9_-]+)\.json$/.exec(nama)?.[1];
			if (!g) continue;
			const baru = await baca(kini, nama);
			if (!baru) continue;
			const U = beda(dulu ? await baca(dulu, nama) : null, baru);
			if (!U.length) continue;
			await env.DB.batch(
				U.map((u) =>
					env.DB.prepare(
						"INSERT INTO perubahan (proyek_id, rilis, gedung, jenis, tahap, judul, alasan, elemen, titik, wajib, oleh) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
					).bind(
						proyek,
						kini,
						g,
						u.jenis,
						u.tahap,
						u.judul,
						(typeof alasan === "string" ? alasan.trim().slice(0, 500) : "") || null,
						JSON.stringify(u.elemen),
						u.titik ? JSON.stringify(u.titik) : null,
						u.wajib ? 1 : 0,
						akun,
					),
				),
			);
			n += U.length;
		}
		return n;
	} catch (e) {
		console.error("log perubahan gagal", proyek, kini, e instanceof Error ? e.message : String(e));
		return null;
	}
};

const layaniApi = async (req: Request, env: Env, siapa: Identitas, url: URL): Promise<Response> => {
	const b = url.pathname.split("/").filter(Boolean).slice(1); // tanpa "api"
	const m = req.method;

	if (b[0] === "bersama" && b.length >= 2) return layaniBersama(req, env, siapa, b[1], b.slice(2));

	if (m === "GET" && b[0] === "saya") return json({ akun: siapa.akun, jenis: siapa.jenis });

	// token terbit: buat (sekali tampil), daftar, cabut
	if (b[0] === "token") {
		if (siapa.jenis !== "orang") return json({ galat: "khusus orang" }, 403);
		if (m === "POST" && b.length === 1) {
			const isi = await ambilJson<{ nama?: string }>(req);
			const nama = (isi?.nama ?? "sync").slice(0, 40).replace(/[^A-Za-z0-9 ._-]/g, "") || "sync";
			const rahasia = buatToken(48);
			const id = buatToken(12);
			await env.DB.prepare("INSERT INTO token (id, nama, hash, dibuat_oleh) VALUES (?, ?, ?, ?)")
				.bind(id, nama, await sha256(rahasia), siapa.akun)
				.run();
			await catat(env, siapa.akun, "token.buat", id, { nama });
			return json({ ok: true, id, nama, token: rahasia });
		}
		if (m === "GET" && b.length === 1) {
			const r = await env.DB.prepare(
				"SELECT id, nama, dibuat, dibuat_oleh, dipakai, dicabut FROM token ORDER BY dibuat DESC",
			).all();
			return json(r.results);
		}
		if (m === "POST" && b[2] === "cabut" && b.length === 3) {
			const r = await env.DB.prepare(
				"UPDATE token SET dicabut = datetime('now') WHERE id = ? AND dicabut IS NULL",
			)
				.bind(b[1])
				.run();
			if (!r.meta.changes) return json({ galat: "token tidak ada atau sudah dicabut" }, 404);
			await catat(env, siapa.akun, "token.cabut", b[1]);
			return json({ ok: true });
		}
	}

	if (m === "GET" && b[0] === "proyek" && b.length === 1) {
		const r = await env.DB.prepare(
			"SELECT id, kode, nama, slug, folder_drive, dibuat, diubah FROM proyek ORDER BY nama",
		).all();
		return json(r.results);
	}

	// link klien: daftar, buat, cabut
	if (b[0] === "proyek" && b[2] === "tautan" && b.length === 3) {
		const p = await env.DB.prepare("SELECT id, slug FROM proyek WHERE id = ?")
			.bind(b[1])
			.first<{ id: string; slug: string }>();
		if (!p) return json({ galat: "proyek tidak ada" }, 404);
		if (m === "GET") {
			const r = await env.DB.prepare(
				"SELECT token, modul, peran, label, pin_hash, dibuat_oleh, dibuat, kedaluwarsa, dicabut, dilihat, terakhir_dilihat FROM tautan WHERE proyek_id = ? ORDER BY dibuat DESC",
			)
				.bind(p.id)
				.all<{ token: string; pin_hash: string | null }>();
			return json(
				r.results.map(({ pin_hash, ...x }) => ({
					...x,
					pin: !!pin_hash,
					url: `https://${env.HOST_KLIEN}/${p.slug}-${x.token}`,
				})),
			);
		}
		if (m === "POST") {
			if (siapa.jenis !== "orang") return json({ galat: "link hanya dibuat oleh orang" }, 403);
			const isi =
				(await ambilJson<{
					label?: string;
					kedaluwarsa?: string;
					peran?: string;
					pin?: string;
				}>(req)) ?? {};
			if (isi.kedaluwarsa && Number.isNaN(Date.parse(isi.kedaluwarsa)))
				return json({ galat: "tanggal kedaluwarsa salah" }, 400);
			if (isi.peran && !(PERAN as readonly string[]).includes(isi.peran))
				return json({ galat: `peran harus ${PERAN.join(" atau ")}` }, 400);
			const peran = perann(isi.peran);
			if (isi.pin && !PIN_OK.test(isi.pin))
				return json({ galat: "PIN harus 4 sampai 8 angka" }, 400);
			const token = buatToken();
			// klien melihat rilis env lewat halaman klien; lapangan melihat viewport
			const modul = peran === "klien" ? "env" : "viewport";
			await env.DB.prepare(
				"INSERT INTO tautan (token, proyek_id, modul, peran, label, pin_hash, dibuat_oleh, kedaluwarsa) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
			)
				.bind(
					token,
					p.id,
					modul,
					peran,
					(isi.label ?? "").slice(0, 80) || null,
					isi.pin ? await pinSidik(token, isi.pin) : null,
					siapa.akun,
					isi.kedaluwarsa ?? null,
				)
				.run();
			await catat(env, siapa.akun, "tautan.buat", p.id, {
				peran,
				label: isi.label ?? null,
				pin: !!isi.pin,
			});
			return json({ token, peran, url: `https://${env.HOST_KLIEN}/${p.slug}-${token}` }, 201);
		}
	}
	if (m === "POST" && b[0] === "tautan" && b[2] === "cabut" && b.length === 3) {
		if (siapa.jenis !== "orang") return json({ galat: "hanya orang yang bisa mencabut link" }, 403);
		const r = await env.DB.prepare(
			"UPDATE tautan SET dicabut = datetime('now') WHERE token = ? AND dicabut IS NULL",
		)
			.bind(b[1])
			.run();
		if (!r.meta.changes) return json({ galat: "link tidak ada atau sudah dicabut" }, 404);
		await catat(env, siapa.akun, "tautan.cabut", b[1]);
		return json({ ok: true });
	}

	// terbit (dari sync di komputer kantor, pakai service token Access):
	// PUT  /api/terbit/<proyek>/<modul>/<rilis>/<berkas...>   unggah satu berkas
	// POST /api/terbit/<proyek>/<modul>/<rilis>/selesai        tutup rilis: periksa berkas, aktifkan, bersihkan rilis lama
	if (b[0] === "terbit" && b.length >= 5) {
		const [, proyek, modul, rilis] = b;
		if (
			!/^[a-z0-9][a-z0-9_-]{1,40}$/.test(proyek) ||
			!/^[a-z]{2,12}$/.test(modul) ||
			!/^[A-Za-z0-9_-]{6,40}$/.test(rilis)
		)
			return json({ galat: "alamat terbit salah" }, 400);
		const awal = `proyek/${proyek}/rilis/${rilis}/`;
		if (m === "PUT") {
			const berkas = b.slice(4).join("/");
			if (!BERKAS_AMAN.test(berkas) || berkas.includes("..") || berkas === "selesai")
				return json({ galat: "nama berkas salah" }, 400);
			const ada = await env.DB.prepare("SELECT aktif FROM rilis WHERE id = ?").bind(rilis).first();
			if (ada) return json({ galat: "rilis ini sudah ditutup; buat rilis baru" }, 409);
			await env.BERKAS.put(awal + berkas, req.body, {
				httpMetadata: { contentType: tipeBerkas(berkas) },
			});
			return json({ ok: true, berkas });
		}
		if (m === "POST" && b[4] === "selesai" && b.length === 5) {
			const isi = await ambilJson<{
				nama?: string;
				kode?: string;
				label?: string;
				alasan?: string;
				berkas?: string[];
				cfg?: unknown;
				ringkas?: unknown;
			}>(req);
			if (!isi?.nama || !Array.isArray(isi.berkas) || isi.berkas.length === 0)
				return json({ galat: "nama proyek dan daftar berkas wajib" }, 400);
			const sudah = await env.DB.prepare("SELECT aktif FROM rilis WHERE id = ?")
				.bind(rilis)
				.first<{ aktif: number }>();
			if (sudah) return json({ ok: true, rilis, catatan: "sudah ditutup sebelumnya" });
			let ukuran = 0;
			const kurang: string[] = [];
			for (const n of isi.berkas) {
				const h = BERKAS_AMAN.test(n) && !n.includes("..") ? await env.BERKAS.head(awal + n) : null;
				if (!h) kurang.push(n);
				else ukuran += h.size;
			}
			if (kurang.length) return json({ galat: "berkas belum terunggah", kurang }, 409);
			const sebelum = modul === "viewport" ? await rilisAktif(env, proyek, modul) : null;
			await env.DB.batch([
				env.DB.prepare(
					"INSERT INTO proyek (id, kode, nama, slug) VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET nama = excluded.nama, kode = COALESCE(excluded.kode, proyek.kode), diubah = datetime('now')",
				).bind(proyek, isi.kode ?? null, isi.nama, buatSlug(isi.nama)),
				env.DB.prepare(
					"UPDATE proyek SET cfg = COALESCE(?, cfg), ringkas = COALESCE(?, ringkas), diubah = datetime('now') WHERE id = ?",
				).bind(
					isi.cfg === undefined ? null : JSON.stringify(isi.cfg),
					isi.ringkas === undefined ? null : JSON.stringify(isi.ringkas),
					proyek,
				),
				env.DB.prepare("UPDATE rilis SET aktif = 0 WHERE proyek_id = ? AND modul = ?").bind(
					proyek,
					modul,
				),
				env.DB.prepare(
					"INSERT INTO rilis (id, proyek_id, modul, label, berkas, ukuran, oleh, cfg, ringkas, aktif) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
				).bind(
					rilis,
					proyek,
					modul,
					isi.label ?? null,
					JSON.stringify(isi.berkas),
					ukuran,
					siapa.akun,
					isi.cfg === undefined ? null : JSON.stringify(isi.cfg),
					isi.ringkas === undefined ? null : JSON.stringify(isi.ringkas),
				),
			]);
			const perubahan =
				modul === "viewport"
					? await catatPerubahan(
							env,
							proyek,
							sebelum?.id ?? null,
							rilis,
							isi.berkas,
							siapa.akun,
							isi.alasan,
						)
					: 0;
			// simpan hanya RILIS_DISIMPAN rilis terakhir per proyek+modul; yang lebih lama dihapus dari R2,
			// kecuali versi yang sedang dilihat lapangan
			const tahan = (await rilisSah(env, proyek))?.id ?? "";
			const lama = await env.DB.prepare(
				"SELECT id FROM rilis WHERE proyek_id = ? AND modul = ? AND dihapus = 0 AND id <> ? ORDER BY dibuat DESC, rowid DESC LIMIT -1 OFFSET ?",
			)
				.bind(proyek, modul, tahan, RILIS_DISIMPAN)
				.all<{ id: string }>();
			for (const x of lama.results) {
				let kursor: string | undefined;
				do {
					const daftar = await env.BERKAS.list({
						prefix: `proyek/${proyek}/rilis/${x.id}/`,
						cursor: kursor,
					});
					if (daftar.objects.length) await env.BERKAS.delete(daftar.objects.map((o) => o.key));
					kursor = daftar.truncated ? daftar.cursor : undefined;
				} while (kursor);
				await env.DB.prepare("UPDATE rilis SET dihapus = 1, aktif = 0 WHERE id = ?")
					.bind(x.id)
					.run();
			}
			await catat(env, siapa.akun, "rilis.aktif", `${proyek}/${modul}/${rilis}`, {
				ukuran,
				berkas: isi.berkas.length,
				dibersihkan: lama.results.length,
			});
			return json({ ok: true, rilis, ukuran, perubahan, dibersihkan: lama.results.length });
		}
	}
	return json({ galat: "tidak ditemukan" }, 404);
};

/* ---------- data viewport (os.serasa.cloud/data/...) ---------- */
// Halaman depan: daftar proyek dari D1. Angka dan status tiap modul datang dari penerbit (ringkas),
// jadi Worker tidak perlu tahu isi tiap modul.
const daftarProyek = async (
	env: Env,
	opsi: { slug?: string; peran?: Peran } = {},
): Promise<Response> => {
	const r = await env.DB.prepare(
		`SELECT p.id, p.kode, p.nama, p.slug, p.cfg, p.ringkas, p.dibuat, p.diubah,
		        (SELECT berkas FROM rilis WHERE proyek_id = p.id AND modul = 'env' AND aktif = 1 AND dihapus = 0 LIMIT 1) berkas_env,
		        p.foto_pilihan, p.foto_otomatis, p.foto_rilis,
		        EXISTS (SELECT 1 FROM rilis WHERE proyek_id = p.id AND modul = 'viewport' AND sah = 1 AND dihapus = 0) ada_sah,
		        (SELECT group_concat(modul) FROM rilis WHERE proyek_id = p.id AND aktif = 1 AND dihapus = 0) modul
		 FROM proyek p ${opsi.slug ? "WHERE p.slug = ?1" : ""} ORDER BY p.nama`,
	)
		.bind(...(opsi.slug ? [opsi.slug] : []))
		.all<{
			id: string;
			kode: string | null;
			nama: string;
			slug: string;
			cfg: string | null;
			ringkas: string | null;
			dibuat: string;
			diubah: string | null;
			foto_pilihan: string | null;
			foto_otomatis: string | null;
			foto_rilis: string | null;
			berkas_env: string | null;
			ada_sah: number;
			modul: string | null;
		}>();
	const tanpa = opsi.peran === "lapangan" || opsi.peran === "klien";
	// kolom cfg dan ringkas berisi teks JSON; isinya sendiri sudah berupa objek
	const urai = (t: unknown): Record<string, unknown> => {
		try {
			const o = typeof t === "string" ? JSON.parse(t) : t;
			return o && typeof o === "object" && !Array.isArray(o) ? (o as Record<string, unknown>) : {};
		} catch {
			return {};
		}
	};
	const sah =
		opsi.peran === "lapangan" && r.results[0] ? await rilisSah(env, r.results[0].id) : null;
	const KOSONG = { s: "belum" };
	const proyek = r.results.map((p) => {
		const mod = (p.modul ?? "").split(",").filter(Boolean);
		if (opsi.peran === "klien") {
			// klien tidak perlu tahu rev, gerbang, daftar berkas, atau status modul lain
			const c = urai(p.cfg);
			const berkas = urai(`{"b":${p.berkas_env ?? "[]"}}`).b;
			return {
				id: p.slug,
				nama: p.nama,
				buka: true,
				siap: { env: { s: "jalan" } },
				cfg: {
					ged: c.ged,
					L0: c.L0,
					tanah: c.tanah,
					as: {},
					berkas: Array.isArray(berkas) ? berkas : [],
					ukuran: {},
				},
			};
		}
		// lapangan: daftar berkas, ruang, dan ringkasannya ikut versi yang sah
		const lap = opsi.peran === "lapangan";
		const foto = lap ? gambarLapangan(p, sah?.id) : (p.foto_pilihan ?? p.foto_otomatis);
		const ringkas = tanpa
			? tanpaHarga(urai(lap ? (sah?.ringkas ?? null) : p.ringkas))
			: urai(p.ringkas);
		const siap = urai(ringkas.siap);
		return {
			jenis: "",
			folder: "",
			ket: "",
			...ringkas,
			id: p.slug,
			nama: p.nama,
			kode: p.kode,
			diubah: ((lap ? sah?.waktu_sah : p.diubah) ?? p.dibuat).slice(0, 10),
			buka: lap ? !!sah : mod.includes("viewport"),
			// nama berkasnya ikut di alamat supaya gambar baru langsung kelihatan, bukan yang tersimpan di browser
			...(foto ? { foto: `api/bersama/${p.slug}/gambar?v=${foto.slice(6, 14)}` } : {}),
			cfg: urai(lap ? (sah?.cfg ?? null) : p.cfg),
			...(lap ? {} : { adaSah: !!p.ada_sah }),
			siap: {
				...(tanpa ? {} : { rab: KOSONG }),
				env: KOSONG,
				struktur: KOSONG,
				gambar: KOSONG,
				konstruksi: KOSONG,
				...siap,
			},
		};
	});
	return json({
		tgl: new Date().toISOString().slice(0, 19).replace("T", " "),
		detik: 0,
		...(tanpa ? { tanpaHarga: true } : {}),
		...(opsi.peran === "klien" ? { klien: true } : {}),
		proyek: tanpa ? JSON.parse(JSON.stringify(proyek, teksTanpaHarga)) : proyek,
		perhatian: [],
	});
};

const berkasViewport = async (
	env: Env,
	slug: string,
	berkas: string,
	peran?: Peran,
	punya?: string | null,
): Promise<Response> => {
	if (!BERKAS_AMAN.test(berkas) || berkas.includes(".."))
		return json({ galat: "nama berkas salah" }, 400);
	const p = await env.DB.prepare("SELECT id FROM proyek WHERE slug = ?")
		.bind(slug)
		.first<{ id: string }>();
	if (!p) return json({ galat: "proyek tidak ada" }, 404);
	const r =
		peran === "lapangan"
			? await rilisSah(env, p.id)
			: await rilisAktif(env, p.id, peran === "klien" ? "env" : "viewport");
	if (!r) return json({ galat: "proyek ini belum diterbitkan" }, 404);
	const o = await env.BERKAS.get(`proyek/${p.id}/rilis/${r.id}/${berkas}`);
	if (!o) return json({ galat: "berkas tidak ada di rilis ini" }, 404);
	const kepala = {
		"content-type": tipeBerkas(berkas),
		// lapangan selalu bertanya dulu, supaya model dan daftar elemennya tidak tercampur dari dua versi
		"cache-control": peran === "lapangan" ? "private, no-cache" : "private, max-age=60",
		etag: o.httpEtag,
	};
	if (punya && punya.replace(/^W\//, "") === o.httpEtag)
		return new Response(null, { status: 304, headers: kepala });
	if (peran === "lapangan" && berkas.endsWith(".json"))
		return new Response(bersihHarga(berkas, await o.text()), { headers: kepala });
	return new Response(o.body, { headers: kepala });
};

/* ---------- halaman link (os.serasa.cloud/tautan) ---------- */
// Tim bikin link di sini; lapangan dan klien cukup menerima linknya, tanpa login.
const halamanTautan = (): Response =>
	new Response(
		`<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Link proyek</title>
<style>body{margin:0;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#f5f5f7;color:#1d1d1f}main{max-width:720px;margin:0 auto;padding:40px 24px}h1{font-size:24px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}p{color:#6e6e73}label{display:block;font-size:13px;color:#6e6e73;margin:12px 0 4px}select,input{font:inherit;width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #d2d2d7;border-radius:12px;background:#fff}button{font:inherit;font-weight:600;border:0;border-radius:980px;padding:10px 18px;background:#0071e3;color:#fff;cursor:pointer;margin-top:16px}button.kcl{background:#e8e8ed;color:#1d1d1f;padding:6px 14px;margin:0;font-size:14px}code{display:block;word-break:break-all;background:#fff;border:1px solid #d2d2d7;border-radius:12px;padding:14px;margin:12px 0 8px;font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace}table{width:100%;border-collapse:collapse;font-size:14px;background:#fff;border:1px solid #d2d2d7;border-radius:12px;overflow:hidden}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #f0f0f3;vertical-align:top}th{color:#6e6e73;font-weight:600}tr:last-child td{border-bottom:0}.cbt{color:#b3261e}.sem{display:none}</style></head>
<body><main><h1>Link proyek</h1>
<p>Lapangan dan klien tidak perlu login: mereka cukup dikirimi link ini. Link lapangan tidak memuat harga sama sekali; angkanya dibuang di server, bukan cuma disembunyikan.</p>
<label for="p">Proyek</label><select id="p"></select>
<label for="r">Untuk siapa</label><select id="r"><option value="lapangan">Lapangan &mdash; mandor dan tukang: pekerjaan, spek, volume, gambar, tahap, model 3D</option><option value="klien">Klien &mdash; analisis lingkungan dan model 3D</option></select>
<label for="l">Catatan (buat lu sendiri, boleh kosong)</label><input id="l" maxlength="80" placeholder="mandor Andara">
<label for="pin">PIN 4&ndash;8 angka (boleh kosong, kalau diisi ditanya sekali per HP)</label><input id="pin" inputmode="numeric" pattern="[0-9]{4,8}" maxlength="8" placeholder="kosong = langsung terbuka">
<p><button id="buat">Buat link</button></p>
<div id="hasil" class="sem"><code id="url"></code><button class="kcl" id="salin">Salin</button></div>
<h2>Link yang sudah ada</h2><div id="daftar"><p>Memuat…</p></div>
<script>
const $=i=>document.getElementById(i),esc=t=>String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let proyek=[];
const muat=async()=>{proyek=await(await fetch('/api/proyek')).json();
 $('p').innerHTML=proyek.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.nama)+(x.kode?' ('+esc(x.kode)+')':'')+'</option>').join('');
 if(proyek.length)await daftar()};
const daftar=async()=>{const id=$('p').value;if(!id)return;
 const t=await(await fetch('/api/proyek/'+encodeURIComponent(id)+'/tautan')).json();
 $('daftar').innerHTML=t.length?'<table><thead><tr><th>Untuk</th><th>Link</th><th>Dibuka</th><th></th></tr></thead><tbody>'+t.map(x=>'<tr><td>'+esc(x.peran||'klien')+(x.pin?' · PIN':'')+(x.label?'<br><span style="color:#6e6e73">'+esc(x.label)+'</span>':'')+'</td><td style="word-break:break-all">'+(x.dicabut?'<span class="cbt">dicabut</span>':'<a href="'+esc(x.url)+'" target="_blank" rel="noopener">'+esc(x.url)+'</a>')+'</td><td>'+x.dilihat+'&times;</td><td>'+(x.dicabut?'':'<button class="kcl" data-c="'+esc(x.token)+'">Cabut</button>')+'</td></tr>').join('')+'</tbody></table>':'<p>Belum ada link buat proyek ini.</p>';
 for(const b of $('daftar').querySelectorAll('[data-c]'))b.onclick=async()=>{if(!confirm('Cabut link ini? Yang sudah pegang link nggak bisa buka lagi.'))return;
  b.disabled=true;await fetch('/api/tautan/'+b.dataset.c+'/cabut',{method:'POST'});await daftar()}};
$('p').onchange=daftar;
$('buat').onclick=async()=>{const b=$('buat');b.disabled=true;b.textContent='Membuat…';
 try{const r=await fetch('/api/proyek/'+encodeURIComponent($('p').value)+'/tautan',{method:'POST',headers:{'content-type':'application/json'},
   body:JSON.stringify({peran:$('r').value,label:$('l').value||undefined,pin:$('pin').value||undefined})});
  const j=await r.json();if(!j.url)throw new Error(j.galat||'gagal');
  $('url').textContent=j.url;$('hasil').style.display='block';$('pin').value='';$('l').value='';await daftar()}
 catch(e){alert('Gagal: '+e.message)}
 b.disabled=false;b.textContent='Buat link'};
$('salin').onclick=()=>navigator.clipboard.writeText($('url').textContent).then(()=>{$('salin').textContent='Tersalin'});
muat().catch(e=>{$('daftar').innerHTML='<p>Gagal memuat: '+esc(e.message)+'</p>'});
</script></main></body></html>`,
		{ headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } },
	);

/* ---------- halaman token (os.serasa.cloud/sambung) ---------- */
const halamanSambung = (): Response =>
	new Response(
		`<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sambungkan komputer ke Serasa OS</title>
<style>body{margin:0;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:#f5f5f7;color:#1d1d1f}main{max-width:620px;margin:0 auto;padding:40px 24px}h1{font-size:24px;margin:0 0 4px}p{color:#6e6e73}button{font:inherit;font-weight:600;border:0;border-radius:980px;padding:10px 18px;background:#0071e3;color:#fff;cursor:pointer}button.kcl{background:#e8e8ed;color:#1d1d1f}code{display:block;word-break:break-all;background:#fff;border:1px solid #d2d2d7;border-radius:12px;padding:14px;margin:14px 0;font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace}ol{padding-left:20px}li{margin:6px 0}.sem{display:none}</style></head>
<body><main><h1>Sambungkan komputer ke Serasa OS</h1>
<p>Token ini dipakai SketchUp di komputer ini untuk mengirim data proyek ke serasa.cloud. Token cuma ditampilkan sekali.</p>
<p><button id="buat">Buat token baru</button></p>
<div id="hasil" class="sem"><code id="tok"></code><p><button class="kcl" id="salin">Salin</button></p>
<ol><li>Buka SketchUp.</li><li>Menu Extensions, Serasa, lalu Sambungkan ke serasa.cloud.</li><li>Tempel token di situ.</li></ol>
<p>Kalau token bocor, buat token baru: yang lama bisa dicabut lewat Claude.</p></div>
<script>
document.getElementById('buat').onclick=async()=>{const b=document.getElementById('buat');b.disabled=true;b.textContent='Membuat…';
 try{const r=await fetch('/api/token',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({nama:'sync'})});const j=await r.json();
  if(!j.token)throw new Error(j.galat||'gagal');document.getElementById('tok').textContent=j.token;document.getElementById('hasil').style.display='block';b.style.display='none'}
 catch(e){b.disabled=false;b.textContent='Buat token baru';alert('Gagal membuat token: '+e.message)}};
document.getElementById('salin').onclick=()=>navigator.clipboard.writeText(document.getElementById('tok').textContent).then(()=>{document.getElementById('salin').textContent='Tersalin'});
</script></main></body></html>`,
		{ headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } },
	);

const layaniOs = async (req: Request, env: Env, url: URL): Promise<Response> => {
	// /api/terbit boleh dengan token terbit (Access dilewati di jalur ini), selain lewat login Access
	if (url.pathname.startsWith("/api/terbit/")) {
		const mesin = await periksaToken(req, env);
		if (mesin) return layaniApi(req, env, mesin, url);
	}
	const siapa = await periksaAccess(req, env);
	if (!siapa)
		return new Response("Masuk lewat os.serasa.cloud dengan email tim Serasa.", {
			status: 403,
			headers: { "cache-control": "no-store" },
		});
	if (url.pathname === "/api" || url.pathname.startsWith("/api/"))
		return layaniApi(req, env, siapa, url);
	if (siapa.jenis !== "orang") return new Response("Khusus orang", { status: 403 });
	if (url.pathname === "/sambung") return halamanSambung();
	if (url.pathname === "/tautan") return halamanTautan();
	if (url.pathname === "/data/proyek.json") return daftarProyek(env);
	if (url.pathname.startsWith("/data/")) {
		const bagian = url.pathname.slice(6).split("/");
		if (bagian.length >= 2) return berkasViewport(env, bagian[0], bagian.slice(1).join("/"));
		return json({ galat: "tidak ditemukan" }, 404);
	}
	return env.ASSETS.fetch(req);
};

export default {
	async fetch(req, env, ctx): Promise<Response> {
		const url = new URL(req.url);
		try {
			if (url.hostname === env.HOST_KLIEN) return await layaniKlien(req, env, ctx, url);
			if (url.hostname === env.HOST_OS) return await layaniOs(req, env, url);
			return new Response("Tidak ditemukan", { status: 404 });
		} catch (e) {
			console.error(
				"galat",
				url.hostname,
				url.pathname,
				e instanceof Error ? e.message : String(e),
			);
			return new Response("Terjadi galat di server Serasa.", {
				status: 500,
				headers: { "cache-control": "no-store" },
			});
		}
	},
} satisfies ExportedHandler<Env>;
