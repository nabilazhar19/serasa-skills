/*
 * Data bersama satu proyek: catatan bertitik, log perubahan, dan gambar kartu.
 *
 * Dipakai tiga pintu dengan hak berbeda:
 *   orang     os.serasa.cloud/api/bersama/<proyek>/...               semua, termasuk menutup catatan dan mengesahkan
 *   mesin     klien.serasa.cloud/_kerja/<proyek>/... (token terbit)  AI: baca catatan, tandai sudah dikerjakan
 *   lapangan  klien.serasa.cloud/<link>/api/bersama/<proyek>/...     tulis catatan dan foto, tandai sudah dibaca
 *
 * GET  .                      semua data yang boleh dilihat
 * POST catatan                catatan baru
 * POST catatan/<id>           ganti status
 * POST foto                   unggah foto, jawabannya nama berkas untuk dipasang di catatan
 * GET  foto/<nama>            baca foto
 * POST perubahan              baris log yang ditulis sendiri
 * POST perubahan/<id>         ganti tanda wajib baca; baris yang ditulis sendiri juga disahkan di sini
 * POST rilis/<id>             sahkan versi terbaru buat lapangan, atau batalkan
 * POST perubahan/<id>/baca    tandai sudah dibaca
 * GET|PUT|DELETE gambar       gambar kartu proyek
 */
export type Pelaku =
	| { jenis: "orang" | "mesin"; akun: string }
	| { jenis: "lapangan"; akun: string; tautan: string };

export type RilisSah = {
	id: string;
	label: string | null;
	pengesah: string | null;
	waktu_sah: string | null;
	cfg: string | null;
	ringkas: string | null;
};
/** Versi yang dilihat lapangan: rilis viewport terakhir yang disahkan orang, bukan yang terbaru. */
export const rilisSah = (env: Env, proyek: string): Promise<RilisSah | null> =>
	env.DB.prepare(
		`SELECT id, label, pengesah, waktu_sah, cfg, ringkas FROM rilis
		 WHERE proyek_id = ? AND modul = 'viewport' AND sah = 1 AND dihapus = 0 ORDER BY rowid DESC LIMIT 1`,
	)
		.bind(proyek)
		.first<RilisSah>();
/** Gambar otomatis diambil dari versi terbaru, jadi lapangan cuma mendapatnya kalau versi itu sudah sah. */
export const gambarLapangan = (
	p: { foto_pilihan: string | null; foto_otomatis: string | null; foto_rilis: string | null },
	sah: string | undefined,
): string | null => p.foto_pilihan ?? (sah && p.foto_rilis === sah ? p.foto_otomatis : null);

const FOTO_MAKS = 6 * 1024 * 1024;
const GAMBAR_MAKS = 3 * 1024 * 1024;
const CATATAN_LAPANGAN_SEHARI = 100;
const FOTO_LAPANGAN_SEHARI = 200;
const NAMA_FOTO = /^[A-Za-z0-9-]{8,60}\.(jpg|png|webp)$/;
const JENIS = ["revisi", "tanya", "info"];

const jawab = (data: unknown, status = 200): Response =>
	new Response(JSON.stringify(data), {
		status,
		headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
	});
const galat = (pesan: string, status = 400): Response => jawab({ galat: pesan }, status);

const teks = (v: unknown, maks: number): string =>
	typeof v === "string" ? v.trim().slice(0, maks) : "";
const urai = (t: string | null): unknown => {
	if (!t) return null;
	try {
		return JSON.parse(t);
	} catch {
		return null;
	}
};
const titikSah = (v: unknown): number[] | null =>
	Array.isArray(v) && v.length === 3 && v.every((x) => Number.isFinite(x) && Math.abs(x) < 1e6)
		? v.map((x: number) => Math.round(x * 10) / 10)
		: null;

/** jaring terakhir: angka uang di tulisan bebas tidak pernah sampai ke lapangan */
export const tutupHarga = (t: string | null): string | null =>
	t &&
	t.replace(
		/\b(?:Rp|IDR)\.?\s*\d[\d.,]*(?:\s*(?:ribu|rb|juta|jt|miliar|milyar|triliun|[MmTt])\b)?|\b\d[\d.,]*\s*(?:rupiah|juta|jt|miliar|milyar)\b/gi,
		"(harga tidak ditampilkan)",
	);

