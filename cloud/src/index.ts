/*
 * Worker Serasa OS.
 *
 * klien.serasa.cloud/<slug>-<token>          halaman klien (analisis lingkungan) satu proyek
 * klien.serasa.cloud/<slug>-<token>/data/... berkas rilis env proyek itu, dibaca dari R2
 * os.serasa.cloud/api/...                    API tim (wajib lolos Cloudflare Access)
 * os.serasa.cloud/...                        aplikasi tim (aset statis), juga wajib lolos Access
 *
 * Link klien: token acak 16 huruf/angka. Token salah, dicabut, atau kedaluwarsa dijawab sama persis
 * (404 "Link tidak aktif"), supaya tidak membocorkan proyek mana yang ada.
 */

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
		"SELECT t.token, t.proyek_id, t.modul, t.kedaluwarsa, t.dicabut, p.nama, p.slug FROM tautan t JOIN proyek p ON p.id = t.proyek_id WHERE t.token = ?",
	)
		.bind(token)
		.first<BarisTautan>();
	if (!t || t.dicabut) return null;
	if (t.kedaluwarsa && Date.parse(t.kedaluwarsa) < Date.now()) return null;
	return t;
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
	if (req.method !== "GET" && req.method !== "HEAD")
		return new Response("Metode tidak didukung", { status: 405, headers: AMAN_KLIEN });
	if (bagian.length === 0)
		return halaman(
			"Serasa",
			"<h1>Halaman klien Serasa</h1><p>Buka halaman proyek Anda lewat link yang dikirim tim Serasa.</p>",
		);
	if (bagian[0] === "_klien") return env.ASSETS.fetch(req); // kode tampilan klien (tanpa data proyek)
	const token = bagian[0].slice(bagian[0].lastIndexOf("-") + 1);
	if (!TOKEN.test(token)) return tidakAktif();
	const t = await cariTautan(env, token);
	if (!t) return tidakAktif();
	if (bagian[0] !== `${t.slug}-${t.token}`)
		return Response.redirect(
			`${url.origin}/${t.slug}-${t.token}${bagian.length > 1 ? "/" + bagian.slice(1).join("/") : ""}`,
			301,
		);
	const r = await rilisAktif(env, t.proyek_id, t.modul);

	if (bagian.length === 1) {
		ctx.waitUntil(
			env.DB.prepare(
				"UPDATE tautan SET dilihat = dilihat + 1, terakhir_dilihat = datetime('now') WHERE token = ?",
			)
				.bind(token)
				.run(),
		);
		if (!r)
			return halaman(
				t.nama,
				`<h1>${esc(t.nama)}</h1><p>Analisis lingkungan sedang disiapkan tim Serasa.</p>`,
			);
		return halaman(
			`${t.nama} · Analisis lingkungan`,
			`<h1>${esc(t.nama)}</h1><p>Analisis lingkungan${r.label ? ` · ${esc(r.label)}` : ""}</p><div id="env" data-sumber="./${esc(t.slug)}-${esc(t.token)}/data/"></div><script src="/_klien/env.js" defer></script>`,
		);
	}
	if (bagian[1] !== "data" || !r) return tidakAktif();
	const berkas = bagian.slice(2).join("/");
	if (!BERKAS_AMAN.test(berkas) || berkas.includes("..")) return tidakAktif();
	const obj = await env.BERKAS.get(`proyek/${t.proyek_id}/rilis/${r.id}/${berkas}`);
	if (!obj) return tidakAktif();
	return new Response(obj.body, {
		headers: { "content-type": tipeBerkas(berkas), etag: obj.httpEtag, ...AMAN_KLIEN },
	});
};

/* ---------- os.serasa.cloud: API tim ---------- */
const ambilJson = async <T>(req: Request): Promise<T | null> => {
	try {
		return (await req.json()) as T;
	} catch {
		return null;
	}
};

