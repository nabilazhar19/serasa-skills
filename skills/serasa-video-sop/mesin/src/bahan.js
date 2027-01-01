// Bahan PBR: warna + normal + (AO/kasar/logam) dari foto, ditambah variasi noda & debu supaya tidak kelihatan berulang
import { THREE } from './inti.js';
import { tekstur, rerata } from './aset.js';
const patok = async (k, warna, asli = 0) => { const r = await rerata(k), w = new THREE.Color(warna), l = r[0] * 0.3 + r[1] * 0.59 + r[2] * 0.11; return new THREE.Color(w.r / (r[0] * (1 - asli) + l * asli), w.g / (r[1] * (1 - asli) + l * asli), w.b / (r[2] * (1 - asli) + l * asli)); };
const NOISE = `
varying vec3 vSvP; varying vec3 vSvN;
float svH(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float svN(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(svH(i),svH(i+vec3(1,0,0)),f.x),mix(svH(i+vec3(0,1,0)),svH(i+vec3(1,1,0)),f.x),f.y),mix(mix(svH(i+vec3(0,0,1)),svH(i+vec3(1,0,1)),f.x),mix(svH(i+vec3(0,1,1)),svH(i+vec3(1,1,1)),f.x),f.y),f.z); }
float svF(vec3 p){ return svN(p)*.5+svN(p*2.03+7.1)*.27+svN(p*4.1+3.7)*.15+svN(p*8.3+1.9)*.08; }
`;
/** x = simpangan puncak (m), y = tinggi bersih kolom, z = radius yang ikut goyang, w = panas di ujung (0..1) */
export const gempa = { value: new THREE.Vector4(0, 3, 0.45, 0) };
const GOYANG = 'uniform vec4 uGp; float svGy(vec3 w){ float u=clamp(w.y/max(uGp.y,.01),0.,1.); return uGp.x*u*u*(3.-2.*u)*step(length(w.xz),uGp.z); }\n';
/** bahan bayangan yang ikut melentur */
export const bayangGoyang = (() => { let m; return () => { if (m) return m; m = new THREE.MeshDepthMaterial(); m.onBeforeCompile = (s) => { s.uniforms.uGp = gempa; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + GOYANG).replace('#include <project_vertex>', `#include <project_vertex>\n{ vec4 gW=vec4(transformed,1.);\n#ifdef USE_INSTANCING\n gW=instanceMatrix*gW;\n#endif\n gW=modelMatrix*gW; gW.x+=svGy(gW.xyz); gl_Position=projectionMatrix*viewMatrix*gW; }`); }; m.customProgramCacheKey = () => 'goyang'; return m; }; })();
/** sisipkan potongan GLSL ke bahan standar. lokal=true: noda menempel di benda yang bergerak */
export function sisip(m, { lokal = false, uniform = {}, kepala = '', warna = '', kasar = '', logam = '', normal = '', akhir = '', vertKepala = '', vert = '' } = {}) {
  const kunci = [lokal, kepala, warna, kasar, logam, normal, akhir, vertKepala, vert].join('|'); m.customProgramCacheKey = () => kunci;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniform); if (!lokal) s.uniforms.uGp = gempa; m.userData.u = s.uniforms; const deklarasi = Object.entries(uniform).map(([k, v]) => { const x = v.value; return `uniform ${x?.isTexture ? 'sampler2D' : x?.isColor || x?.isVector3 ? 'vec3' : x?.isVector4 ? 'vec4' : x?.isVector2 ? 'vec2' : 'float'} ${k};`; }).join('\n');
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSvP; varying vec3 vSvN;\n' + (lokal ? '' : GOYANG) + vertKepala).replace('#include <project_vertex>', `#include <project_vertex>
      ${lokal ? 'vSvP = position; vSvN = normal;' : `vec4 svW = vec4( position, 1.0 ); vec3 svNr = normal;
      #ifdef USE_INSTANCING
        svW = instanceMatrix * svW; svNr = mat3( instanceMatrix ) * svNr;
      #endif
      vSvP = ( modelMatrix * svW ).xyz; vSvN = normalize( mat3( modelMatrix ) * svNr );
      { float gX=svGy(vSvP); if(gX!=0.){ mvPosition=viewMatrix*vec4(vSvP+vec3(gX,0.,0.),1.); gl_Position=projectionMatrix*mvPosition; } }`}
      ${vert}`).replace('#include <worldpos_vertex>', lokal ? '#include <worldpos_vertex>' : `#include <worldpos_vertex>