/** jenis gambar dibaca dari isinya, bukan dari pengakuan pengirim */
const jenisGambar = (b: Uint8Array): "jpg" | "png" | "webp" | null => {
	const huruf = (a: number, z: number): string => String.fromCharCode(...b.slice(a, z));
	if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "jpg";
	if (b[0] === 0x89 && huruf(1, 4) === "PNG") return "png";
	if (huruf(0, 4) === "RIFF" && huruf(8, 12) === "WEBP") return "webp";
	return null;
};
const MIME = { jpg: "image/jpeg", png: "image/png", webp: "image/webp" };

const simpanGambar = async (
	req: Request,
	env: Env,
	proyek: string,
	awalan: string,
	maks: number,
): Promise<string | Response> => {
	const terlaluBesar = (): Response =>
		galat(`gambar terlalu besar, paling besar ${maks / 1048576} MB`, 413);
	if (Number(req.headers.get("content-length") ?? 0) > maks) return terlaluBesar();
	const b = new Uint8Array(await req.arrayBuffer());
	if (b.length > maks) return terlaluBesar();
	const j = jenisGambar(b);
	if (!j) return galat("berkasnya bukan gambar JPG, PNG, atau WebP", 415);
	const nama = `${awalan}-${crypto.randomUUID()}.${j}`;
	await env.BERKAS.put(`proyek/${proyek}/foto/${nama}`, b, {
		httpMetadata: { contentType: MIME[j] },
	});
	return nama;
};
const kirimGambar = async (env: Env, proyek: string, nama: string): Promise<Response> => {
	const o = await env.BERKAS.get(`proyek/${proyek}/foto/${nama}`);
	if (!o) return galat("gambar tidak ada", 404);
	return new Response(o.body, {
		headers: {
			"content-type": MIME[nama.split(".").pop() as keyof typeof MIME] ?? "image/jpeg",
			"cache-control": "private, max-age=86400",
			"x-content-type-options": "nosniff",
			etag: o.httpEtag,
		},
	});
};

type BarisCatatan = {
	id: number;
	gedung: string | null;
	elemen: string | null;
	jenis: string;
	isi: string;
	titik: string | null;
	foto: string | null;
	asal: string;
	status: string;
	penulis: string;
	hasil: string | null;
	pengerja: string | null;
	penutup: string | null;
	dibuat: string;
	diubah: string | null;
};
type BarisUbah = {
	id: number;
	rilis: string | null;
	gedung: string | null;
	jenis: string;
	tahap: number | null;
	judul: string;
	alasan: string | null;
	elemen: string | null;
	titik: string | null;
	wajib: number;
	sah: number;
	pengesah: string | null;
	waktu_sah: string | null;
	oleh: string | null;
	dibuat: string;
};
type Proyek = {
	id: string;
	foto_otomatis: string | null;
	foto_rilis: string | null;
	foto_pilihan: string | null;
};

// baris log milik versi yang sudah sah, atau yang ditulis sendiri (tanpa rilis). ?2 = rilis yang sah
const SAMPAI_SAH = `(rilis IS NULL OR rilis IN (SELECT id FROM rilis WHERE proyek_id = ?1
	AND rowid <= (SELECT rowid FROM rilis WHERE id = ?2)))`;

