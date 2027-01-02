/*
 * Membandingkan daftar elemen dua rilis dan merangkumnya jadi baris log perubahan.
 * Kuncinya kode elemen, bukan nomor urut, karena nomor urut berganti tiap sync.
 */
export type Elemen = {
	k?: string | null;
	n?: string | null;
	t?: string | null;
	c?: string | null;
	b?: number[] | null;
};
type Jenis = "tambah" | "hapus" | "geser" | "ganti";
export type Ubah = {
	jenis: Jenis | "awal";
	tahap: number;
	judul: string;
	elemen: { k: string; n: string; dulu?: string; kini?: string }[];
	titik: number[] | null;
	wajib: boolean;
};

const STR = new Set(
	"pondasi sloof kolom ring latei tiang balok rangka plat dak tangga urugan bore".split(" "),
);
const MEP = new Set("plumbing listrik mep ac hydrant".split(" "));
const tahapDari = (c: string): number => (STR.has(c) ? 2 : MEP.has(c) ? 3 : 1);
const NAMA: Record<string, string> = {
	ring: "ring balok",
	rangka: "rangka atap",
	atap: "penutup atap",
	kusen: "kusen, pintu, atau jendela",
	keramik: "keramik dinding",
	plat: "pelat",
	dak: "pelat dak",
	plumbing: "pipa",
	listrik: "jalur atau titik listrik",
	luar: "elemen luar",
	lain: "elemen lain",
};
const KATA: Record<Jenis, string> = {
	tambah: "ditambah",
	hapus: "dihapus",
	geser: "digeser",
	ganti: "diganti",
};
const TOLERANSI = 0.5; // cm
const MAKS_RINCI = 60;

const angka = (v: number): string => String(Math.round(v * 10) / 10).replace(".", ",");
const ukuran = (b: number[]): number[] => [b[3] - b[0], b[4] - b[1], b[5] - b[2]];
const teksUkuran = (e: Elemen): string =>
	[e.t ?? "", e.b ? `${ukuran(e.b).map(angka).join(" × ")} cm` : ""].filter(Boolean).join(", ");
const sah = (e: Elemen): boolean => Array.isArray(e.b) && e.b.length === 6;
const jejak = (e: Elemen): string => `${e.c}|${e.t}|${(e.b ?? []).map(Math.round).join()}`;

/** kode ganda diberi nomor menurut letaknya, supaya tetap berpasangan */
const peta = (E: Elemen[]): Map<string, Elemen> => {
	const m = new Map<string, Elemen[]>();
	for (const e of E) if (e?.k) (m.get(e.k) ?? m.set(e.k, []).get(e.k)!).push(e);
	const h = new Map<string, Elemen>();
	for (const [k, L] of m) {
		if (L.length > 1) L.sort((a, b) => (jejak(a) < jejak(b) ? -1 : 1));
		L.forEach((e, i) => h.set(i ? `${k} (${i + 1})` : k, e));
	}
	return h;
};

export const beda = (dulu: Elemen[] | null, kini: Elemen[]): Ubah[] => {
	const B = peta(kini);
	if (!dulu)
		return [
			{
				jenis: "awal",
				tahap: 1,
				judul: `Model pertama masuk, ${B.size} elemen berkode`,
				elemen: [],
				titik: null,
				wajib: false,
			},
		];
	const A = peta(dulu);
	const hapus = [...A].filter(([k]) => !B.has(k));
	const tambah = [...B].filter(([k]) => !A.has(k));
	// kode diganti tapi bendanya sama persis: bukan perubahan desain
	const bekas = new Map<string, number>();
	for (const [, e] of hapus) bekas.set(jejak(e), (bekas.get(jejak(e)) ?? 0) + 1);
	const samaBaru = new Map<string, number>();
	const tambahAsli = tambah.filter(([, e]) => {
		const j = jejak(e);
		const n = bekas.get(j) ?? 0;
		if (!n) return true;
		bekas.set(j, n - 1);
		samaBaru.set(j, (samaBaru.get(j) ?? 0) + 1);
		return false;
	});
	const hapusAsli = hapus.filter(([, e]) => {
		const j = jejak(e);
		const n = samaBaru.get(j) ?? 0;
		if (!n) return true;
		samaBaru.set(j, n - 1);
		return false;
	});

	const grup = new Map<
		string,
		{ jenis: Jenis; c: string; isi: Ubah["elemen"]; e: Elemen; n: number }
	>();
	const masuk = (jenis: Jenis, k: string, e: Elemen, d?: string, i?: string): void => {
		const c = e.c ?? "lain";
		const g = `${tahapDari(c)}|${c}|${jenis}`;
		const x = grup.get(g) ?? { jenis, c, isi: [], e, n: 0 };
		x.n++;
		if (x.isi.length < MAKS_RINCI) x.isi.push({ k, n: e.n ?? k, dulu: d, kini: i });
		grup.set(g, x);
	};
	for (const [k, e] of hapusAsli) masuk("hapus", k, e, teksUkuran(e));
	for (const [k, e] of tambahAsli) masuk("tambah", k, e, undefined, teksUkuran(e));
	for (const [k, e] of B) {
		const a = A.get(k);
		if (!a) continue;
		const ada = sah(a) && sah(e);
		const beda3 = (x: number[], y: number[]): boolean =>
			x.some((v, i) => Math.abs(v - y[i]) > TOLERANSI);
		if ((a.t ?? "") !== (e.t ?? "") || (ada && beda3(ukuran(a.b!), ukuran(e.b!))))
			masuk("ganti", k, e, teksUkuran(a), teksUkuran(e));
		else if (ada && beda3(a.b!, e.b!)) {
			const d = [0, 1, 2].map((i) => (e.b![i] + e.b![i + 3] - a.b![i] - a.b![i + 3]) / 2);
			masuk("geser", k, e, undefined, `geser ${angka(Math.hypot(...d))} cm`);
		}
	}
	return [...grup.entries()]
		.sort(([a], [b]) => (a < b ? -1 : 1))
		.map(([, g]) => {
			const b = sah(g.e) ? g.e.b! : null;
			return {
				jenis: g.jenis,
				tahap: tahapDari(g.c),
				judul: `${g.n} ${NAMA[g.c] ?? g.c} ${KATA[g.jenis]}`,
				elemen: g.isi,
				titik: b ? [0, 1, 2].map((i) => Math.round((b[i] + b[i + 3]) / 2)) : null,
				// struktur dan MEP, atau apa pun yang bukan sekadar tambahan, bisa mengubah kerjaan yang sedang jalan
				wajib: tahapDari(g.c) > 1 || g.jenis !== "tambah",
			};
		});
};