#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
      worldPosition.x += svGy(vSvP);
#endif`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\n' + NOISE + (lokal ? '' : 'uniform vec4 uGp;\n') + deklarasi + '\n' + kepala)
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + warna).replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + kasar).replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + logam).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + normal).replace('#include <opaque_fragment>', akhir + '\n#include <opaque_fragment>');
  };
  return m;
}
const debuGLSL = `float svNaik = smoothstep(.25,.95,normalize(vSvN).y); float svDb = uDebu.w*svNaik*smoothstep(.30,.72,svF(vSvP*5.3)); diffuseColor.rgb=mix(diffuseColor.rgb,uDebu.rgb,svDb);`;
/** bahan permukaan bangunan dari satu set tekstur. ukuran = lebar tekstur dalam meter */
export async function permukaan(id, { ukuran = 2, warna = '#ffffff', normal = 1, kasar = 1, logam = null, variasi = 0.16, skala = 0.55, debu = 0.25, warnaDebu = '#b9a78c', noda = 0, warnaNoda = '#4a4036', env = 1, sisi = THREE.FrontSide, tanpaAo = false, kontras = 1 } = {}) {
  const u = [1 / ukuran, 1 / ukuran], pt = await patok(id + '_w', warna), tj = new THREE.Color(warna), [d, n, a] = await Promise.all([tekstur(id + '_w', { warna: true, ulang: u }), tekstur(id + '_n', { ulang: u }), tekstur(id + '_a', { ulang: u })]);
  const m = new THREE.MeshPhysicalMaterial({ map: d, normalMap: n, roughnessMap: a, aoMap: tanpaAo ? null : a, color: pt, roughness: kasar, metalness: logam ?? 0, metalnessMap: logam ? a : null, envMapIntensity: env, side: sisi }); m.normalScale.set(normal, normal); m.diffuseRoughness = 0.6; m.aoMapIntensity = 0.8;
  return sisip(m, { uniform: { uKon: { value: new THREE.Vector4(tj.r, tj.g, tj.b, kontras) }, uVar: { value: new THREE.Vector2(variasi, skala) }, uDebu: { value: new THREE.Vector4(...new THREE.Color(warnaDebu).toArray(), debu) }, uNoda: { value: new THREE.Vector4(...new THREE.Color(warnaNoda).toArray(), noda) } },
    warna: `diffuseColor.rgb=max(uKon.rgb*.12,uKon.rgb+(diffuseColor.rgb-uKon.rgb)*uKon.w); float svA=svF(vSvP*uVar.y); diffuseColor.rgb*=mix(1.-uVar.x,1.+uVar.x,svA*1.6-.3); float svNd=uNoda.w*smoothstep(.52,.80,svF(vSvP*uVar.y*3.1+11.)); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*uNoda.rgb*2.4,svNd); ${debuGLSL}`, kasar: 'roughnessFactor=clamp(mix(roughnessFactor,.97,svDb)*mix(.86,1.1,svA)-svNd*.12,.05,1.);' });
}
/** besi tulangan: kerak hitam kebiruan + karat, sirip lebih mengilap karena tergesek */
export async function besiTulangan({ sorot = null, karat = 0.5, warna = '#4c5157', warnaKarat = '#80563a', kasar = 0.52, terang = 1 } = {}) {
  const [d, n] = await Promise.all([tekstur('karat_w', { warna: true }), tekstur('karat_n')]); const m = new THREE.MeshPhysicalMaterial({ color: warna, metalness: 0.75, roughness: kasar }); m.diffuseRoughness = 0.5; const sr = sorot ? { uSr: { value: new THREE.Vector4(sorot.dari, sorot.sampai, sorot.kuat ?? 0, 0) }, uSw: { value: new THREE.Color(sorot.warna) } } : {}; m.userData.sr = sr;
  return sisip(m, { uniform: { uK: { value: karat }, uKw: { value: new THREE.Color(warnaKarat) }, uT: { value: terang }, uTd: { value: d }, uTn: { value: n }, ...sr }, vertKepala: 'attribute float sirip; varying float vS;', vert: 'vS = sirip;',
    kepala: 'varying float vS; float svKr; float svPn;', warna: `vec3 kt=texture2D(uTd,vSvP.xy*5.+vSvP.zz*3.1).rgb; float kf=svF(vSvP*vec3(21.,17.,19.)); float kg=svF(vSvP*3.1+4.); svKr=smoothstep(.95-uK*1.05,1.25-uK*1.05,kf*.62+kg*.62+(1.-vS)*.10); vec3 kw=kt*uKw*2.6; diffuseColor.rgb=mix(diffuseColor.rgb*mix(.80,1.35,vS*vS),kw*mix(.75,1.15,kf),svKr)*uT;` + (sorot ? `float svSr=uSr.z*smoothstep(uSr.x-.004,uSr.x+.004,vSvP.y)*(1.-smoothstep(uSr.y-.004,uSr.y+.004,vSvP.y)); { float lm=dot(diffuseColor.rgb,vec3(.33)); diffuseColor.rgb=mix(diffuseColor.rgb,uSw*mix(.62,1.18,clamp(lm*5.+.25*vS,0.,1.)),svSr*.92); }` : '') + ' { float hu=clamp(vSvP.y/uGp.y,0.,1.); svPn=uGp.w*smoothstep(.30,1.,abs(1.-2.*hu))*step(length(vSvP.xz),uGp.z)*step(vSvP.y,uGp.y+.02); diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.55,.03,.01),vec3(1.,.16,.02),svPn),clamp(svPn*1.5,0.,.94)); }',
    kasar: 'roughnessFactor=mix(roughnessFactor*mix(1.15,.72,vS),.88,svKr)+kf*.08;', logam: 'metalnessFactor=mix(metalnessFactor,.08,svKr);' + (sorot ? 'metalnessFactor=mix(metalnessFactor,.0,svSr);' : '') + 'metalnessFactor*=1.-min(1.,svPn*1.4);', akhir: (sorot ? 'outgoingLight += uSw*svSr*.16;' : '') + 'outgoingLight += mix(vec3(.75,.03,.0),vec3(1.5,.34,.05),svPn*svPn)*svPn*1.15;', normal: 'normal=normalize(normal+(texture2D(uTn,vSvP.xy*7.+vSvP.zz*4.).xyz*2.-1.)*mix(.05,.20,svKr));' });
}
/** kain: lipatan besar dari normal map baju, anyaman halus dari detail */
export async function kain({ id, warna = '#7a8797', asli = 1, normal = 1.1, anyam = [60, 0.35], kasar = 0.92, bulu = 0.25, kotor = 0.35, warnaKotor = '#8c7355', jenuh = 1, putar = 0 } = {}) {
  const [d, n, a, w] = await Promise.all([tekstur(id + '_w', { warna: true, gltf: true }), tekstur(id + '_n', { gltf: true }), tekstur(id + '_o', { gltf: true }), tekstur('anyam_n')]);
  const m = new THREE.MeshPhysicalMaterial({ map: d, normalMap: n, aoMap: a, color: await patok(id + '_w', warna, asli), roughness: kasar, sheen: bulu, sheenRoughness: 0.6, sheenColor: new THREE.Color('#ffffff').multiplyScalar(0.35), side: THREE.DoubleSide }); m.normalScale.set(normal, -normal); m.normalScale.y = normal; m.defines.SVS_DETAIL = 1; m.diffuseRoughness = 0.8; m.aoMapIntensity = 0.9;
  return sisip(m, { lokal: true, uniform: { svsDetail: { value: w }, svsDetailU: { value: new THREE.Vector2(...anyam) }, uKt: { value: new THREE.Vector4(...new THREE.Color(warnaKotor).toArray(), kotor) }, uJn: { value: new THREE.Vector2(jenuh, putar) } },
    warna: `float lm=dot(diffuseColor.rgb,vec3(.3,.59,.11)); diffuseColor.rgb=mix(vec3(lm),diffuseColor.rgb,uJn.x); float kn=svF(vSvP*7.)*.7+svF(vSvP*23.)*.35; float kb=smoothstep(1.15,.30,vSvP.y); float kk=uKt.w*smoothstep(.42,.75,kn+kb*.22); diffuseColor.rgb=mix(diffuseColor.rgb,uKt.rgb*mix(.7,1.,kn),kk*.75);`, kasar: 'roughnessFactor=mix(roughnessFactor,1.,kk*.6);' });
}
export async function kainPolos({ warna = '#ff5a12', anyam = 90, dalam = 0.5, kasar = 0.85, bulu = 0.3, kotor = 0.25, pijar = 0 } = {}) {
  const w = await tekstur('anyam_n', { ulang: [anyam, anyam] }); const m = new THREE.MeshPhysicalMaterial({ color: warna, roughness: kasar, normalMap: w, sheen: bulu, sheenRoughness: 0.5, sheenColor: new THREE.Color(warna).lerp(new THREE.Color('#fff'), 0.4), side: THREE.DoubleSide, emissive: warna, emissiveIntensity: pijar }); m.normalScale.set(dalam, dalam); m.diffuseRoughness = 0.7;
  return sisip(m, { lokal: true, uniform: { uKt: { value: kotor } }, warna: 'float kn=svF(vSvP*9.)*.7+svF(vSvP*31.)*.35; float kk=uKt*smoothstep(.45,.80,kn); diffuseColor.rgb*=mix(1.,.52,kk); diffuseColor.rgb*=mix(.93,1.05,svN(vSvP*70.));', kasar: 'roughnessFactor=mix(roughnessFactor,1.,kk);' });
}
/** pita pantul: abu perak berpola heksagon, memantul balik ke arah cahaya */
export function pitaPantul() { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), I = g.createImageData(128, 128); for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const s = 128 / 4, r = Math.floor(y / (s * 0.866)), ox = r % 2 ? s / 2 : 0, cx = (((x + ox) % s) + s) % s - s / 2, cy = (y % (s * 0.866)) - s * 0.433, d = Math.hypot(cx, cy) / (s / 2), k = (y * 128 + x) * 4, e = d > 0.88 ? 0.9 : d; I.data[k] = 128 + (cx / (s / 2)) * 60 * e; I.data[k + 1] = 128 - (cy / (s / 2)) * 60 * e; I.data[k + 2] = 235; I.data[k + 3] = 255; } g.putImageData(I, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(62, 62); t.anisotropy = 16;
  const m = new THREE.MeshPhysicalMaterial({ color: '#c9ccd0', roughness: 0.38, metalness: 0.45, normalMap: t, retroreflectivity: 0.55, clearcoat: 0.25, clearcoatRoughness: 0.3, side: THREE.DoubleSide }); m.normalScale.set(0.55, 0.55); return sisip(m, { lokal: true, warna: 'float kn=svF(vSvP*11.); diffuseColor.rgb*=mix(1.02,.72,smoothstep(.42,.80,kn));', kasar: 'roughnessFactor+=kn*.12;' }); }
