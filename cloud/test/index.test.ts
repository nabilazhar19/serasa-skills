import { createExecutionContext, env as envAsli, waitOnExecutionContext } from "cloudflare:test";
import { afterEach, beforeAll, describe, expect, it, vi } from "vite-plus/test";
import skema from "../migrations/0001_awal.sql?raw";
import skema2 from "../migrations/0002_viewport.sql?raw";
import skema3 from "../migrations/0003_peran.sql?raw";
import skema4 from "../migrations/0004_bersama.sql?raw";
import skema5 from "../migrations/0005_sah.sql?raw";
import { type Elemen, beda } from "../src/beda.ts";
import { tutupHarga } from "../src/bersama.ts";
import worker, { buatSlug, buatToken } from "../src/index.ts";

const AUD = "aud-uji-serasa";
// ASSETS tidak tersedia di uji, jadi index.html viewport diganti yang ringkas;
// yang diuji di sini penulisan ulang src="app.js" jadi /_app/app.js
const ASSETS = {
	fetch: async (r: Request) =>
		new URL(r.url).pathname === "/index.html"
			? new Response('<!doctype html><title>Serasa OS</title><script src="app.js"></script>', {
					headers: { "content-type": "text/html" },
				})
			: new Response("aset uji", { status: 404 }),
};
const env = { ...envAsli, ACCESS_AUD: AUD, ASSETS } as unknown as Env;
const OS = "https://os.serasa.cloud";
const KLIEN = "https://klien.serasa.cloud";