const semua = async (env: Env, p: Proyek, siapa: Pelaku): Promise<Response> => {
	const lap = siapa.jenis === "lapangan";
	const s = await rilisSah(env, p.id);
	const [c, u, d, belum, r] = await env.DB.batch([
		env.DB.prepare(
			`SELECT id, gedung, elemen, jenis, isi, titik, foto, asal, status, penulis, hasil, pengerja, penutup, dibuat, diubah
			 FROM catatan WHERE proyek_id = ? ${lap ? "AND asal = 'lapangan'" : ""} ORDER BY id DESC LIMIT 500`,
		).bind(p.id),
		env.DB.prepare(
			`SELECT id, rilis, gedung, jenis, tahap, judul, alasan, elemen, titik, wajib, sah, pengesah, waktu_sah, oleh, dibuat
			 FROM perubahan WHERE proyek_id = ?1 ${lap ? `AND sah = 1 AND ${SAMPAI_SAH}` : ""} ORDER BY id DESC LIMIT 200`,
		).bind(...(lap ? [p.id, s?.id ?? ""] : [p.id])),
		env.DB.prepare(
			`SELECT perubahan_id, nama, waktu FROM dibaca WHERE perubahan_id IN
			 (SELECT id FROM perubahan WHERE proyek_id = ?1 ORDER BY id DESC LIMIT 200)${lap ? " AND tautan = ?2" : ""}`,
		).bind(...(lap ? [p.id, siapa.tautan] : [p.id])),
		env.DB.prepare(
			`SELECT count(*) n FROM perubahan WHERE proyek_id = ?1 AND rilis IS NOT NULL AND jenis <> 'awal' AND NOT ${SAMPAI_SAH}`,
		).bind(p.id, s?.id ?? ""),
		env.DB.prepare(
			"SELECT id FROM rilis WHERE proyek_id = ? AND modul = 'viewport' AND aktif = 1 AND dihapus = 0 LIMIT 1",
		).bind(p.id),
	]);
	const baca = new Map<number, { nama: string; waktu: string }[]>();
	for (const x of d.results as { perubahan_id: number; nama: string; waktu: string }[])
		(baca.get(x.perubahan_id) ?? baca.set(x.perubahan_id, []).get(x.perubahan_id)!).push({
			nama: x.nama,
			waktu: x.waktu,
		});
	const t = lap ? tutupHarga : (x: string | null) => x;
	return jawab({
		aku: { jenis: siapa.jenis },
		rilis: lap ? (s?.id ?? null) : ((r.results as { id: string }[])[0]?.id ?? null),
		catatan: (c.results as BarisCatatan[]).map((x) => ({
			...x,
			isi: t(x.isi),
			hasil: t(x.hasil),
			titik: urai(x.titik),
		})),
		perubahan: (u.results as BarisUbah[]).map((x) => ({
			...x,
			judul: t(x.judul),
			alasan: t(x.alasan),
			elemen: urai(x.elemen) ?? [],
			titik: urai(x.titik),
			wajib: !!x.wajib,
			sah: !!x.sah,
			dibaca: baca.get(x.id) ?? [],
		})),
		...(lap
			? {}
			: {
					// versi yang dilihat lapangan, dan berapa perubahan sesudahnya yang belum sampai ke sana
					sah: s && { id: s.id, label: s.label, pengesah: s.pengesah, waktu: s.waktu_sah },
					belum_sah: (belum.results as { n: number }[])[0]?.n ?? 0,
					gambar: { pilihan: !!p.foto_pilihan, otomatis: !!p.foto_otomatis, rilis: p.foto_rilis },
				}),
	});
};