/** plastik keras (helm): lapisan bening, goresan halus, debu di atas */
export function plastik({ warna = '#f2b100', kasar = 0.36, bening = 0.75, debu = 0.35, gores = 0.35 } = {}) { const m = new THREE.MeshPhysicalMaterial({ color: warna, roughness: kasar, clearcoat: bening, clearcoatRoughness: 0.16, ior: 1.5, side: THREE.DoubleSide }); return sisip(m, { lokal: true, uniform: { uD: { value: debu }, uG: { value: gores } }, warna: 'float kn=svF(vSvP*14.); float gs=smoothstep(.80,.92,svN(vec3(vSvP.x*260.,vSvP.y*30.,vSvP.z*140.))*.6+svN(vSvP*vec3(40.,420.,60.))*.45)*uG; float dp=uD*smoothstep(.40,.78,kn)*(.35+.65*smoothstep(.1,.9,normalize(vSvN).y)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.56,.47),dp*.55); diffuseColor.rgb*=1.-gs*.18;', kasar: 'roughnessFactor=mix(roughnessFactor,.85,dp)+gs*.25;', akhir: '' }); }
export function polos({ warna = '#888', kasar = 0.6, logam = 0, bening = 0, lokal = true, kotor = 0.15, sisi = THREE.DoubleSide } = {}) { const m = new THREE.MeshPhysicalMaterial({ color: warna, roughness: kasar, metalness: logam, clearcoat: bening, side: sisi }); return sisip(m, { lokal, uniform: { uKt: { value: kotor } }, warna: 'float kn=svF(vSvP*(12.)); diffuseColor.rgb*=1.-uKt*smoothstep(.35,.8,kn);', kasar: 'roughnessFactor=clamp(roughnessFactor+(kn-.5)*.2,.04,1.);' }); }
/** kulit: warna sawo matang, pori halus, semburat tembus cahaya di batas bayangan */
export async function kulit({ id = 'kulit_asep', warna = '#9c6a4b', kasar = 0.46 } = {}) {
  const [d, n] = await Promise.all([tekstur(id + '_w', { warna: true, gltf: true }), tekstur('kulit_n', {})]); const m = new THREE.MeshPhysicalMaterial({ map: d, color: await patok(id + '_w', warna, 0.35), roughness: kasar, normalMap: n, sheen: 0.25, sheenRoughness: 0.45, sheenColor: new THREE.Color('#ffb898').multiplyScalar(0.18), clearcoat: 0.12, clearcoatRoughness: 0.38 }); n.repeat.set(26, 26); m.normalScale.set(0.22, 0.22);
  return sisip(m, { lokal: true, warna: 'float kn=svF(vSvP*38.); diffuseColor.rgb*=mix(.90,1.08,kn); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.08,.92,.87),smoothstep(.45,.75,svF(vSvP*15.+3.))*.5);', kasar: 'roughnessFactor=clamp(roughnessFactor+(kn-.5)*.22,.2,1.);', akhir: 'outgoingLight += diffuseColor.rgb*vec3(.40,.12,.06)*(1.-saturate(dot(outgoingLight,vec3(.4))))*.07;' });
}
/** bahan bertopeng alfa yang ambangnya diacak per contoh cahaya oleh perender */
export const alfaHalus = new Set();
export async function bertopeng(id, { warna = '#ffffff', kasar = 0.6, potong = 0.35 } = {}) { const d = await tekstur(id, { warna: true, gltf: true }); const m = new THREE.MeshPhysicalMaterial({ map: d, color: warna, roughness: kasar, alphaTest: potong, side: THREE.DoubleSide }); alfaHalus.add(m); return m; }
/** pakai tekstur bawaan sebuah model (boots, tang, meteran) */
export async function model(id, { warna = '#ffffff', kasar = 1, normal = 1, ubah = null, bening = 0 } = {}) { const [d, n, a] = await Promise.all([tekstur(id + '_w', { warna: true, gltf: true }), tekstur(id + '_n', { gltf: true }), tekstur(id + '_a', { gltf: true })]); const m = new THREE.MeshPhysicalMaterial({ map: d, normalMap: n, roughnessMap: a, metalnessMap: a, aoMap: a, color: warna, roughness: kasar, metalness: 1, clearcoat: bening, clearcoatRoughness: 0.25 }); m.normalScale.set(normal, normal); return ubah ? sisip(m, { lokal: true, ...ubah }) : m; }
