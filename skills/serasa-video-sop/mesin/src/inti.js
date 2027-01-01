// Inti: three.js + tambalan shader supaya cahaya langit dihitung lewat banyak contoh arah (bayangan & ambient beneran)
import * as THREE from 'three';
const C = THREE.ShaderChunk;
const ganti = (k, a, b) => { if (!C[k].includes(a)) throw new Error('Tambalan shader tidak cocok: ' + k + ' :: ' + a.slice(0, 60)); C[k] = C[k].replace(a, b); };
C.common += `
#ifndef SVS_ISI
#define SVS_ISI 0.16
#endif
float svsSpek = 1.0;
float svsLangit = 1.0;
`;
// lampu 0 = matahari, lampu 1 = satu contoh arah langit (hanya difus; kilapnya dari peta lingkungan)
ganti('lights_fragment_begin', 'directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;',
`{ float svsB = ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
		directLight.color *= svsB; svsSpek = 1.0;
		#if UNROLLED_LOOP_INDEX == 1
			svsSpek = 0.0; svsLangit = svsB;
		#endif
		#ifdef SVS_TEMBUS
			reflectedLight.directDiffuse += directLight.color * saturate( - dot( geometryNormal, directLight.direction ) ) * BRDF_Lambert( material.diffuseColor ) * SVS_TEMBUS;
		#endif
		}`);
ganti('lights_physical_pars_fragment', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation;', 'reflectedLight.directSpecular += irradiance * specularBRDF * material.multiScatteringCompensation * svsSpek;');
ganti('lights_physical_pars_fragment', 'clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material );', 'clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material ) * svsSpek;');
ganti('lights_fragment_maps', 'irradiance += getIBLIrradiance( geometryNormal );', 'irradiance += getIBLIrradiance( geometryNormal ) * SVS_ISI * mix( 0.35, 1.0, svsLangit );');
ganti('lights_fragment_maps', 'radiance += iblRadiance;', 'radiance += iblRadiance * mix( 0.22, 1.0, svsLangit );');
ganti('lights_fragment_maps', 'clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );', 'clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * mix( 0.35, 1.0, svsLangit );');
ganti('normal_fragment_maps', 'mapN.xy *= normalScale;', `mapN.xy *= normalScale;
	#ifdef SVS_DETAIL
		vec3 svsDn = texture2D( svsDetail, vNormalMapUv * svsDetailU.x ).xyz * 2.0 - 1.0; mapN.xy += svsDn.xy * svsDetailU.y; mapN = normalize( mapN );
	#endif`);

export { THREE };
export const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const jepit = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const campur = (a, b, t) => a + (b - a) * t;
export const halus = (t) => { t = jepit(t); return t * t * (3 - 2 * t); };
export const halus5 = (t) => { t = jepit(t); return t * t * t * (t * (t * 6 - 15) + 10); };
export const rentang = (t, a, b) => jepit((t - a) / (b - a));
export const keluar = (t, p = 3) => 1 - Math.pow(1 - jepit(t), p);
export const pegas = (t, f = 2.2, r = 5) => (t <= 0 ? 0 : 1 - Math.exp(-r * t) * Math.cos(f * Math.PI * 2 * t * 0.5));
export function acak(s) { let a = s >>> 0; return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
// derau 1D mulus untuk gerak kecil yang hidup
export function goyang(t, s = 0) { const h = (n) => { const x = Math.sin(n * 127.1 + s * 311.7) * 43758.5453; return (x - Math.floor(x)) * 2 - 1; }; const i = Math.floor(t), f = t - i; return campur(h(i), h(i + 1), halus5(f)); }
/** nilai antar kunci: [[waktu, nilai|array, ease?], ...] */
export function kunci(t, K) {
  if (t <= K[0][0]) return K[0][1]; const n = K.length; if (t >= K[n - 1][0]) return K[n - 1][1];
  let i = 0; while (t > K[i + 1][0]) i++; const u = (K[i + 1][2] || halus)((t - K[i][0]) / (K[i + 1][0] - K[i][0])), a = K[i][1], b = K[i + 1][1];
  return Array.isArray(a) ? a.map((x, k) => campur(x, b[k], u)) : campur(a, b, u);
}