export const layaniBersama = async (
	req: Request,
	env: Env,
	siapa: Pelaku,
	proyek: string,
	b: string[],
): Promise<Response> => {
	const m = req.method === "HEAD" ? "GET" : req.method;
	const url = new URL(req.url);
	// halaman lain tidak boleh menumpang login orang yang sedang masuk
	const asal = req.headers.get("origin");
	if (m !== "GET" && siapa.jenis !== "mesin" && asal && asal !== url.origin)
		return galat("asal permintaan tidak dikenal", 403);
	const p = await env.DB.prepare(
		"SELECT id, foto_otomatis, foto_rilis, foto_pilihan FROM proyek WHERE id = ?1 OR slug = ?1 ORDER BY id = ?1 DESC LIMIT 1",
	)
		.bind(proyek)
		.first<Proyek>();
	if (!p) return galat("proyek tidak ada", 404);
	const lap = siapa.jenis === "lapangan";
	const catat = (aksi: string, target: string, rinci?: unknown): Promise<unknown> =>
		env.DB.prepare("INSERT INTO log (akun, aksi, target, rinci) VALUES (?, ?, ?, ?)")
			.bind(siapa.akun, aksi, target, rinci === undefined ? null : JSON.stringify(rinci))
			.run();
	const badan = async (): Promise<Record<string, unknown>> => {
		const v = await req.json().catch(() => null);
		return v && typeof v === "object" && !Array.isArray(v) ? (v as Record<string, unknown>) : {};
	};
	const hariIni = async (tabel: string, syarat: string, ...isi: string[]): Promise<number> =>
		(
			await env.DB.prepare(`SELECT count(*) n FROM ${tabel} WHERE ${syarat}`)
				.bind(...isi)
				.first<{ n: number }>()
		)?.n ?? 0;
	const id = /^\d{1,12}$/.test(b[1] ?? "") ? Number(b[1]) : null;

	if (b.length === 0 && m === "GET") return semua(env, p, siapa);

	/* ---------- catatan ---------- */
	if (b[0] === "catatan" && b.length === 1 && m === "POST") {
		const i = await badan();
		const isi = teks(i.isi, 1000);
		const penulis = teks(i.penulis, 60) || (siapa.jenis === "mesin" ? "AI" : "");
		if (!isi) return galat("isi catatan kosong");
		if (!penulis) return galat("nama penulis wajib diisi");
		const jenis = typeof i.jenis === "string" && JENIS.includes(i.jenis) ? i.jenis : "revisi";
		const foto = typeof i.foto === "string" && i.foto ? i.foto : null;
		if (foto && (!NAMA_FOTO.test(foto) || !(await env.BERKAS.head(`proyek/${p.id}/foto/${foto}`))))
			return galat("fotonya belum terunggah");
		if (
			lap &&
			(await hariIni(
				"catatan",
				"tautan = ? AND dibuat > datetime('now', '-1 day')",
				siapa.tautan,
			)) >= CATATAN_LAPANGAN_SEHARI
		)
			return galat("catatan hari ini sudah terlalu banyak, lanjut besok", 429);
		const r = await env.DB.prepare(
			`INSERT INTO catatan (proyek_id, gedung, elemen, isi, penulis, akun, status, jenis, titik, foto, asal, tautan)
			 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
		)
			.bind(
				p.id,
				teks(i.gedung, 40) || null,
				teks(i.elemen, 120) || null,
				isi,
				penulis,
				siapa.akun,
				lap ? "masuk" : "baru",
				jenis,
				titikSah(i.titik) ? JSON.stringify(titikSah(i.titik)) : null,
				foto,
				lap ? "lapangan" : "kantor",
				lap ? siapa.tautan : null,
			)
			.run();
		return jawab({ ok: true, id: r.meta.last_row_id }, 201);
	}
	if (b[0] === "catatan" && id !== null && b.length === 2 && m === "POST") {
		if (lap) return galat("status catatan diubah tim kantor", 403);
		const i = await badan();
		const ke = teks(i.status, 10);
		const nama = teks(i.nama, 60) || (siapa.jenis === "mesin" ? "AI" : "");
		const hasil = teks(i.hasil, 1000) || null;
		if (!nama) return galat("nama wajib diisi");
		const x = await env.DB.prepare("SELECT status FROM catatan WHERE id = ? AND proyek_id = ?")
			.bind(id, p.id)
			.first<{ status: string }>();
		if (!x) return galat("catatan tidak ada", 404);
		if (siapa.jenis === "mesin") {
			if (ke !== "ai") return galat("AI cuma boleh menandai sudah dikerjakan", 403);
			if (x.status === "masuk")
				return galat("catatan lapangan ini belum diteruskan PA, jangan dikerjakan dulu", 409);
			if (x.status === "tutup") return galat("catatan ini sudah ditutup", 409);
			if (!hasil) return galat("tulis apa yang sudah dikerjakan");
		} else if (!["baru", "ai", "tutup"].includes(ke)) return galat("status tidak dikenal");
		// syarat status lama ikut di UPDATE, supaya dua orang yang menekan bersamaan tidak saling menimpa
		const r = await env.DB.prepare(
			`UPDATE catatan SET status = ?1, hasil = COALESCE(?2, hasil),
			 pengerja = CASE WHEN ?1 = 'ai' THEN ?3 ELSE pengerja END,
			 penutup = CASE WHEN ?1 = 'tutup' THEN ?3 ELSE NULL END,
			 diubah = datetime('now') WHERE id = ?4 AND proyek_id = ?5 AND status = ?6`,
		)
			.bind(ke, hasil, nama, id, p.id, x.status)
			.run();
		if (!r.meta.changes) return galat("catatan ini baru saja diubah orang lain, muat ulang", 409);
		await catat("catatan.status", `${p.id}/${id}`, { dari: x.status, ke, nama });
		return jawab({ ok: true });
	}

	/* ---------- foto catatan ---------- */
	if (b[0] === "foto" && b.length === 1 && m === "POST") {
		if (
			lap &&
			(await hariIni(
				"log",
				"aksi = 'foto.unggah' AND akun = ? AND waktu > datetime('now', '-1 day')",
				siapa.akun,
			)) >= FOTO_LAPANGAN_SEHARI
		)
			return galat("foto hari ini sudah terlalu banyak, lanjut besok", 429);
		const n = await simpanGambar(req, env, p.id, lap ? "lap" : "ktr", FOTO_MAKS);
		if (typeof n !== "string") return n;
		await catat("foto.unggah", `${p.id}/${n}`);
		return jawab({ ok: true, foto: n }, 201);
	}
	if (b[0] === "foto" && b.length === 2 && m === "GET") {
		if (!NAMA_FOTO.test(b[1])) return galat("nama foto salah");
		// lapangan cuma membuka foto dari catatan lapangan; foto kantor bisa memuat apa saja
		if (
			lap &&
			!(await env.DB.prepare(
				"SELECT id FROM catatan WHERE proyek_id = ? AND foto = ? AND asal = 'lapangan'",
			)
				.bind(p.id, b[1])
				.first())
		)
			return galat("gambar tidak ada", 404);
		return kirimGambar(env, p.id, b[1]);
	}

	/* ---------- log perubahan ---------- */
	if (b[0] === "perubahan" && b.length === 1 && m === "POST") {
		if (lap) return galat("log diisi tim kantor", 403);
		const i = await badan();
		const judul = teks(i.judul, 160);
		if (!judul) return galat("judul perubahan kosong");
		const tahap = Number(i.tahap);
		const r = await env.DB.prepare(
			"INSERT INTO perubahan (proyek_id, gedung, jenis, tahap, judul, alasan, titik, wajib, oleh) VALUES (?, ?, 'catatan', ?, ?, ?, ?, ?, ?)",
		)
			.bind(
				p.id,
				teks(i.gedung, 40) || null,
				tahap >= 1 && tahap <= 7 ? Math.floor(tahap) : null,
				judul,
				teks(i.alasan, 500) || null,
				titikSah(i.titik) ? JSON.stringify(titikSah(i.titik)) : null,
				i.wajib ? 1 : 0,
				teks(i.nama, 60) || siapa.akun,
			)
			.run();
		return jawab({ ok: true, id: r.meta.last_row_id }, 201);
	}
	if (b[0] === "perubahan" && id !== null && b[2] === "baca" && b.length === 3 && m === "POST") {
		const nama = teks((await badan()).nama, 60);
		if (!nama) return galat("nama wajib diisi");
		const r = await env.DB.prepare(
			`INSERT INTO dibaca (perubahan_id, nama, tautan) SELECT id, ?2, ?3 FROM perubahan
			 WHERE id = ?1 AND proyek_id = ?4 ${lap ? "AND sah = 1 AND (rilis IS NULL OR rilis IN (SELECT id FROM rilis WHERE proyek_id = ?4 AND rowid <= (SELECT rowid FROM rilis WHERE id = ?5)))" : ""}
			 ON CONFLICT DO NOTHING`,
		)
			.bind(
				id,
				nama,
				lap ? siapa.tautan : "",
				p.id,
				...(lap ? [(await rilisSah(env, p.id))?.id ?? ""] : []),
			)
			.run();
		return jawab({ ok: true, baru: !!r.meta.changes });
	}
	if (b[0] === "perubahan" && id !== null && b.length === 2 && m === "POST") {
		// pengesahan menentukan apa yang dikerjakan lapangan, jadi selalu lewat orang
		if (siapa.jenis !== "orang") return galat("perubahan disahkan orang, bukan AI", 403);
		const i = await badan();
		const nama = teks(i.nama, 60);
		if (!nama) return galat("nama wajib diisi");
		const sah = typeof i.sah === "boolean" ? Number(i.sah) : null;
		const wajib = typeof i.wajib === "boolean" ? Number(i.wajib) : null;
		if (sah === null && wajib === null) return galat("tidak ada yang diubah");
		// modelnya satu paket: satu perubahan tidak bisa sampai ke lapangan tanpa perubahan lain di versi yang sama
		if (
			sah !== null &&
			(await env.DB.prepare(
				"SELECT 1 FROM perubahan WHERE id = ? AND proyek_id = ? AND rilis IS NOT NULL",
			)
				.bind(id, p.id)
				.first())
		)
			return galat("perubahan model disahkan per versi, bukan satu-satu", 409);
		const r = await env.DB.prepare(
			`UPDATE perubahan SET wajib = COALESCE(?1, wajib), sah = COALESCE(?2, sah),
			 pengesah = CASE WHEN ?2 = 1 THEN ?3 WHEN ?2 = 0 THEN NULL ELSE pengesah END,
			 waktu_sah = CASE WHEN ?2 = 1 THEN datetime('now') WHEN ?2 = 0 THEN NULL ELSE waktu_sah END
			 WHERE id = ?4 AND proyek_id = ?5`,
		)
			.bind(wajib, sah, nama, id, p.id)
			.run();
		if (!r.meta.changes) return galat("perubahan tidak ada", 404);
		await catat("perubahan.sah", `${p.id}/${id}`, { sah, wajib, nama });
		return jawab({ ok: true });
	}

	/* ---------- versi yang dilihat lapangan ---------- */
	if (b[0] === "rilis" && b.length === 2 && m === "POST") {
		if (siapa.jenis !== "orang") return galat("versi disahkan orang, bukan AI", 403);
		const i = await badan();
		const nama = teks(i.nama, 60);
		if (!nama) return galat("nama wajib diisi");
		if (typeof i.sah !== "boolean") return galat("tidak ada yang diubah");
		const kini = await env.DB.prepare(
			"SELECT aktif FROM rilis WHERE id = ? AND proyek_id = ? AND modul = 'viewport' AND dihapus = 0",
		)
			.bind(b[1], p.id)
			.first<{ aktif: number }>();
		if (!kini) return galat("versi tidak ada", 404);
		if (i.sah) {
			// yang disahkan harus yang sedang dilihat, bukan versi yang keburu masuk sesudahnya
			if (!kini.aktif) return galat("sudah ada versi yang lebih baru, muat ulang dulu", 409);
			await env.DB.batch([
				env.DB.prepare(
					"UPDATE rilis SET sah = 1, pengesah = ?, waktu_sah = datetime('now') WHERE id = ?",
				).bind(nama, b[1]),
				env.DB.prepare(
					"UPDATE perubahan SET sah = 1, pengesah = ?, waktu_sah = datetime('now') WHERE proyek_id = ? AND rilis IS NOT NULL AND sah = 0",
				).bind(nama, p.id),
			]);
		} else {
			if ((await rilisSah(env, p.id))?.id !== b[1])
				return galat("versi ini bukan yang sedang dilihat lapangan", 409);
			await env.DB.prepare(
				"UPDATE rilis SET sah = 0, pengesah = NULL, waktu_sah = NULL WHERE id = ?",
			)
				.bind(b[1])
				.run();
			await env.DB.prepare(
				`UPDATE perubahan SET sah = 0, pengesah = NULL, waktu_sah = NULL WHERE proyek_id = ?1 AND NOT ${SAMPAI_SAH}`,
			)
				.bind(p.id, (await rilisSah(env, p.id))?.id ?? "")
				.run();
		}
		await catat("rilis.sah", `${p.id}/${b[1]}`, { sah: i.sah, nama });
		return jawab({ ok: true, sah: (await rilisSah(env, p.id))?.id ?? null });
	}

	/* ---------- gambar kartu proyek ---------- */
	if (b[0] === "gambar" && b.length === 1) {
		const pakai = lap
			? gambarLapangan(p, (await rilisSah(env, p.id))?.id)
			: (p.foto_pilihan ?? p.foto_otomatis);
		if (m === "GET") return pakai ? kirimGambar(env, p.id, pakai) : galat("belum ada gambar", 404);
		if (lap) return galat("gambar proyek diganti tim kantor", 403);
		const buang = async (n: string | null): Promise<void> => {
			if (n) await env.BERKAS.delete(`proyek/${p.id}/foto/${n}`);
		};
		if (m === "PUT") {
			const otomatis = url.searchParams.get("otomatis") === "1";
			const n = await simpanGambar(req, env, p.id, "kartu", GAMBAR_MAKS);
			if (typeof n !== "string") return n;
			await env.DB.prepare(
				otomatis
					? "UPDATE proyek SET foto_otomatis = ?1, foto_rilis = ?2 WHERE id = ?3"
					: "UPDATE proyek SET foto_pilihan = ?1 WHERE id = ?3 AND ?2 IS ?2",
			)
				.bind(n, url.searchParams.get("rilis"), p.id)
				.run();
			await buang(otomatis ? p.foto_otomatis : p.foto_pilihan);
			await catat("gambar.ganti", p.id, { otomatis });
			return jawab({ ok: true });
		}
		if (m === "DELETE") {
			await env.DB.prepare("UPDATE proyek SET foto_pilihan = NULL WHERE id = ?").bind(p.id).run();
			await buang(p.foto_pilihan);
			await catat("gambar.otomatis", p.id);
			return jawab({ ok: true });
		}
	}
	return galat("tidak ditemukan", 404);
};
