import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

/*
 * Serasa OS di serasa.cloud. Satu Worker, dua alamat:
 * - os.serasa.cloud    : tim kantor. Dijaga Cloudflare Access (login kode ke email).
 * - klien.serasa.cloud : link rahasia per proyek untuk klien. Isinya analisis lingkungan saja.
 * Data proyek tidak pernah ditaruh di aset statis; semuanya lewat R2 dan diperiksa Worker dulu.
 */
export default defineConfig({
	accountId: "de96c553c5d481e0c490a912f9316662",
	worker: {
		name: "serasa-os",
		compatibilityDate: "2026-12-08",
		entrypoint,
		domains: ["os.serasa.cloud", "klien.serasa.cloud"],
		assets: { runWorkerFirst: true, notFoundHandling: "none" },
		observability: { enabled: true },
		env: {
			DB: bindings.d1({ name: "serasa-os", id: "2386b8dd-6420-41a2-a6bc-cfc162876678" }),
			BERKAS: bindings.r2({ name: "serasa-os-berkas" }),
			ASSETS: bindings.assets(),
			HOST_OS: bindings.text("os.serasa.cloud"),
			HOST_KLIEN: bindings.text("klien.serasa.cloud"),
			// Nama tim Zero Trust (bagian depan <tim>.cloudflareaccess.com).
			ACCESS_TIM: bindings.text("nabilazhar"),
			// "Application Audience (AUD) Tag" aplikasi Access "Serasa OS" (os.serasa.cloud, dibuat 18 Des 2026).
			// Kalau aplikasi Access dibuat ulang, AUD berubah: ganti di sini lalu deploy ulang.
			// Token yang AUD-nya tidak cocok selalu ditolak.
			ACCESS_AUD: bindings.text("80135f7f18ab43277f80579652ba7742806b33eb6f0615b4f2eb5c27a7594229"),
		},
	},
});
