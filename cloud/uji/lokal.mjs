/*
 * Serasa OS lengkap di komputer sendiri, tanpa menyentuh situs, database, atau berkas yang asli.
 *   node cloud/uji/lokal.mjs            os di http://127.0.0.1:7001, link klien dan lapangan di http://127.0.0.1:7002
 *   node cloud/uji/lokal.mjs --simpan <folder>   data uji disimpan di folder itu, bukan di memori
 * Worker, migrasi, dan halamannya sama persis dengan yang dipasang. Yang ditiru cuma login Cloudflare Access.
 * Token terbit uji ditulis ke <folder sementara>/SerasaRAB/cloud.json, dan jalannya dicetak waktu mulai.
 */
import { createHash, generateKeyPairSync, randomBytes, sign } from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import { convertV4MiniflareOptions, Miniflare, Response } from "miniflare";

const AKAR = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const i = process.argv.indexOf("--simpan");
const SIMPAN = i > 0 ? path.resolve(process.argv[i + 1]) : null;
const [P_OS, P_KLIEN] = [7001, 7002];

const kunci = generateKeyPairSync("rsa", { modulusLength: 2048 });
const jwk = { ...kunci.publicKey.export({ format: "jwk" }), kid: "lokal", alg: "RS256" };
const b64 = (x) => Buffer.from(typeof x === "string" ? x : JSON.stringify(x)).toString("base64url");
const jwt = () => {
	const t = `${b64({ alg: "RS256", kid: "lokal" })}.${b64({
		iss: "https://lokal.cloudflareaccess.com",
		aud: ["lokal"],
		email: "tim@lokal",
		exp: Math.floor(Date.now() / 1000) + 600,
	})}`;
	return `${t}.${sign("RSA-SHA256", Buffer.from(t), kunci.privateKey).toString("base64url")}`;
};

const { outputFiles } = await build({
	entryPoints: [path.join(AKAR, "src/index.ts")],
	bundle: true,
	format: "esm",
	write: false,
});
const TIPE = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8" };
const mf = new Miniflare(
	convertV4MiniflareOptions({
		modules: true,
		script: outputFiles[0].text,
		compatibilityDate: "2026-12-01",
		d1Databases: { DB: "lokal" },
		r2Buckets: { BERKAS: "lokal" },
		...(SIMPAN ? { d1Persist: `${SIMPAN}/d1`, r2Persist: `${SIMPAN}/r2` } : {}),
		bindings: {
			HOST_OS: "os.serasa.cloud",
			HOST_KLIEN: "klien.serasa.cloud",
			ACCESS_TIM: "lokal",
			ACCESS_AUD: "lokal",
		},
		serviceBindings: {
			ASSETS: async (r) => {
				const n = new URL(r.url).pathname.replace(/\/$/, "/index.html");
				const f = path.join(AKAR, "public", path.normalize(n));
				if (!fs.existsSync(f)) return new Response("tidak ada", { status: 404 });
				return new Response(fs.readFileSync(f), {
					headers: { "content-type": TIPE[path.extname(f)] ?? "application/octet-stream" },
				});
			},
		},
		outboundService: () => Response.json({ keys: [jwk] }),
	}),
);

const db = await mf.getD1Database("DB");
const ada = await db.prepare("SELECT name FROM sqlite_master WHERE name = 'proyek'").first();
if (!ada)
	for (const f of fs.readdirSync(path.join(AKAR, "migrations")).sort())
		for (const q of fs
			.readFileSync(path.join(AKAR, "migrations", f), "utf8")
			.replace(/--[^\n]*/g, "")
			.split(";")
			.map((x) => x.trim())
			.filter(Boolean))
			await db.prepare(q).run();

const token = randomBytes(24).toString("hex");
await db
	.prepare("INSERT INTO token (id, nama, hash) VALUES (?, 'lokal', ?)")
	.bind(randomBytes(6).toString("hex"), createHash("sha256").update(token).digest("hex"))
	.run();
const rumah = fs.mkdtempSync(path.join(os.tmpdir(), "serasa-lokal-"));
for (const d of ["SerasaRAB", "Library/Application Support/SerasaRAB"]) {
	fs.mkdirSync(path.join(rumah, d), { recursive: true });
	fs.writeFileSync(
		path.join(rumah, d, "cloud.json"),
		JSON.stringify({
			url: `http://127.0.0.1:${P_OS}`,
			terbit: `http://127.0.0.1:${P_KLIEN}/_terbit`,
			token,
		}),
		{ mode: 0o600 },
	);
}

const pintu = (port, host) =>
	http
		.createServer(async (q, r) => {
			const isi = [];
			for await (const x of q) isi.push(x);
			const h = { ...q.headers };
			delete h.host;
			delete h.connection;
			if (h.origin === `http://127.0.0.1:${port}`) h.origin = `https://${host}`;
			if (port === P_OS) h["cf-access-jwt-assertion"] = jwt();
			const j = await mf.dispatchFetch(`https://${host}${q.url}`, {
				method: q.method,
				headers: h,
				redirect: "manual",
				body: ["GET", "HEAD"].includes(q.method) ? undefined : Buffer.concat(isi),
			});
			const k = Object.fromEntries(j.headers);
			if (k.location) k.location = k.location.replace(`https://${host}`, "");
			delete k["content-encoding"];
			delete k["content-length"];
			r.writeHead(j.status, k);
			r.end(Buffer.from(await j.arrayBuffer()));
		})
		.listen(port, "127.0.0.1");
pintu(P_OS, "os.serasa.cloud");
pintu(P_KLIEN, "klien.serasa.cloud");
console.log(`tim       http://127.0.0.1:${P_OS}/`);
console.log(`link      http://127.0.0.1:${P_KLIEN}/<alamat link>`);
console.log(`terbit    HOME=${rumah} python3 serasa-core/scripts/terbit.py <folder _serasa>`);