const layaniApi = async (req: Request, env: Env, siapa: Identitas, url: URL): Promise<Response> => {
	const b = url.pathname.split("/").filter(Boolean).slice(1); // tanpa "api"
	const m = req.method;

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
				"SELECT token, modul, label, dibuat_oleh, dibuat, kedaluwarsa, dicabut, dilihat, terakhir_dilihat FROM tautan WHERE proyek_id = ? ORDER BY dibuat DESC",
			)
				.bind(p.id)
				.all<{ token: string }>();
			return json(
				r.results.map((x) => ({ ...x, url: `https://${env.HOST_KLIEN}/${p.slug}-${x.token}` })),
			);
		}
		if (m === "POST") {
			if (siapa.jenis !== "orang")
				return json({ galat: "link klien hanya dibuat oleh orang" }, 403);
			const isi = (await ambilJson<{ label?: string; kedaluwarsa?: string }>(req)) ?? {};
			if (isi.kedaluwarsa && Number.isNaN(Date.parse(isi.kedaluwarsa)))
				return json({ galat: "tanggal kedaluwarsa salah" }, 400);
			const token = buatToken();
			await env.DB.prepare(
				"INSERT INTO tautan (token, proyek_id, modul, label, dibuat_oleh, kedaluwarsa) VALUES (?, ?, 'env', ?, ?, ?)",
			)
				.bind(
					token,
					p.id,
					(isi.label ?? "").slice(0, 80) || null,
					siapa.akun,
					isi.kedaluwarsa ?? null,
				)
				.run();
			await catat(env, siapa.akun, "tautan.buat", p.id, { label: isi.label ?? null });
			return json({ token, url: `https://${env.HOST_KLIEN}/${p.slug}-${token}` }, 201);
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
					"INSERT INTO rilis (id, proyek_id, modul, label, berkas, ukuran, oleh, aktif) VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
				).bind(
					rilis,
					proyek,
					modul,
					isi.label ?? null,
					JSON.stringify(isi.berkas),
					ukuran,
					siapa.akun,
				),
			]);
			// simpan hanya RILIS_DISIMPAN rilis terakhir per proyek+modul; yang lebih lama dihapus dari R2
			const lama = await env.DB.prepare(
				"SELECT id FROM rilis WHERE proyek_id = ? AND modul = ? AND dihapus = 0 ORDER BY dibuat DESC, rowid DESC LIMIT -1 OFFSET ?",
			)
				.bind(proyek, modul, RILIS_DISIMPAN)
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
			return json({ ok: true, rilis, ukuran, dibersihkan: lama.results.length });
		}
	}
	return json({ galat: "tidak ditemukan" }, 404);
};

/* ---------- data viewport (os.serasa.cloud/data/...) ---------- */
// Halaman depan: daftar proyek dari D1. Angka dan status tiap modul datang dari penerbit (ringkas),
// jadi Worker tidak perlu tahu isi tiap modul.
const daftarProyek = async (env: Env): Promise<Response> => {
	const r = await env.DB.prepare(
		`SELECT p.id, p.kode, p.nama, p.slug, p.cfg, p.ringkas, p.dibuat, p.diubah,
		        (SELECT group_concat(modul) FROM rilis WHERE proyek_id = p.id AND aktif = 1 AND dihapus = 0) modul
		 FROM proyek p ORDER BY p.nama`,
	).all<{
		id: string;
		kode: string | null;
		nama: string;
		slug: string;
		cfg: string | null;
		ringkas: string | null;
		dibuat: string;
		diubah: string | null;
		modul: string | null;
	}>();
	// kolom cfg dan ringkas berisi teks JSON; isinya sendiri sudah berupa objek
	const urai = (t: unknown): Record<string, unknown> => {
		try {
			const o = typeof t === "string" ? JSON.parse(t) : t;
			return o && typeof o === "object" && !Array.isArray(o) ? (o as Record<string, unknown>) : {};
		} catch {
			return {};
		}
	};
	const KOSONG = { s: "belum" };
	const proyek = r.results.map((p) => {
		const mod = (p.modul ?? "").split(",").filter(Boolean);
		const ringkas = urai(p.ringkas);
		const siap = urai(ringkas.siap);
		return {
			jenis: "",
			folder: "",
			ket: "",
			...ringkas,
			id: p.slug,
			nama: p.nama,
			kode: p.kode,
			diubah: (p.diubah ?? p.dibuat).slice(0, 10),
			buka: mod.includes("viewport"),
			cfg: urai(p.cfg),
			siap: {
				rab: KOSONG,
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
		proyek,
		perhatian: [],
	});
};

const berkasViewport = async (env: Env, slug: string, berkas: string): Promise<Response> => {
	if (!BERKAS_AMAN.test(berkas) || berkas.includes(".."))
		return json({ galat: "nama berkas salah" }, 400);
	const p = await env.DB.prepare("SELECT id FROM proyek WHERE slug = ?")
		.bind(slug)
		.first<{ id: string }>();
	if (!p) return json({ galat: "proyek tidak ada" }, 404);
	const r = await rilisAktif(env, p.id, "viewport");
	if (!r) return json({ galat: "proyek ini belum diterbitkan" }, 404);
	const o = await env.BERKAS.get(`proyek/${p.id}/rilis/${r.id}/${berkas}`);
	if (!o) return json({ galat: "berkas tidak ada di rilis ini" }, 404);
	return new Response(o.body, {
		headers: {
			"content-type": tipeBerkas(berkas),
			"cache-control": "private, max-age=60",
			etag: o.httpEtag,
		},
	});
};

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