/* kunci RSA uji, menggantikan kunci Access asli; fetch ke alamat sertifikat Access dibelokkan ke sini */
let kunci: CryptoKeyPair;
let jwk: JsonWebKey;
const b64 = (u: Uint8Array | string): string => {
	const b = typeof u === "string" ? new TextEncoder().encode(u) : u;
	let s = "";
	for (const x of b) s += String.fromCharCode(x);
	return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
const jwt = async (isi: Record<string, unknown>, kid = "uji"): Promise<string> => {
	const kepala = b64(JSON.stringify({ alg: "RS256", kid, typ: "JWT" }));
	const badan = b64(
		JSON.stringify({
			iss: "https://nabilazhar.cloudflareaccess.com",
			aud: [AUD],
			exp: Math.floor(Date.now() / 1000) + 600,
			...isi,
		}),
	);
	const ttd = new Uint8Array(
		await crypto.subtle.sign(
			"RSASSA-PKCS1-v1_5",
			kunci.privateKey,
			new TextEncoder().encode(`${kepala}.${badan}`),
		),
	);
	return `${kepala}.${badan}.${b64(ttd)}`;
};
const tanya = async (
	url: string,
	init: RequestInit & { jwt?: string } = {},
	e: Env = env,
): Promise<Response> => {
	const h = new Headers(init.headers);
	if (init.jwt) h.set("cf-access-jwt-assertion", init.jwt);
	const ctx = createExecutionContext();
	const r = await worker.fetch(
		new Request(url, { ...init, headers: h }) as Request<unknown, IncomingRequestCfProperties>,
		e,
		ctx,
	);
	await waitOnExecutionContext(ctx);
	return r;
};

beforeAll(async () => {
	for (const q of [skema, skema2, skema3, skema4, skema5]
		.join(";\n")
		.replace(/--[^\n]*/g, "")
		.split(";")
		.map((x) => x.trim())
		.filter(Boolean))
		await env.DB.prepare(q).run();
	kunci = (await crypto.subtle.generateKey(
		{
			name: "RSASSA-PKCS1-v1_5",
			modulusLength: 2048,
			publicExponent: new Uint8Array([1, 0, 1]),
			hash: "SHA-256",
		},
		true,
		["sign", "verify"],
	)) as CryptoKeyPair;
	jwk = {
		...((await crypto.subtle.exportKey("jwk", kunci.publicKey)) as JsonWebKey),
		kid: "uji",
	} as JsonWebKey;
	const asli = globalThis.fetch;
	vi.spyOn(globalThis, "fetch").mockImplementation(
		async (input: RequestInfo | URL, init?: RequestInit) => {
			const u = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
			if (u === "https://nabilazhar.cloudflareaccess.com/cdn-cgi/access/certs")
				return Response.json({ keys: [jwk] });
			return asli(input, init);
		},
	);
});
afterEach(() => undefined);

describe("alat", () => {
	it("token 16 huruf/angka dan selalu berbeda", () => {
		const a = new Set(Array.from({ length: 500 }, buatToken));
		expect(a.size).toBe(500);
		for (const t of a) expect(t).toMatch(/^[A-Za-z0-9]{16}$/);
	});
	it("slug dari nama proyek", () => {
		expect(buatSlug("Andara House")).toBe("andara-house");
		expect(buatSlug("0084_ANDARA HOUSE / Tahap 2")).toBe("0084-andara-house-tahap-2");
		expect(buatSlug("***")).toBe("proyek");
	});
});

describe("os.serasa.cloud dijaga Access", () => {
	it("tanpa login ditolak", async () => {
		expect((await tanya(`${OS}/api/saya`)).status).toBe(403);
	});
	it("AUD belum diisi: semua ditolak, walau JWT sah", async () => {
		const r = await tanya(
			`${OS}/api/saya`,
			{ jwt: await jwt({ email: "nabilazhar19@gmail.com" }) },
			envAsli as Env,
		);
		expect(r.status).toBe(403);
	});
	it("JWT sah: dikenali sebagai orang", async () => {
		const r = await tanya(`${OS}/api/saya`, {
			jwt: await jwt({ email: "Tim.Serasa.Architect@gmail.com" }),
		});
		expect(r.status).toBe(200);
		expect(await r.json()).toEqual({ akun: "tim.serasa.architect@gmail.com", jenis: "orang" });
	});
	it("AUD lain, kedaluwarsa, penerbit lain, atau tanda tangan palsu ditolak", async () => {
		for (const t of [
			await jwt({ email: "a@b.c", aud: ["aud-lain"] }),
			await jwt({ email: "a@b.c", exp: Math.floor(Date.now() / 1000) - 120 }),
			await jwt({ email: "a@b.c", iss: "https://lain.cloudflareaccess.com" }),
			(await jwt({ email: "a@b.c" })).replace(/\.[^.]+$/, ".AAAA"),
			await jwt({ email: "a@b.c" }, "kunci-lain"),
		])
			expect((await tanya(`${OS}/api/saya`, { jwt: t })).status).toBe(403);
	});
	it("service token (mesin) boleh ke API, tidak ke aplikasi", async () => {
		const t = await jwt({ common_name: "serasa-sync.access" });
		expect(await (await tanya(`${OS}/api/saya`, { jwt: t })).json()).toEqual({
			akun: "mesin:serasa-sync.access",
			jenis: "mesin",
		});
		expect((await tanya(`${OS}/`, { jwt: t })).status).toBe(403);
	});
	it("alamat lain ditolak", async () => {
		expect((await tanya("https://serasa-os.example.com/")).status).toBe(404);
	});
});

describe("terbit rilis lalu link klien", () => {
	const unggah = async (
		t: string,
		rilis: string,
		berkas: Record<string, string>,
		nama = "Andara House",
	) => {
		for (const [n, isi] of Object.entries(berkas)) {
			const r = await tanya(`${OS}/api/terbit/0084/env/${rilis}/${n}`, {
				method: "PUT",
				body: isi,
				jwt: t,
			});
			expect(r.status, n).toBe(200);
		}
		return tanya(`${OS}/api/terbit/0084/env/${rilis}/selesai`, {
			method: "POST",
			jwt: t,
			body: JSON.stringify({
				nama,
				kode: "0084",
				label: `Uji ${rilis}`,
				berkas: Object.keys(berkas),
			}),
		});
	};
	let mesin: string;
	let orang: string;
	let url: string;
	let token: string;

	beforeAll(async () => {
		mesin = await jwt({ common_name: "serasa-sync.access" });
		orang = await jwt({ email: "nabilazhar19@gmail.com" });
	});

	it("rilis ditutup hanya kalau semua berkas sudah ada", async () => {
		await tanya(`${OS}/api/terbit/0084/env/r00001/env.json`, {
			method: "PUT",
			body: "{}",
			jwt: mesin,
		});
		const r = await tanya(`${OS}/api/terbit/0084/env/r00001/selesai`, {
			method: "POST",
			jwt: mesin,
			body: JSON.stringify({ nama: "Andara House", berkas: ["env.json", "model.json.gz"] }),
		});
		expect(r.status).toBe(409);
		expect(((await r.json()) as { kurang: string[] }).kurang).toEqual(["model.json.gz"]);
	});

	it("rilis pertama aktif, proyek otomatis terdaftar", async () => {
		const r = await unggah(mesin, "r00001", {
			"env.json": '{"versi":1}',
			"model.json.gz": "x",
		});
		expect(r.status).toBe(200);
		const p = (await (await tanya(`${OS}/api/proyek`, { jwt: orang })).json()) as Array<{
			id: string;
			slug: string;
		}>;
		expect(p).toEqual([expect.objectContaining({ id: "0084", slug: "andara-house" })]);
	});

	it("mesin tidak boleh membuat link; orang boleh", async () => {
		expect(
			(await tanya(`${OS}/api/proyek/0084/tautan`, { method: "POST", jwt: mesin, body: "{}" }))
				.status,
		).toBe(403);
		const r = await tanya(`${OS}/api/proyek/0084/tautan`, {
			method: "POST",
			jwt: orang,
			body: JSON.stringify({ label: "Pak Andara" }),
		});
		expect(r.status).toBe(201);
		({ url, token } = (await r.json()) as { url: string; token: string });
		expect(url).toBe(`${KLIEN}/andara-house-${token}`);
	});

	it("link membuka halaman proyek itu saja, tanpa diindeks mesin pencari", async () => {
		const r = await tanya(`${url}/`);
		expect(r.status).toBe(200);
		expect(r.headers.get("x-robots-tag")).toContain("noindex");
		const h = await r.text();
		expect(h).toContain("/_app/app.js");
		const d = (await (await tanya(`${url}/data/proyek.json`)).json()) as any;
		expect(d).toMatchObject({ klien: true, tanpaHarga: true });
		expect(d.proyek).toHaveLength(1);
		expect(d.proyek[0].cfg.berkas).toContain("env.json");
		expect(await (await tanya(`${url}/data/andara-house/env.json`)).text()).toBe('{"versi":1}');
	});

	it("token salah, berkas di luar rilis, dan path aneh dijawab sama: link tidak aktif", async () => {
		const salah = url.replace(/.$/, (c) => (c === "A" ? "B" : "A"));
		for (const u of [
			salah,
			`${KLIEN}/andara-house-pendek`,
			`${url}/data/../../rilis/r00001/env.json`,
			`${url}/data/andara-house/rab-rumah.json`,
			`${url}/data/andara-house/model.json.gz`,
			`${url}/data/proyek-lain/env.json`,
			`${url}/api/bersama/andara-house`,
			`${url}/lain`,
		]) {
			const r = await tanya(u);
			expect(r.status, u).toBe(404);
			expect(await r.text(), u).not.toContain("Andara");
		}
	});

	it("slug lama dialihkan ke slug baru, token tetap", async () => {
		const r = await tanya(`${KLIEN}/nama-lama-${token}`);
		expect(r.status).toBe(301);
		expect(r.headers.get("location")).toBe(url);
	});

	it("jumlah dilihat tercatat", async () => {
		const d = (await (
			await tanya(`${OS}/api/proyek/0084/tautan`, { jwt: orang })
		).json()) as Array<{ token: string; dilihat: number }>;
		expect(d.find((x) => x.token === token)?.dilihat).toBeGreaterThanOrEqual(1);
	});

	it("rilis baru langsung tampil; hanya 2 rilis terakhir yang disimpan", async () => {
		expect((await unggah(mesin, "r00002", { "env.json": '{"versi":2}' })).status).toBe(200);
		expect((await unggah(mesin, "r00003", { "env.json": '{"versi":3}' })).status).toBe(200);
		expect(await (await tanya(`${url}/data/andara-house/env.json`)).text()).toBe('{"versi":3}');
		expect(await env.BERKAS.get("proyek/0084/rilis/r00001/env.json")).toBeNull();
		expect(await env.BERKAS.get("proyek/0084/rilis/r00002/env.json")).not.toBeNull();
		const tutup = await tanya(`${OS}/api/terbit/0084/env/r00002/env.json`, {
			method: "PUT",
			body: "x",
			jwt: mesin,
		});
		expect(tutup.status).toBe(409);
	});

	it("link dicabut langsung mati", async () => {
		expect(
			(await tanya(`${OS}/api/tautan/${token}/cabut`, { method: "POST", jwt: orang })).status,
		).toBe(200);
		expect((await tanya(url)).status).toBe(404);
		expect((await tanya(`${url}/data/andara-house/env.json`)).status).toBe(404);
		expect(
			(await tanya(`${OS}/api/tautan/${token}/cabut`, { method: "POST", jwt: orang })).status,
		).toBe(404);
	});

	it("link kedaluwarsa mati", async () => {
		const r = await tanya(`${OS}/api/proyek/0084/tautan`, {
			method: "POST",
			jwt: orang,
			body: JSON.stringify({ label: "lama", kedaluwarsa: "2020-01-01T00:00:00Z" }),
		});
		const { url: u } = (await r.json()) as { url: string };
		expect((await tanya(u)).status).toBe(404);
	});
});

describe("viewport di os.serasa.cloud", () => {
	const minta = async (jalan: string, init?: RequestInit, token?: string) => {
		const h = new Headers(init?.headers);
		if (token) h.set("authorization", `Bearer ${token}`);
		const ctx = createExecutionContext();
		const r = await worker.fetch(
			new Request(OS + jalan, { ...init, headers: h }) as Request<
				unknown,
				IncomingRequestCfProperties
			>,
			env,
			ctx,
		);
		await waitOnExecutionContext(ctx);
		return r;
	};
	const sebagaiOrang = async (jalan: string, init?: RequestInit) => {
		const h = new Headers(init?.headers);
		h.set("cf-access-jwt-assertion", await jwt({ email: "nabilazhar19@gmail.com" }));
		return minta(jalan, { ...init, headers: h });
	};

	let token = "";

	it("orang bisa membuat token terbit, dan token itu hanya ditampilkan sekali", async () => {
		const r = await sebagaiOrang("/api/token", {
			method: "POST",
			body: JSON.stringify({ nama: "sync uji" }),
		});
		expect(r.status).toBe(200);
		const j = (await r.json()) as { token: string; id: string };
		expect(j.token).toMatch(/^[A-Za-z0-9]{48}$/);
		token = j.token;
		const daftar = (await (await sebagaiOrang("/api/token")).json()) as Record<string, unknown>[];
		expect(daftar.some((x) => x.nama === "sync uji")).toBe(true);
		expect(JSON.stringify(daftar)).not.toContain(token);
	});

	it("terbit dengan token jalan; token salah atau dicabut ditolak", async () => {
		const naik = async (tok: string, rilis: string) =>
			(
				await minta(
					`/api/terbit/uji-vp/viewport/${rilis}/proyek.json`,
					{ method: "PUT", body: "{}" },
					tok,
				)
			).status;
		expect(await naik(token, "r-vp-1")).toBe(200);
		expect(await naik("x".repeat(48), "r-vp-1")).toBe(403);
		expect(
			await minta("/api/terbit/uji-vp/viewport/r-vp-1/proyek.json", { method: "PUT", body: "{}" }),
		).toHaveProperty("status", 403);

		const tutup = await minta(
			"/api/terbit/uji-vp/viewport/r-vp-1/selesai",
			{
				method: "POST",
				body: JSON.stringify({
					nama: "Proyek Uji Viewport",
					kode: "9999",
					berkas: ["proyek.json"],
					cfg: { bangunan: { rumah: "Rumah" }, L0: 10 },
					ringkas: { jenis: "Rumah tinggal", siap: { rab: { s: "jalan" } } },
				}),
			},
			token,
		);
		expect(tutup.status).toBe(200);
	});

	it("daftar proyek memakai slug, cfg, dan ringkasan dari rilis", async () => {
		const j = (await (await sebagaiOrang("/data/proyek.json")).json()) as {
			proyek: {
				id: string;
				nama: string;
				buka: boolean;
				cfg: { L0: number };
				siap: Record<string, { s: string }>;
			}[];
		};
		const p = j.proyek.find((x) => x.nama === "Proyek Uji Viewport");
		expect(p).toBeTruthy();
		expect(p?.id).toBe("proyek-uji-viewport");
		expect(p?.buka).toBe(true);
		expect(p?.cfg.L0).toBe(10);
		expect(p?.siap.rab.s).toBe("jalan");
		expect(p?.siap.env.s).toBe("belum");
	});

	it("berkas data diambil dari rilis aktif; proyek dan berkas asing ditolak", async () => {
		expect((await sebagaiOrang("/data/proyek-uji-viewport/proyek.json")).status).toBe(200);
		expect((await sebagaiOrang("/data/proyek-uji-viewport/tidak-ada.json")).status).toBe(404);
		expect((await sebagaiOrang("/data/entah/proyek.json")).status).toBe(404);
		// ".." sudah dibereskan URL sebelum sampai Worker; yang disandikan ditolak nama berkasnya
		expect((await sebagaiOrang("/data/proyek-uji-viewport/../rahasia")).status).toBe(404);
		expect((await sebagaiOrang("/data/proyek-uji-viewport/nama aneh$.json")).status).toBe(400);
	});

	it("tanpa login Access, halaman dan data ditolak", async () => {
		expect((await minta("/data/proyek.json")).status).toBe(403);
		expect((await minta("/sambung")).status).toBe(403);
	});

	it("halaman sambung tampil untuk orang", async () => {
		const r = await sebagaiOrang("/sambung");
		expect(r.status).toBe(200);
		expect(await r.text()).toContain("Sambungkan komputer");
	});

	it("kiriman rilis lewat host klien: wajib token, dan os.serasa.cloud tetap dijaga Access", async () => {
		const kirim = async (tok?: string) => {
			const h = new Headers();
			if (tok) h.set("authorization", `Bearer ${tok}`);
			const ctx = createExecutionContext();
			const r = await worker.fetch(
				new Request(KLIEN + "/_terbit/uji-vp2/viewport/r-vp-9/proyek.json", {
					method: "PUT",
					body: "{}",
					headers: h,
				}) as Request<unknown, IncomingRequestCfProperties>,
				env,
				ctx,
			);
			await waitOnExecutionContext(ctx);
			return r.status;
		};
		expect(await kirim()).toBe(403);
		expect(await kirim("y".repeat(48))).toBe(403);
		expect(await kirim(token)).toBe(200);
		// host tim tidak melonggarkan Access: tanpa JWT tetap ditolak, token terbit tidak membuka halaman
		expect((await minta("/data/proyek.json", undefined, token)).status).toBe(403);
		expect((await minta("/", undefined, token)).status).toBe(403);
	});

	it("token yang dicabut tidak bisa dipakai lagi", async () => {
		const daftar = (await (await sebagaiOrang("/api/token")).json()) as {
			id: string;
			nama: string;
		}[];
		const id = daftar.find((x) => x.nama === "sync uji")?.id;
		expect((await sebagaiOrang(`/api/token/${id}/cabut`, { method: "POST" })).status).toBe(200);
		expect(
			(
				await minta(
					"/api/terbit/uji-vp/viewport/r-vp-2/proyek.json",
					{ method: "PUT", body: "{}" },
					token,
				)
			).status,
		).toBe(403);
	});
});

describe("link lapangan dan klien, tanpa login", () => {
	const minta = async (url: string, init?: RequestInit) => {
		const ctx = createExecutionContext();
		const r = await worker.fetch(
			new Request(url, init) as Request<unknown, IncomingRequestCfProperties>,
			env,
			ctx,
		);
		await waitOnExecutionContext(ctx);
		return r;
	};
	const sebagaiOrang = async (url: string, init?: RequestInit) => {
		const h = new Headers(init?.headers);
		h.set("cf-access-jwt-assertion", await jwt({ email: "tim.serasa.architect@gmail.com" }));
		return minta(url, { ...init, headers: h });
	};
	// RAB yang diterbitkan: ada harga satuan, total, upah, dan analisa harga
	const RAB = {
		total: 500_000_000,
		baris: [
			{
				u: "Pasangan bata merah",
				s: "bata merah 5x11x22, 1:4",
				k: "A-DIN-01",
				v: 120.5,
				sat: "m2",
				h: 185_000,
				t: 22_292_500,
				up: 9_000_000,
				b: "IV",
				e: [1, 2],
				ct: "Paket terpasang Rp35–45 jt, 3 kWp",
			},
		],
		analisa: [{ k: "A-DIN-01", komp: [["bata merah", "bh", 70, 1200]] }],
		rekap: { grand: 600_000_000, tambahan: [{ nama: "PPN", nilai: 55_000_000 }] },
	};
	// geometri base64 yang kebetulan mirip tulisan harga
	const MODEL = { m: [{ p: "AARp5000jt+Rp12/9jt==" }] };
	let proyek = "";
	let lap = "";
	let kl = "";

	it("terbit satu proyek dengan RAB berharga", async () => {
		const tok = (await (
			await sebagaiOrang(`${OS}/api/token`, {
				method: "POST",
				body: JSON.stringify({ nama: "sync lapangan" }),
			})
		).json()) as { token: string };
		const naik = (berkas: string, isi: unknown) =>
			minta(`${KLIEN}/_terbit/uji-lap/viewport/r-lap-1/${berkas}`, {
				method: "PUT",
				body: JSON.stringify(isi),
				headers: { authorization: `Bearer ${tok.token}` },
			});
		expect((await naik("rab-rumah.json", RAB)).status).toBe(200);
		expect(
			(
				await naik("proyek.json", {
					gedung: {
						rumah: {
							batas: 700_000_000,
							luas: 90,
							log: [["22 Des", "RAB sinkron 3D, Rp1.611.178.302"]],
						},
					},
				})
			).status,
		).toBe(200);
		expect(
			(await naik("konstruksi.json", { total: 5, tahap: [{ id: 1, n: "Pondasi", nilai: 9 }] }))
				.status,
		).toBe(200);
		expect((await naik("gambar/ded-101.webp", "RIFF-uji")).status).toBe(200);
		expect((await naik("model-rumah.json", MODEL)).status).toBe(200);
		const tutup = await minta(`${KLIEN}/_terbit/uji-lap/viewport/r-lap-1/selesai`, {
			method: "POST",
			body: JSON.stringify({
				nama: "Rumah Uji Lapangan",
				kode: "9001",
				berkas: [
					"rab-rumah.json",
					"proyek.json",
					"konstruksi.json",
					"model-rumah.json",
					"gambar/ded-101.webp",
				],
				cfg: { ged: { rumah: "Rumah" } },
				ringkas: {
					rab: { total: 500_000_000 },
					tahap: { dicatat: true, kini: 2 },
					siap: { rab: { s: "jalan" } },
					ket: "tier M, RAB Rp 500.000.000",
				},
			}),
			headers: { authorization: `Bearer ${tok.token}` },
		});
		expect(tutup.status).toBe(200);
		const daftar = (await (await sebagaiOrang(`${OS}/api/proyek`)).json()) as {
			id: string;
			nama: string;
		}[];
		proyek = daftar.find((x) => x.nama === "Rumah Uji Lapangan")?.id ?? "";
		expect(proyek).toBeTruthy();
	});

	it("orang membuat link lapangan dan klien; peran lain ditolak", async () => {
		const buat = (isi: unknown) =>
			sebagaiOrang(`${OS}/api/proyek/${proyek}/tautan`, {
				method: "POST",
				body: JSON.stringify(isi),
			});
		expect((await buat({ peran: "tim" })).status).toBe(400);
		expect((await buat({ peran: "lapangan", pin: "12" })).status).toBe(400);
		const a = await buat({ peran: "lapangan", label: "mandor" });
		expect(a.status).toBe(201);
		lap = ((await a.json()) as { url: string }).url;
		const b = await buat({ peran: "klien" });
		kl = ((await b.json()) as { url: string }).url;
		expect(lap).toContain("rumah-uji-lapangan-");
		// daftar tidak pernah menampilkan PIN-nya
		const d = (await (await sebagaiOrang(`${OS}/api/proyek/${proyek}/tautan`)).json()) as {
			peran: string;
			pin: boolean;
		}[];
		expect(d.map((x) => x.peran).sort()).toEqual(["klien", "lapangan"]);
		expect(JSON.stringify(d)).not.toContain("pin_hash");
	});

	it("sebelum ada versi yang disahkan, link lapangan cuma berisi pesan", async () => {
		const h = await (await minta(lap)).text();
		expect(h).toContain("Belum ada versi yang disahkan");
		const d = `${lap}/data`;
		expect((await minta(`${d}/rumah-uji-lapangan/rab-rumah.json`)).status).toBe(404);
		const p = ((await (await minta(`${d}/proyek.json`)).json()) as { proyek: any[] }).proyek[0];
		expect(p).toMatchObject({ buka: false, cfg: {} });
		const r = await sebagaiOrang(`${OS}/api/bersama/rumah-uji-lapangan/rilis/r-lap-1`, {
			method: "POST",
			body: JSON.stringify({ sah: true, nama: "Rani" }),
		});
		expect(r.status).toBe(200);
	});

	it("link lapangan membuka viewport tanpa login", async () => {
		expect((await minta(lap)).status).toBe(302); // dialihkan supaya app.js dapat path relatif
		const r = await minta(`${lap}/`);
		expect(r.status).toBe(200);
		const h = await r.text();
		expect(h).toContain('src="/_app/app.js"');
		expect(r.headers.get("x-robots-tag")).toContain("noindex");
	});

	it("data lapangan sampai tanpa satu pun angka harga", async () => {
		const slug =
			lap
				.split("/")
				.pop()
				?.replace(/-[A-Za-z0-9]{16}$/, "") ?? "";
		const rab = (await (await minta(`${lap}/data/${slug}/rab-rumah.json`)).json()) as {
			baris: Record<string, unknown>[];
			analisa?: unknown;
			rekap?: unknown;
			total?: unknown;
		};
		// spek dan volume tetap ada: itu yang dipakai di lapangan
		expect(rab.baris[0].s).toBe("bata merah 5x11x22, 1:4");
		expect(rab.baris[0].v).toBe(120.5);
		expect(rab.baris[0].sat).toBe("m2");
		// harga satuan, total, upah, analisa, dan rekap tidak ikut
		for (const k of ["h", "t", "up"]) expect(rab.baris[0]).not.toHaveProperty(k);
		expect(rab).not.toHaveProperty("analisa");
		expect(rab).not.toHaveProperty("rekap");
		expect(rab).not.toHaveProperty("total");
		expect(JSON.stringify(rab)).not.toContain("185000");
		expect(JSON.stringify(rab)).not.toContain("22292500");

		// model 3D sampai utuh
		expect(await (await minta(`${lap}/data/${slug}/model-rumah.json`)).json()).toEqual(MODEL);

		// batas biaya klien di kartu proyek ikut dibuang
		const prj = (await (await minta(`${lap}/data/${slug}/proyek.json`)).json()) as {
			gedung: { rumah: Record<string, unknown> };
		};
		expect(prj.gedung.rumah.luas).toBe(90);
		expect(prj.gedung.rumah).not.toHaveProperty("batas");

		// harga yang tertulis di kalimat bebas ikut ditutup, angka teknisnya tetap
		expect(rab.baris[0].ct).toContain("3 kWp");
		expect(JSON.stringify(rab)).not.toMatch(/35|45/);
		expect(JSON.stringify(prj)).toContain("RAB sinkron 3D");
		expect(JSON.stringify(prj)).not.toContain("611");

		// nilai tiap tahap konstruksi juga
		const kon = (await (await minta(`${lap}/data/${slug}/konstruksi.json`)).json()) as {
			tahap: Record<string, unknown>[];
			total?: unknown;
		};
		expect(kon.tahap[0].n).toBe("Pondasi");
		expect(kon.tahap[0]).not.toHaveProperty("nilai");
		expect(kon).not.toHaveProperty("total");

		// daftar proyek untuk link ini: cuma proyeknya sendiri, ditandai tanpa harga
		const dp = (await (await minta(`${lap}/data/proyek.json`)).json()) as {
			tanpaHarga: boolean;
			proyek: { nama: string; rab?: unknown; siap: Record<string, unknown> }[];
		};
		expect(dp.tanpaHarga).toBe(true);
		expect(dp.proyek).toHaveLength(1);
		expect(dp.proyek[0].nama).toBe("Rumah Uji Lapangan");
		expect(dp.proyek[0]).not.toHaveProperty("rab");
		expect(JSON.stringify(dp)).not.toContain("500.000");
		// checklist perencanaan catatan kerja tim, bukan buat lapangan
		expect(dp.proyek[0]).not.toHaveProperty("tahap");
		expect((await minta(`${lap}/data/${slug}/tahapan.json`)).status).toBe(403);
		expect(dp.proyek[0].siap).not.toHaveProperty("rab");
	});

	it("berkas di luar daftar lapangan ditolak, bukan dikirim mentah", async () => {
		const slug =
			lap
				.split("/")
				.pop()
				?.replace(/-[A-Za-z0-9]{16}$/, "") ?? "";
		expect((await minta(`${lap}/data/${slug}/rahasia.json`)).status).toBe(403);
		expect((await minta(`${lap}/data/proyek-lain/rab-rumah.json`)).status).toBe(404);
		expect((await minta(`${lap}/data/${slug}/rahasia/rab.json`)).status).toBe(403);
		expect((await minta(`${lap}/data/${slug}/gambar/a/b.webp`)).status).toBe(404);
	});

	it("lembar gambar kerja (webp) terbuka di link lapangan", async () => {
		const slug =
			lap
				.split("/")
				.pop()
				?.replace(/-[A-Za-z0-9]{16}$/, "") ?? "";
		const r = await minta(`${lap}/data/${slug}/gambar/ded-101.webp`);
		expect(r.status).toBe(200);
		expect(r.headers.get("content-type")).toBe("image/webp");
	});

	it("PIN: link terkunci sampai PIN benar, lalu perangkat itu diingat", async () => {
		const r = await sebagaiOrang(`${OS}/api/proyek/${proyek}/tautan`, {
			method: "POST",
			body: JSON.stringify({ peran: "lapangan", pin: "4821" }),
		});
		const url = ((await r.json()) as { url: string }).url;
		expect((await minta(`${url}/`)).status).toBe(401);
		expect(await (await minta(`${url}/`)).text()).toContain("PIN");

		const salah = await minta(`${url}/_pin`, {
			method: "POST",
			body: new URLSearchParams({ pin: "0000" }),
		});
		expect(salah.status).toBe(403);
		expect(await salah.text()).toContain("PIN salah");

		const benar = await minta(`${url}/_pin`, {
			method: "POST",
			body: new URLSearchParams({ pin: "4821" }),
		});
		expect(benar.status).toBe(303);
		const kuki = benar.headers.get("set-cookie") ?? "";
		expect(kuki).toContain("HttpOnly");
		expect(kuki).toContain("Secure");
		const bawa = await minta(`${url}/`, { headers: { cookie: kuki.split(";")[0] } });
		expect(bawa.status).toBe(200);
		// kuki link lain tidak dipakai ulang
		expect((await minta(`${lap}/`, { headers: { cookie: kuki.split(";")[0] } })).status).toBe(200);
	});

	it("link klien belum terisi sebelum analisis lingkungannya diterbitkan", async () => {
		const r = await minta(kl);
		expect(r.status).toBe(200);
		const h = await r.text();
		expect(h).toContain("sedang disiapkan");
		expect(h).not.toContain("/_app/app.js");
	});

	it("link dicabut mati untuk dua-duanya", async () => {
		const d = (await (await sebagaiOrang(`${OS}/api/proyek/${proyek}/tautan`)).json()) as {
			token: string;
			peran: string;
		}[];
		for (const x of d)
			expect(
				(await sebagaiOrang(`${OS}/api/tautan/${x.token}/cabut`, { method: "POST" })).status,
			).toBe(200);
		expect((await minta(`${lap}/`)).status).toBe(404);
		expect((await minta(kl)).status).toBe(404);
	});
});

describe("beda dua rilis jadi log perubahan", () => {
	const kolom = (k: string, x: number, t = "K-3535"): Elemen => ({
		k,
		n: k,
		t,
		c: "kolom",
		b: [x, 0, 0, x + 35, 35, 300],
	});
	it("rilis pertama jadi satu baris, bukan ratusan", () => {
		const u = beda(null, [kolom("K-1", 0), kolom("K-2", 400)]);
		expect(u).toHaveLength(1);
		expect(u[0]).toMatchObject({ jenis: "awal", wajib: false });
	});
	it("digeser, diganti, ditambah, dan dihapus terpisah; yang sama tidak tercatat", () => {
		const u = beda(
			[kolom("K-1", 0), kolom("K-2", 400), kolom("K-3", 800), kolom("K-4", 1200)],
			[kolom("K-1", 0), kolom("K-2", 430), kolom("K-3", 800, "K-4040"), kolom("K-5", 1600)],
		);
		const o = Object.fromEntries(u.map((x) => [x.jenis, x]));
		expect(Object.keys(o).sort()).toEqual(["ganti", "geser", "hapus", "tambah"]);
		expect(o.geser.elemen).toEqual([{ k: "K-2", n: "K-2", kini: "geser 30 cm" }]);
		expect(o.ganti.elemen[0]).toMatchObject({ dulu: "K-3535, 35 × 35 × 300 cm" });
		expect(o.geser).toMatchObject({ tahap: 2, wajib: true, judul: "1 kolom digeser" });
		expect(o.geser.titik).toEqual([448, 18, 150]);
	});
	it("ganti kode saja, geser di bawah setengah cm, dan urutan elemen bukan perubahan", () => {
		expect(
			beda([kolom("K-1", 0), kolom("K-2", 400)], [kolom("KX", 400), kolom("K-1", 0.4)]),
		).toEqual([]);
	});
	it("kode ganda tetap berpasangan", () => {
		expect(
			beda([kolom("K-1", 0), kolom("K-1", 400)], [kolom("K-1", 400), kolom("K-1", 0)]),
		).toEqual([]);
	});
});

describe("catatan, log, dan gambar bersama", () => {
	const JPG = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3]);
	let orang = "";
	let token = "";
	let lap = "";
	let lapLain = "";
	const api = async (
		alamat: string,
		cara: string,
		badan?: unknown,
		kepala: Record<string, string> = {},
	): Promise<{ status: number; isi: any }> => {
		const r = await tanya(alamat, {
			method: cara,
			headers: kepala,
			body:
				badan === undefined
					? undefined
					: badan instanceof Uint8Array
						? badan
						: JSON.stringify(badan),
		});
		const t = await r.text();
		let isi: unknown = t;
		try {
			isi = JSON.parse(t);
		} catch {
			/* gambar */
		}
		return { status: r.status, isi };
	};
	const tim = (jalan: string, cara = "GET", badan?: unknown, k = {}) =>
		api(`${OS}/api/bersama/rumah-bersama${jalan}`, cara, badan, {
			"cf-access-jwt-assertion": orang,
			...k,
		});
	const ai = (jalan: string, cara = "GET", badan?: unknown) =>
		api(`${KLIEN}/_kerja/rumah-bersama${jalan}`, cara, badan, { authorization: `Bearer ${token}` });
	const lpg = (jalan: string, cara = "GET", badan?: unknown, link = lap) =>
		api(`${link}/api/bersama/rumah-bersama${jalan}`, cara, badan);
	const terbit = async (rilis: string, E: unknown[], alasan?: string) => {
		const a = `${KLIEN}/_terbit/rb01/viewport/${rilis}`;
		const h = { authorization: `Bearer ${token}` };
		await api(`${a}/elemen-rumah.json`, "PUT", E, h);
		return api(
			`${a}/selesai`,
			"POST",
			{ nama: "Rumah Bersama", berkas: ["elemen-rumah.json"], alasan },
			h,
		);
	};
	const kolom = (x: number) => ({
		k: "K-1",
		n: "Kolom 1",
		t: "K",
		c: "kolom",
		b: [x, 0, 0, x + 35, 35, 300],
	});

	beforeAll(async () => {
		orang = await jwt({ email: "tim@serasa.id" });
		const j = { "cf-access-jwt-assertion": orang };
		token = (await api(`${OS}/api/token`, "POST", { nama: "kerja" }, j)).isi.token;
		expect((await terbit("r-1000001", [kolom(0)])).isi.perubahan).toBe(1);
		await api(`${KLIEN}/_terbit/rl02/viewport/r-1000009/elemen-rumah.json`, "PUT", [kolom(0)], {
			authorization: `Bearer ${token}`,
		});
		await api(
			`${KLIEN}/_terbit/rl02/viewport/r-1000009/selesai`,
			"POST",
			{ nama: "Rumah Lain", berkas: ["elemen-rumah.json"] },
			{ authorization: `Bearer ${token}` },
		);
		const link = async (p: string) =>
			(await api(`${OS}/api/proyek/${p}/tautan`, "POST", { peran: "lapangan" }, j)).isi.url;
		lap = await link("rb01");
		lapLain = await link("rl02");
	});

	it("tanpa login atau token ditolak", async () => {
		expect((await api(`${OS}/api/bersama/rumah-bersama`, "GET")).status).toBe(403);
		expect((await api(`${KLIEN}/_kerja/rumah-bersama`, "GET")).status).toBe(403);
	});
	it("catatan kantor: AI menandai dikerjakan, orang yang menutup", async () => {
		const { isi } = await tim("/catatan", "POST", {
			isi: "Geser pintu 10 cm",
			penulis: "Rani",
			elemen: "P-01",
			titik: [10, 20.04, 30],
		});
		expect((await ai("")).isi.catatan[0]).toMatchObject({
			elemen: "P-01",
			titik: [10, 20, 30],
			status: "baru",
		});
		expect((await ai(`/catatan/${isi.id}`, "POST", { status: "tutup", hasil: "x" })).status).toBe(
			403,
		);
		expect((await ai(`/catatan/${isi.id}`, "POST", { status: "ai" })).status).toBe(400);
		expect(
			(await ai(`/catatan/${isi.id}`, "POST", { status: "ai", hasil: "Digeser 10 cm" })).status,
		).toBe(200);
		expect(
			(await tim(`/catatan/${isi.id}`, "POST", { status: "tutup", nama: "Rani" })).status,
		).toBe(200);
		expect((await tim("")).isi.catatan[0]).toMatchObject({
			status: "tutup",
			penutup: "Rani",
			hasil: "Digeser 10 cm",
		});
		expect((await ai(`/catatan/${isi.id}`, "POST", { status: "ai", hasil: "lagi" })).status).toBe(
			409,
		);
	});
	it("catatan lapangan disaring PA dulu sebelum bisa dikerjakan AI", async () => {
		const { isi, status } = await lpg("/catatan", "POST", {
			isi: "Kolom mentok pipa",
			penulis: "Pak Budi",
		});
		expect(status).toBe(201);
		expect((await ai(`/catatan/${isi.id}`, "POST", { status: "ai", hasil: "x" })).status).toBe(409);
		expect(
			(await lpg(`/catatan/${isi.id}`, "POST", { status: "tutup", nama: "Pak Budi" })).status,
		).toBe(403);
		await tim(`/catatan/${isi.id}`, "POST", { status: "baru", nama: "Rani" });
		expect(
			(
				await ai(`/catatan/${isi.id}`, "POST", {
					status: "ai",
					hasil: "Pipa dipindah, tambah Rp 1.500.000",
				})
			).status,
		).toBe(200);
		const x = (await lpg("")).isi;
		expect(x.catatan).toHaveLength(1);
		expect(x.catatan[0].hasil).toBe("Pipa dipindah, tambah (harga tidak ditampilkan)");
		expect(x.gambar).toBeUndefined();
	});
	it("link proyek lain tidak bisa baca atau tulis", async () => {
		expect((await lpg("", "GET", undefined, lapLain)).status).toBe(404);
		expect((await lpg("/catatan", "POST", { isi: "a", penulis: "b" }, lapLain)).status).toBe(404);
	});
	it("terbitan baru mengisi log; lapangan baru melihatnya sesudah disahkan orang", async () => {
		expect((await terbit("r-1000002", [kolom(30)], "Minta klien")).isi.perubahan).toBe(1);
		const u = (await tim("")).isi.perubahan[0];
		expect(u).toMatchObject({
			judul: "1 kolom digeser",
			alasan: "Minta klien",
			wajib: true,
			sah: false,
		});
		let x = (await lpg("")).isi;
		expect(x.perubahan).toEqual([]);
		expect(x.belum_sah).toBeUndefined();
		expect((await tim("")).isi).toMatchObject({ belum_sah: 1, sah: null });
		expect((await lpg(`/perubahan/${u.id}/baca`, "POST", { nama: "Pak Budi" })).isi.baru).toBe(
			false,
		);
		expect((await ai(`/perubahan/${u.id}`, "POST", { sah: true, nama: "AI" })).status).toBe(403);
		expect((await lpg(`/perubahan/${u.id}`, "POST", { sah: true, nama: "x" })).status).toBe(403);
		// perubahan model ikut versinya, dan versi cuma bisa disahkan orang
		expect((await tim(`/perubahan/${u.id}`, "POST", { sah: true, nama: "Rani" })).status).toBe(409);
		const sahkan = { sah: true, nama: "Rani" };
		expect((await ai("/rilis/r-1000002", "POST", sahkan)).status).toBe(403);
		expect((await lpg("/rilis/r-1000002", "POST", sahkan)).status).toBe(403);
		expect((await tim("/rilis/r-1000001", "POST", sahkan)).status).toBe(409); // sudah ada yang lebih baru
		expect((await tim("/rilis/r-1000009", "POST", sahkan)).status).toBe(404); // punya proyek lain
		expect((await tim("/rilis/r-1000002", "POST", sahkan)).status).toBe(200);
		await lpg(`/perubahan/${u.id}/baca`, "POST", { nama: "Pak Budi" });
		await lpg(`/perubahan/${u.id}/baca`, "POST", { nama: "Pak Budi" });
		x = (await lpg("")).isi;
		expect(x.perubahan[0].dibaca).toHaveLength(1);
		expect((await tim("")).isi).toMatchObject({ belum_sah: 0, sah: { pengesah: "Rani" } });
		expect((await tim("")).isi.perubahan[0].dibaca[0].nama).toBe("Pak Budi");
	});
	it("terbit ulang tanpa perubahan tidak menambah log", async () => {
		expect((await terbit("r-1000003", [kolom(30)])).isi.perubahan).toBe(0);
	});
	it("lapangan tetap di versi yang sah walau sudah beberapa kali terbit lagi", async () => {
		const elemen = async (link: string, k = {}) => {
			const r = await tanya(`${link}/data/rumah-bersama/elemen-rumah.json`, { headers: k });
			return {
				status: r.status,
				etag: r.headers.get("etag"),
				x: r.ok && ((await r.json()) as any)[0].b[0],
			};
		};
		for (const [r, x] of [
			["r-1000004", 40],
			["r-1000005", 50],
			["r-1000006", 60],
		] as const)
			await terbit(r, [kolom(x)]);
		const a = await elemen(lap);
		expect(a.x).toBe(30); // r-1000002 tidak ikut dibersihkan
		expect((await elemen(lap, { "if-none-match": a.etag })).status).toBe(304);
		let l = (await lpg("")).isi;
		expect(l.rilis).toBe("r-1000002");
		expect(l.perubahan.map((u: any) => u.rilis)).toEqual(["r-1000002", "r-1000001"]);
		expect((await tim("")).isi).toMatchObject({ rilis: "r-1000006", belum_sah: 3 });

		await tim("/rilis/r-1000006", "POST", { sah: true, nama: "Rani" });
		expect((await elemen(lap, { "if-none-match": a.etag })).x).toBe(60);
		expect((await lpg("")).isi.perubahan).toHaveLength(5);

		await tim("/rilis/r-1000006", "POST", { sah: false, nama: "Rani" });
		expect((await elemen(lap)).x).toBe(30);
		l = (await tim("")).isi;
		expect(l.belum_sah).toBe(3);
		expect(l.perubahan.filter((u: any) => u.sah)).toHaveLength(2);
	});
	it("foto: isi diperiksa, foto kantor tidak terbuka di lapangan", async () => {
		expect((await lpg("/foto", "POST", new TextEncoder().encode("<script>"))).status).toBe(415);
		const f = (await lpg("/foto", "POST", JPG)).isi.foto;
		expect((await lpg(`/foto/${f}`)).status).toBe(404); // belum dipasang ke catatan
		await lpg("/catatan", "POST", { isi: "ini fotonya", penulis: "Pak Budi", foto: f });
		expect((await lpg(`/foto/${f}`)).status).toBe(200);
		const k = (await tim("/foto", "POST", JPG)).isi.foto;
		await tim("/catatan", "POST", { isi: "kantor", penulis: "Rani", foto: k });
		expect((await tim(`/foto/${k}`)).status).toBe(200);
		expect((await lpg(`/foto/${k}`)).status).toBe(404);
		expect(
			(await tim("/catatan", "POST", { isi: "x", penulis: "Rani", foto: "../rahasia.jpg" })).status,
		).toBe(400);
	});
	it("gambar kartu: pilihan orang tidak ditimpa otomatis, dan bisa dikembalikan", async () => {
		const B = (n: number) => new Uint8Array([...JPG, n]);
		const baca = async () => {
			const r = await tanya(`${OS}/api/bersama/rumah-bersama/gambar`, { jwt: orang });
			return new Uint8Array(await r.arrayBuffer()).at(-1);
		};
		expect((await tim("/gambar")).status).toBe(404);
		await ai("/gambar?otomatis=1&rilis=r-1000003", "PUT", B(1));
		expect(await baca()).toBe(1);
		await tim("/gambar", "PUT", B(2));
		await ai("/gambar?otomatis=1&rilis=r-1000004", "PUT", B(3));
		expect(await baca()).toBe(2);
		await tim("/gambar", "DELETE");
		expect(await baca()).toBe(3);
		expect((await tim("")).isi.gambar).toEqual({
			pilihan: false,
			otomatis: true,
			rilis: "r-1000004",
		});
		expect((await lpg("/gambar", "POST", B(9))).status).toBe(403);
		const d = await (await tanya(`${OS}/data/proyek.json`, { jwt: orang })).json<any>();
		expect(d.proyek.find((p: any) => p.id === "rumah-bersama").foto).toMatch(
			/^api\/bersama\/rumah-bersama\/gambar/,
		);
	});
	it("permintaan dari halaman lain ditolak", async () => {
		const r = await tim(
			"/catatan",
			"POST",
			{ isi: "a", penulis: "b" },
			{ origin: "https://jahat.example" },
		);
		expect(r.status).toBe(403);
	});
	it("link ber-PIN: data bersama juga terkunci", async () => {
		const u = (
			await api(
				`${OS}/api/proyek/rb01/tautan`,
				"POST",
				{ peran: "lapangan", pin: "1234" },
				{ "cf-access-jwt-assertion": orang },
			)
		).isi.url;
		expect((await lpg("", "GET", undefined, u)).status).toBe(401);
		expect((await lpg("/catatan", "POST", { isi: "a", penulis: "b" }, u)).status).toBe(401);
	});
	it("angka uang ditutup, ukuran bangunan tidak", () => {
		expect(tutupHarga("naik Rp2,5 juta, balok 25/40 bentang 3,5 m")).toBe(
			"naik (harga tidak ditampilkan), balok 25/40 bentang 3,5 m",
		);
	});
});
