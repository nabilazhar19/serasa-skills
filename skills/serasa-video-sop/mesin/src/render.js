// Perender akumulasi: satu frame = rata-rata puluhan gambar dengan matahari, arah langit, lensa, dan waktu yang digeser sedikit
import { THREE, V3 } from './inti.js';
import { alfaHalus } from './bahan.js';
const vs = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
const hal = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
// iradiansi rata-rata langit di bidang datar
const cs0 = (c) => { const e = [0, 0, 0]; for (const s of c) for (let k = 0; k < 3; k++) e[k] += (s[3 + k] * Math.max(0, s[1])) / c.length; return e; };
export class Perender {
  constructor(kanvas, w = 1080, h = 1920) {
    const r = (this.r = new THREE.WebGLRenderer({ canvas: kanvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true }));
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.shadowMap.autoUpdate = false; r.setPixelRatio(1); r.autoClear = false; r.info.autoReset = false;
    this.qs = new THREE.Scene(); this.qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.qs.add(this.q);
    const S = (u, fs, x = {}) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: vs, fragmentShader: fs, depthTest: false, depthWrite: false, ...x });
    this.mTambah = S({ a: { value: null }, z: { value: null }, k: { value: 1 }, dof: { value: new THREE.Vector4() }, dk: { value: new THREE.Vector2(0.05, 1000) }, px: { value: new THREE.Vector2(1 / w, 1 / h) }, rt: { value: 0 } }, `
      uniform sampler2D a,z; uniform float k,rt; uniform vec4 dof; uniform vec2 dk,px; varying vec2 vUv;
      vec3 am(vec2 u){ return min(max(texture2D(a,u).rgb,vec3(0.)),vec3(24.)); }
      float cc(vec2 u){ float d=texture2D(z,u).r, n=d*2.-1., l=2.*dk.x*dk.y/(dk.y+dk.x-n*(dk.y-dk.x)); return min(abs(dof.y-1./l)*dof.x,dof.z); }
      void main(){ vec3 c=am(vUv); if(dof.x>0.){ float r=cc(vUv); if(r>.45){ vec3 s=c; float w=1.; for(int i=0;i<14;i++){ float f=sqrt((float(i)+.6)/14.),t=float(i)*2.39996+rt; vec2 o=vec2(cos(t),sin(t))*f*r; vec2 u=vUv+o*px; float q=smoothstep(f*r*.55,f*r*.95,cc(u)+.35); s+=am(u)*q; w+=q; } c=s/w; } } gl_FragColor=vec4(c*k,k); }`, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation });
    this.mTerang = S({ a: { value: null }, n: { value: 1 } }, 'uniform sampler2D a; varying vec2 vUv; void main(){ vec4 t=texture2D(a,vUv); vec3 c=t.rgb/max(t.a,1e-5); float l=max(c.r,max(c.g,c.b)); gl_FragColor=vec4(c*smoothstep(1.1,3.2,l),1.); }');
    this.mKabur = S({ a: { value: null }, d: { value: new THREE.Vector2() } }, 'uniform sampler2D a; uniform vec2 d; varying vec2 vUv; void main(){ vec3 c=vec3(0.); float w=0.; for(int i=-8;i<=8;i++){ float g=exp(-float(i*i)/22.); c+=texture2D(a,vUv+d*float(i)).rgb*g; w+=g; } gl_FragColor=vec4(c/w,1.); }');
    this.mAkhir = S({ a: { value: null }, b1: { value: null }, b2: { value: null }, eks: { value: 1 }, px: { value: new THREE.Vector2(1 / w, 1 / h) }, grain: { value: 0.012 }, benih: { value: 0 }, kontras: { value: 1.06 }, jenuh: { value: 1.12 }, hangat: { value: 0.0 }, vin: { value: 0.22 }, tajam: { value: 0.35 }, mekar: { value: 0.05 } }, `
      uniform sampler2D a,b1,b2; uniform float eks,grain,benih,kontras,jenuh,hangat,vin,tajam,mekar; uniform vec2 px; varying vec2 vUv;
      vec3 ambil(vec2 u){ vec4 t=texture2D(a,u); return t.rgb/max(t.a,1e-5); }
      // kurva nada: kaki lembut supaya bayangan tetap terbaca, pundak halus supaya langit & rompi tidak gosong
      float gt(float x){ const float P=1.,A=1.,m=.20,l=.38,cc=1.18; float l0=(P-m)*l/A,S0=m+l0,S1=m+A*l0,C2=A*P/(P-S1); float w0=1.-smoothstep(0.,m,x),w2=step(m+l0,x),w1=1.-w0-w2; return m*pow(max(x,0.)/m,cc)*w0+(m+A*(x-m))*w1+(P-(P-S1)*exp(-C2*(x-S0)/P))*w2; }
      vec3 nada(vec3 v){ vec3 p=vec3(gt(v.r),gt(v.g),gt(v.b)); float k=max(v.r,max(v.g,v.b)); vec3 q=v*(gt(k)/max(k,1e-5)); q=mix(q,vec3(max(q.r,max(q.g,q.b))),smoothstep(.75,3.5,k)*.55); return clamp(mix(p,q,.45),0.,1.); }
      float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+benih)*43758.5453); }
      void main(){ vec3 c=ambil(vUv); vec3 k=(ambil(vUv+vec2(px.x,0.))+ambil(vUv-vec2(px.x,0.))+ambil(vUv+vec2(0.,px.y))+ambil(vUv-vec2(0.,px.y)))*.25; c=max(c+(c-k)*tajam*clamp(1.2-length(c-k)*1.5,0.,1.),0.);
        c+=(texture2D(b1,vUv).rgb*.6+texture2D(b2,vUv).rgb)*mekar; c*=eks; c*=vec3(1.+hangat,1.,1.-hangat);
        vec2 d=(vUv-.5)*vec2(1.,1.1); c*=1.-vin*smoothstep(.12,.62,dot(d,d)*1.6);
        c=nada(c); float l=dot(c,vec3(.2126,.7152,.0722)); c=clamp(mix(vec3(l),c,jenuh),0.,1.); c=clamp(pow(c/.22,vec3(kontras))*.22,0.,1.)*step(c,vec3(.22))+clamp(1.-pow((1.-c)/.78,vec3(1./mix(1.,kontras,.35)))*.78,0.,1.)*(1.-step(c,vec3(.22)));
        c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c)); c+=(h(gl_FragCoord.xy)-.5)*grain; gl_FragColor=vec4(c,1.); }`);
    this.mt = new THREE.DirectionalLight(0xffffff, 1); this.lg = new THREE.DirectionalLight(0xffffff, 1);
    for (const l of [this.mt, this.lg]) { l.castShadow = true; l.shadow.mapSize.set(4096, 4096); }
    this.lg.shadow.mapSize.set(2048, 2048); this.ukuran(w, h);
  }
  ukuran(w, h) {
    if (this.w === w && this.h === h) return; this.w = w; this.h = h; this.r.setSize(w, h, false); [this.s, this.ak, this.b1, this.b1b, this.b2, this.b2b].forEach((t) => t && t.dispose());
    const o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }; this.s?.depthTexture?.dispose(); this.s = new THREE.WebGLRenderTarget(w, h, { ...o, depthBuffer: true, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) }); this.ak = new THREE.WebGLRenderTarget(w, h, { ...o, type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    const q = (k) => new THREE.WebGLRenderTarget(Math.max(4, w >> k), Math.max(4, h >> k), o); this.b1 = q(2); this.b1b = q(2); this.b2 = q(4); this.b2b = q(4); this.mAkhir.uniforms.px.value.set(1 / w, 1 / h); this.mTambah.uniforms.px.value.set(1 / w, 1 / h);
  }
  layar(m, t) { this.q.material = m; this.r.setRenderTarget(t); this.r.render(this.qs, this.qc); }
  /** o: {scene, cam, langit, sampel, irisan, perbarui(dt), matahari, langitKuat, bayang:{pusat,jangkau}, eksposur, ...} */
  gambar(o) {
    const { r, mt, lg } = this, cam = o.cam, N = o.sampel || 32, sc = o.scene, B = o.bayang || { pusat: V3(), jangkau: 6 }, M = o.matahari, iris = Math.max(1, Math.min(o.irisan || 1, N)); r.info.reset();
    for (const l of [mt, lg]) if (l.parent !== sc) { sc.add(l); sc.add(l.target); }
    const el = (M.elevasi * Math.PI) / 180, az = (M.azimut * Math.PI) / 180, dM = V3(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)), t1 = V3().crossVectors(dM, V3(0, 1, 0.01)).normalize(), t2 = V3().crossVectors(dM, t1), putar = az - Math.atan2(o.langit.matahari[0], o.langit.matahari[2]);
    const alas = sc.userData.alas || (sc.userData.alas = (() => { const a = []; sc.traverse((x) => { if (x.userData.alas) a.push(x); }); return a; })()), E0 = o.langit.E || (o.langit.E = cs0(o.langit.contoh)), lk0 = o.langitKuat ?? 1, wm = new THREE.Color(M.warna || '#fff1dc').multiplyScalar(M.kuat * Math.sin(el)), al = o.pantul?.warna || [0.42, 0.38, 0.32], pk = o.pantul?.kuat ?? 1, Bp = [0, 1, 2].map((i) => al[i] * (wm.toArray()[i] + E0[i] * lk0) * pk), nP = pk > 0 && N >= 4 ? 4 : 0;
    const pasang = (l, d, j, sz) => { const c = l.shadow.camera, R = j * 2.2 + 4; l.position.copy(B.pusat).addScaledVector(d, R); l.target.position.copy(B.pusat); l.target.updateMatrixWorld(); l.updateMatrixWorld(); c.left = c.bottom = -j; c.right = c.top = j; c.near = 0.05; c.far = R * 2 + j; c.updateProjectionMatrix(); const tx = (2 * j) / sz; l.shadow.normalBias = tx * (l === mt ? 1.4 : 1.8); l.shadow.bias = -0.00012; };
    mt.shadow.radius = o.tepiMatahari ?? 1.6; lg.shadow.radius = 4.5; mt.color.set(M.warna || '#fff1dc'); mt.intensity = M.kuat; sc.environmentRotation?.set(0, putar, 0); o.latar?.rotation.set(0, putar, 0);
    cam.updateMatrixWorld(); cam.updateProjectionMatrix(); const P0 = cam.projectionMatrix.clone(), p0 = cam.position.clone(), kn = V3().setFromMatrixColumn(cam.matrixWorld, 0), at = V3().setFromMatrixColumn(cam.matrixWorld, 1), f = o.fokus || 3, A = o.bukaan || 0, cs = o.langit.contoh, sp = Math.sin(putar), cp = Math.cos(putar), lunak = Math.tan(((M.lunak ?? 0.9) * Math.PI) / 180);
    r.setRenderTarget(this.ak); r.setClearColor(0, 0); r.clear(true, false, false); let ls = -1; const lk = o.langitKuat ?? 1, tint = o.langitWarna || [1, 1, 1];
    for (let i = 0; i < N; i++) {
      const g = Math.floor((i * iris) / N); if (g !== ls && o.perbarui) { o.perbarui(((g + 0.5) / iris - 0.5) * (o.rana ?? 1)); ls = g; }
      const u = hal(i + 1, 2), v = hal(i + 1, 3), a = 2 * Math.PI * hal(i + 1, 5), q = Math.sqrt(hal(i + 1, 7)) * lunak; pasang(mt, dM.clone().addScaledVector(t1, Math.cos(a) * q).addScaledVector(t2, Math.sin(a) * q).normalize(), B.jangkau, mt.shadow.mapSize.x);
      if (nP && i % nP === nP - 1) { const j = Math.floor(i / nP), y = -(0.06 + 0.94 * hal(j + 1, 2)), h = Math.sqrt(1 - y * y), ph = 2 * Math.PI * hal(j + 1, 3); pasang(lg, V3(Math.cos(ph) * h, y, Math.sin(ph) * h), B.jangkau, lg.shadow.mapSize.x); lg.color.setRGB(...Bp.map((x) => x * 2 * 0.94)); lg.intensity = N / Math.floor(N / nP); for (const x of alas) x.castShadow = false; }
      else { const j = nP ? i - Math.floor((i + 1) / nP) : i, c = cs[j % cs.length], d = V3(c[0] * cp + c[2] * sp, c[1], -c[0] * sp + c[2] * cp).normalize(); pasang(lg, d, B.jangkauLangit || B.jangkau, lg.shadow.mapSize.x); lg.color.setRGB(c[3] * tint[0], c[4] * tint[1], c[5] * tint[2]); lg.intensity = lk * (nP ? N / (N - Math.floor(N / nP)) : 1); for (const x of alas) x.castShadow = true; }
      { const al = 0.06 + 0.88 * hal(i + 1, 13); for (const m of alfaHalus) m.alphaTest = al; } r.shadowMap.needsUpdate = true; const P = cam.projectionMatrix; P.copy(P0); P.elements[8] += ((u - 0.5) * 2) / this.w; P.elements[9] += ((v - 0.5) * 2) / this.h;
      if (A > 0) { const la = 2 * Math.PI * hal(i + 1, 11), lr = Math.sqrt((i + 0.5) / N) * A, lx = Math.cos(la) * lr, ly = Math.sin(la) * lr; cam.position.copy(p0).addScaledVector(kn, lx).addScaledVector(at, ly); P.elements[8] -= (P0.elements[0] * lx) / f; P.elements[9] -= (P0.elements[5] * ly) / f; }
      cam.updateMatrixWorld(); cam.projectionMatrixInverse.copy(P).invert(); r.setRenderTarget(this.s); r.setClearColor(0x9fb4c8, 1); r.clear(); r.render(sc, cam); { const U = this.mTambah.uniforms, fp = (this.h / 2) * P0.elements[5]; U.a.value = this.s.texture; U.z.value = this.s.depthTexture; U.k.value = 1; U.dof.value.set(A > 0 ? (A * fp * 1.15) / Math.sqrt(N) : 0, 1 / f, 14, 0); U.dk.value.set(cam.near, cam.far); U.rt.value = i * 1.7; } this.layar(this.mTambah, this.ak);
    }
    cam.position.copy(p0); cam.projectionMatrix.copy(P0); cam.updateMatrixWorld(); this.info = { panggilan: r.info.render.calls, segitiga: r.info.render.triangles };
    const k = (a, b, t, w, h, s) => { this.mKabur.uniforms.a.value = a.texture; this.mKabur.uniforms.d.value.set(s / w, 0); this.layar(this.mKabur, b); this.mKabur.uniforms.a.value = b.texture; this.mKabur.uniforms.d.value.set(0, s / h); this.layar(this.mKabur, a); };
    this.mTerang.uniforms.a.value = this.ak.texture; this.layar(this.mTerang, this.b1); k(this.b1, this.b1b, 0, this.b1.width, this.b1.height, 1.2); this.mKabur.uniforms.a.value = this.b1.texture; this.mKabur.uniforms.d.value.set(0, 0); this.layar(this.mKabur, this.b2); k(this.b2, this.b2b, 0, this.b2.width, this.b2.height, 1.3);
    const U = this.mAkhir.uniforms; U.a.value = this.ak.texture; U.b1.value = this.b1.texture; U.b2.value = this.b2.texture; U.eks.value = o.eksposur ?? 1; U.benih.value = (o.benih || 0) % 97; this.baku ??= Object.fromEntries(['kontras', 'jenuh', 'hangat', 'vin', 'tajam', 'mekar', 'grain'].map((n) => [n, U[n].value])); for (const n in this.baku) U[n].value = o[n] ?? this.baku[n]; this.layar(this.mAkhir, null); r.setRenderTarget(null);
  }
}
