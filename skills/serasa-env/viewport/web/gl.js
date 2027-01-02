// gl.js - 3D viewport serasa-env (three.js): model per elemen, orbit, tampilan 3D | Split | Denah (render potongan ortografis),
// matahari (bayangan, lintasan, berkas sinar, sinar masuk ke lantai), bangunan tetangga, animasi angin 3D dari bukaan.
// Juga menyediakan antarmuka "viewer" yang dipakai mesin analisis (parts, box, origin, scene, setResult, ...).
import * as THREE from "three";

const COL = { dinding: 0xf1ece4, lantai_dak: 0xdcd8d1, atap: 0xd6cfc4, atap_genteng: 0xb8573a, roster: 0xc4794c, grating: 0x8d7360, pintu: 0x9a7552, kolom: 0xe6e1d9,
  balok_listplank: 0xe6e1d9, kusen_rangka: 0x4a4a4c, railing: 0x3c3c3e, tangga: 0xcfcac2, shading: 0xe0cfa0, lain: 0xe2ded6 };
const D2R = Math.PI / 180;

export class GL {
  constructor(canvas, { onPick, onQuery, labels } = {}) {
    this.cv = canvas; this.onPick = onPick; this.onQuery = onQuery; this.labelBox = labels || null; this.labels = []; this.lastLabels = [];
    this.display = "material"; this.shadowsOn = true; this.cutH = 1.25; this.splitX = 0.5; this.labelMode = "num"; this.hoverKey = null;
    this.ov = { plan: { x: 0, y: 0, z: 1 }, sec: { u: 0, v: 0, z: 1 } }; this.sec = { x: 0, y: 0, a: 0 }; this.sec3d = false;
    const R = new THREE.WebGLRenderer({ canvas, antialias: true, stencil: true, preserveDrawingBuffer: false });
    R.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.localClippingEnabled = true;
    if ("useLegacyLights" in R) R.useLegacyLights = true;
    R.setClearColor(0xfbfbfc); this.renderer = R;
    this.scene = new THREE.Scene(); this.clip = [];
    this.parts = []; this.byEl = {}; this.opaque = []; this.glass = [];
    this.view = "3d"; this.level = 1; this.cut = false; this.overlay3d = true; this.mode = "material"; this.levelZ = [0.8, 3.8];
    this.hemi = new THREE.HemisphereLight(0xffffff, 0xd5d8de, 0.66); this.scene.add(this.hemi);
    const L = new THREE.DirectionalLight(0xffffff, 1.05); L.castShadow = true; L.shadow.mapSize.set(4096, 4096); L.shadow.bias = -0.0004; L.shadow.normalBias = 0.03;
    Object.assign(L.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22, near: 1, far: 140 }); this.scene.add(L, L.target); this.sun = L;
    this.ground = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.MeshLambertMaterial({ color: 0xf1f2f4 })); this.ground.position.z = -0.02; this.ground.receiveShadow = true; this.scene.add(this.ground);
    const gh = new THREE.GridHelper(90, 90, 0xe2e3e7, 0xe9eaed); gh.rotation.x = Math.PI / 2; gh.position.z = -0.01; this.scene.add(gh);
    this.gPath = new THREE.Group(); this.gRays = new THREE.Group(); this.gNeigh = new THREE.Group(); this.gWind = new THREE.Group(); this.scene.add(this.gPath, this.gRays, this.gNeigh, this.gWind);
    this.patch = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.22, 0.22), new THREE.MeshBasicMaterial({ color: 0xffc928, transparent: true, opacity: 0.85, depthWrite: false, side: THREE.DoubleSide }), 8000);
    this.patch.count = 0; this.patch.renderOrder = 3; this.scene.add(this.patch);
    this.cam = new THREE.PerspectiveCamera(40, 1, 0.1, 500); this.cam.up.set(0, 0, 1); this.cam.layers.enable(1);
    this.ocam = new THREE.OrthographicCamera(-10, 10, 10, -10, 0.1, 200); this.ocam.layers.enable(1);
    this.scam = new THREE.OrthographicCamera(-10, 10, 10, -10, 0.1, 400);   // kamera potongan (lapisan overlay lantai tidak perlu)
    this.ray = new THREE.Raycaster(); this.dirty = true;
    this.initPointer();
    this.ro = new ResizeObserver(() => (this.dirty = true)); this.ro.observe(canvas.parentElement);
    const loop = () => { this.raf = requestAnimationFrame(loop); const w = this.windOn && this.windPlay; if (w) this.stepWind(0.016); if (this.dirty || w) { this.dirty = false; this.render(); } };
    this.raf = requestAnimationFrame(loop);
  }
  redraw() { this.dirty = true; }

  // ------------------------------------------------------------ model
  load(model, elements) {
    for (const p of this.parts) { this.scene.remove(p.mesh); p.mesh.geometry.dispose(); }
    this.parts = []; this.byEl = {}; this.opaque = []; this.glass = []; this.openings = null; this.floorPts = null;
    const info = new Map((elements || []).map((e) => [e.eid, e]));
    for (const e of model.els) {
      const raw = atob(e.b), n = raw.length / 2, pos = new Float32Array(n);
      for (let i = 0; i < n; i++) { let v = raw.charCodeAt(2 * i) | (raw.charCodeAt(2 * i + 1) << 8); if (v > 32767) v -= 65536; pos[i] = v / 100; }
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.computeVertexNormals(); g.computeBoundingSphere();
      const glass = e.c.startsWith("kaca");
      const m = glass ? new THREE.MeshLambertMaterial({ color: 0x8ec5ea, transparent: true, opacity: 0.32, side: THREE.DoubleSide, depthWrite: false })
        : new THREE.MeshLambertMaterial({ color: COL[e.c] || 0xe2ded6, side: THREE.DoubleSide });
      m.clipShadows = false;
      const mesh = new THREE.Mesh(g, m); mesh.castShadow = !glass; mesh.receiveShadow = !glass;
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(g, 35), new THREE.LineBasicMaterial({ color: 0x1d1d1f, transparent: true, opacity: glass ? 0.25 : 0.16 })); mesh.add(edges);
      const part = { mesh, edges, glass, cls: e.c, name: e.n, obj: { pid: e.e }, el: info.get(e.e) || { eid: e.e, cls: e.c } };
      mesh.userData.part = part; this.scene.add(mesh); this.parts.push(part); this.byEl[e.e] = part; (glass ? this.glass : this.opaque).push(mesh);
    }
    this.origin = model.origin;
    const b = new THREE.Box3(); this.parts.forEach((p) => b.expandByObject(p.mesh)); this.box = b; this.center = b.getCenter(new THREE.Vector3());
    if (!this.orb) this.resetCam();
    if (!this.secInit) { this.sec = { x: this.center.x, y: this.center.y, a: Math.PI / 2 }; this.secInit = true; }   // default: potongan memanjang (A–A)
    this.buildCaps(); this.paint(); this.dirty = true;
  }
  resetCam() { this.orb = { th: -2.2, ph: 0.95, r: 34, tx: this.center.x, ty: this.center.y, tz: 2.5 }; if (this.ov) this.ov = { plan: { x: 0, y: 0, z: 1 }, sec: { u: 0, v: 0, z: 1 } }; this.dirty = true; }
  bounds() { const b = this.box; return { x: [b.min.x * 1000, b.max.x * 1000], y: [b.min.y * 1000, b.max.y * 1000], z: [b.min.z * 1000, b.max.z * 1000] }; }

  // ------------------------------------------------------------ warna: material | paintFn(kelas/status) | hasil per verteks
  setPaint(fn) { this.paintFn = fn; this.paint(); }
  setMode(m) { this.mode = m; this.paint(); }
  setDisplay(d) { this.display = d; this.paint(); }
  setShadows(on) { this.shadowsOn = !!on; this.sun.castShadow = this.shadowsOn; this.paint(); }
  setLabels(list) { this.labels = list || []; this.dirty = true; }
  snapshot() { this.render(); return this.cv.toDataURL("image/png"); }
  apply() { this.paint(); }
  setResult(res) { for (const p of this.parts) p.res = res && res.get(p) ? res.get(p) : null; this.paint(); }
  paint() {
    for (const p of this.parts) {
      const m = p.mesh.material, g = p.mesh.geometry;
      if (this.mode === "result" && p.res) { g.setAttribute("color", new THREE.BufferAttribute(p.res, 3)); m.vertexColors = true; m.color.set(0xffffff); m.opacity = p.glass ? 0.6 : 1; m.needsUpdate = true; p.mesh.visible = true; continue; }
      if (m.vertexColors) { m.vertexColors = false; m.needsUpdate = true; }
      if (this.mode === "result") { m.color.set(p.glass ? 0x8ec5ea : 0xeeeeee); m.opacity = p.glass ? 0.15 : 1; continue; }
      if ((this.mode === "class" || this.mode === "status") && this.paintFn) { const c = this.paintFn(p); if (c) { m.color.set(c.color); if (p.glass) m.opacity = Math.max(0.35, c.opacity ?? 0.6); } else { m.color.set(0xeeeeee); if (p.glass) m.opacity = 0.15; } continue; }
      m.color.set(p.glass ? 0x8ec5ea : COL[p.cls] || 0xe2ded6); if (p.glass) m.opacity = 0.32;
    }
    // tampilan: material (pejal) | transparan (ghost + garis tepi, seperti diagram laporan)
    const ghost = this.display === "transparent";
    for (const p of this.parts) {
      const m = p.mesh.material, colored = this.mode === "result" && p.res;
      const g = ghost && !colored, wantT = g || p.glass;
      if (m.transparent !== wantT) { m.transparent = wantT; m.needsUpdate = true; }
      if (g) { if (this.mode !== "status") m.color.set(p.glass ? 0xdfe9f3 : 0xffffff); m.opacity = p.glass ? 0.05 : this.mode === "status" ? 0.28 : 0.06; m.depthWrite = false; }
      else { if (!p.glass) m.opacity = 1; m.depthWrite = !p.glass; }
      p.edges.material.color.set(g ? 0x8f8585 : 0x1d1d1f); p.edges.material.opacity = g ? (p.glass ? 0.2 : ["roster", "grating", "railing", "kusen_rangka", "lain"].includes(p.cls) ? 0.1 : 0.34) : p.glass ? 0.25 : 0.16;
      p.mesh.castShadow = !p.glass && !g && this.shadowsOn; p.mesh.receiveShadow = !p.glass && !g;
    }
    this.ground.receiveShadow = this.shadowsOn;
    for (const p of this.parts) p.mesh.material.emissive && p.mesh.material.emissive.set(p.obj.pid === this.hlId ? 0x2a6fdb : 0x000000);
    this.dirty = true;
  }
  highlight(ids, fly) {
    this.hlId = ids && ids.ids ? ids.ids[0] : null; this.paint();
    const p = this.byEl[this.hlId]; if (p && fly) { const c = new THREE.Box3().setFromObject(p.mesh).getCenter(new THREE.Vector3()); Object.assign(this.orb, { tx: c.x, ty: c.y, tz: c.z, r: 16 }); }
  }
  setView(v, level, cut) { this.view = v; if (level) this.level = level; if (cut != null) this.cut = cut; this.dirty = true; }
  cutZ() { return this.levelZ[this.level - 1] + this.cutH; }

  // ------------------------------------------------------------ input (pola SketchUp, sensitivitas rendah)
  // 3D: seret kiri / tengah = orbit di titik kursor · kanan / Shift+seret = geser · scroll/pinch = zoom ke kursor · klik ganda = fokus
  // Denah & potongan: seret = geser · scroll = zoom ke kursor
  initPointer() {
    const cv = this.cv; let drag = null;
    cv.addEventListener("pointerdown", (e) => {
      if (e.button > 2) return; cv.setPointerCapture(e.pointerId);
      const pane = this.paneAt(e), pan = !pane || pane.type !== "persp" || e.button === 2 || e.shiftKey;
      drag = { x: e.clientX, y: e.clientY, moved: 0, pane, pan, pivot: null };
      if (pane && pane.type === "persp" && !pan) { const h = this.cast(e); drag.pivot = h ? h.point.clone() : null; }   // titik poros = titik yang diklik
      cv.style.cursor = pan ? "move" : "grabbing";
    });
    cv.addEventListener("pointermove", (e) => {
      if (!drag) { this.hover(e); return; }
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
      if (drag.moved < 3) return; const P = drag.pane; if (!P) return;
      if (P.type === "plan") { const o = this.ov.plan; o.x -= dx * P.scale; o.y += dy * P.scale; }
      else if (P.type === "sec") { const o = this.ov.sec; o.u -= dx * P.scale; o.v += dy * P.scale; }
      else if (drag.pan) this.panPersp(dx, dy, P);
      else this.orbitAround(dx, dy, drag.pivot);
      this.dirty = true;
    });
    cv.addEventListener("pointerup", (e) => { cv.style.cursor = ""; if (drag && drag.moved < 4) this.click(e); drag = null; });
    cv.addEventListener("pointerleave", () => { if (!drag && this.onHover) this.onHover(null, null, null); });
    cv.addEventListener("contextmenu", (e) => e.preventDefault());
    cv.addEventListener("dblclick", (e) => { const P = this.paneAt(e); if (!P || P.type !== "persp") return; const h = this.cast(e); if (!h) return;
      const o = this.orb, c = this.cam.position.clone(), t = h.point; o.r = Math.max(4, Math.min(o.r * 0.6, c.distanceTo(t))); o.tx = t.x; o.ty = t.y; o.tz = t.z; this.dirty = true; });
    cv.addEventListener("wheel", (e) => {
      e.preventDefault(); const P = this.paneAt(e); if (!P) return;
      let d = e.deltaY; if (e.deltaMode === 1) d *= 33; else if (e.deltaMode === 2) d *= 400;
      const f = Math.exp(Math.max(-0.35, Math.min(0.35, d * (e.ctrlKey ? 0.008 : 0.0012))));   // pinch (ctrl) lebih peka, scroll lebih halus
      if (P.type === "persp") this.zoomPersp(e, f, P); else this.zoomOrtho(e, f, P);
      this.dirty = true;
    }, { passive: false });
  }
  paneAt(e) { const r = this.cv.getBoundingClientRect(), x = e.clientX - r.left; return (this.panes || []).find((p) => x >= p.x && x <= p.x + p.w) || null; }
  ndc(e, P) { const r = this.cv.getBoundingClientRect(); return new THREE.Vector2(((e.clientX - r.left - P.x) / P.w) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); }
  // orbit ala SketchUp: kamera DAN arah pandang diputar mengelilingi titik poros, jadi tampilan tidak bergeser/melompat
  orbitAround(dx, dy, pivot) {
    const o = this.orb, k = 0.0042, Z = new THREE.Vector3(0, 0, 1);
    const C = this.cam.position.clone(), T = new THREE.Vector3(o.tx, o.ty, o.tz), P = pivot || T.clone();
    const rot = (v, axis, ang) => v.sub(P).applyAxisAngle(axis, ang).add(P);
    rot(C, Z, -dx * k); rot(T, Z, -dx * k);                                        // putar horizontal di sumbu vertikal lewat poros
    const dir = T.clone().sub(C).normalize(), right = new THREE.Vector3().crossVectors(dir, Z).normalize();
    const C2 = rot(C.clone(), right, -dy * k), T2 = rot(T.clone(), right, -dy * k), v = C2.clone().sub(T2), ph = Math.acos(Math.max(-1, Math.min(1, v.z / v.length())));
    const useC = ph > 0.05 && ph < 1.56 ? C2 : C, useT = ph > 0.05 && ph < 1.56 ? T2 : T, w = useC.clone().sub(useT), r = w.length();   // batasi agar tidak terbalik
    o.tx = useT.x; o.ty = useT.y; o.tz = useT.z; o.r = r; o.ph = Math.acos(Math.max(-1, Math.min(1, w.z / r))); o.th = Math.atan2(w.y, w.x);
    this.cam.position.copy(useC);
  }
  panPersp(dx, dy, P) {
    const o = this.orb, cam = this.cam, s = 2 * o.r * Math.tan((cam.fov * Math.PI) / 360) / (this.H || 600);
    const rt = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
    o.tx += (-rt.x * dx + up.x * dy) * s; o.ty += (-rt.y * dx + up.y * dy) * s; o.tz += (-rt.z * dx + up.z * dy) * s;
  }
  zoomPersp(e, f, P) {
    const o = this.orb, nr = Math.max(1.2, Math.min(220, o.r * f)); f = nr / o.r;
    this.ray.setFromCamera(this.ndc(e, P), this.cam); let pt = null;
    const h = this.ray.intersectObjects(this.parts.map((p) => p.mesh), false).find((q) => !this.cut || q.point.z <= this.cutZ());
    if (h) pt = h.point; else { const g = new THREE.Vector3(); if (this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -o.tz), g)) pt = g; }
    if (pt && pt.distanceTo(this.cam.position) < 400) { o.tx = pt.x + (o.tx - pt.x) * f; o.ty = pt.y + (o.ty - pt.y) * f; o.tz = pt.z + (o.tz - pt.z) * f; }
    o.r = nr;
  }
  zoomOrtho(e, f, P) {
    const r = this.cv.getBoundingClientRect(), ox = e.clientX - r.left - (P.x + P.w / 2), oy = e.clientY - r.top - this.H / 2;
    const o = P.type === "plan" ? this.ov.plan : this.ov.sec, z1 = Math.max(0.12, Math.min(4, o.z * f)), s0 = P.scale, s1 = s0 * z1 / o.z;
    if (P.type === "plan") { o.x += ox * (s0 - s1); o.y -= oy * (s0 - s1); } else { o.u += ox * (s0 - s1); o.v -= oy * (s0 - s1); }
    o.z = z1;
  }
  planWorld(e) { const P = (this.panes || []).find((p) => p.type === "plan"); if (!P) return null; const r = this.cv.getBoundingClientRect(), oc = P.cam;
    return { x: oc.position.x + (e.clientX - r.left - P.x - P.w / 2) * P.scale, y: oc.position.y - (e.clientY - r.top - this.H / 2) * P.scale }; }
  planScreen(x, y) { const P = (this.panes || []).find((p) => p.type === "plan"); if (!P) return null; const oc = P.cam; return [P.x + P.w / 2 + (x - oc.position.x) / P.scale, this.H / 2 - (y - oc.position.y) / P.scale]; }
  cast(e) {
    const P = this.paneAt(e); if (!P) return null; this.ray.setFromCamera(this.ndc(e, P), P.cam); this.ray.far = 500; this.castPane = P;
    const planes = P.planes || []; const ok = (q) => planes.every((pl) => pl.distanceToPoint(q.point) >= -1e-3);
    return this.ray.intersectObjects(this.parts.map((p) => p.mesh), false).find(ok);
  }
  click(e) { const h = this.cast(e); if (!h) return; const part = h.object.userData.part; this.onPick && this.onPick(part, h); this.onQuery && this.onQuery(h, part); }
  hover(e) { if (!this.onHover) return; clearTimeout(this.ht); this.ht = setTimeout(() => { const h = this.cast(e); this.onHover(h ? h.object.userData.part : null, h, e); }, 40); }

  // ------------------------------------------------------------ potongan (poché hitam via stencil capping)
  secPlane() { const s = this.sec, n = new THREE.Vector3(-Math.sin(s.a), Math.cos(s.a), 0); return new THREE.Plane(n, -(n.x * s.x + n.y * s.y)); }
  isClosed(g) {
    const p = g.attributes.position.array, n = p.length / 9, k = (i) => Math.round(p[i] * 200) + "," + Math.round(p[i + 1] * 200) + "," + Math.round(p[i + 2] * 200), E = new Map();
    for (let t = 0; t < n; t++) { const a = [k(t * 9), k(t * 9 + 3), k(t * 9 + 6)]; if (a[0] === a[1] || a[1] === a[2] || a[0] === a[2]) continue;
      for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) { const key = a[i] < a[j] ? a[i] + "|" + a[j] : a[j] + "|" + a[i]; E.set(key, (E.get(key) || 0) + 1); } }
    for (const v of E.values()) if (v % 2) return false; return E.size > 0;
  }
  buildCaps() {
    if (this.gStencil) { this.scene.remove(this.gStencil, this.capH, this.capV); }
    const mk = (side, op) => new THREE.MeshBasicMaterial({ side, colorWrite: false, depthWrite: false, depthTest: false, stencilWrite: true, stencilFunc: THREE.AlwaysStencilFunc, stencilFail: op, stencilZFail: op, stencilZPass: op });
    const back = mk(THREE.BackSide, THREE.IncrementWrapStencilOp), front = mk(THREE.FrontSide, THREE.DecrementWrapStencilOp), g = new THREE.Group(); let n = 0;
    for (const p of this.parts) { if (p.glass || !this.isClosed(p.mesh.geometry)) continue; n++;
      for (const m of [back, front]) { const q = new THREE.Mesh(p.mesh.geometry, m); q.renderOrder = 1; q.raycast = () => {}; g.add(q); } }
    const capMat = () => new THREE.MeshBasicMaterial({ color: 0x1d1d1f, side: THREE.DoubleSide, stencilWrite: true, stencilRef: 0, stencilFunc: THREE.NotEqualStencilFunc, stencilFail: THREE.ReplaceStencilOp, stencilZFail: THREE.ReplaceStencilOp, stencilZPass: THREE.ReplaceStencilOp });
    this.capH = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), capMat()); this.capV = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), capMat());
    for (const c of [this.capH, this.capV]) { c.renderOrder = 2; c.raycast = () => {}; c.visible = false; }
    this.gStencil = g; g.visible = false; this.scene.add(g, this.capH, this.capV); this.closedParts = n;
  }
  setCaps(h, v) {   // tampilkan tutup potong untuk bidang aktif di panel ini
    if (!this.gStencil) return; this.gStencil.visible = !!(h || v);
    this.capH.visible = !!h; if (h) this.capH.position.set(this.center.x, this.center.y, h.constant - 0.002);
    this.capV.visible = !!v; if (v) { const n = v.normal; this.capV.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n); this.capV.position.set(this.sec.x + n.x * 0.002, this.sec.y + n.y * 0.002, this.center.z); }
  }

  // ------------------------------------------------------------ render
  render() {
    const R = this.renderer, cv = this.cv, p = cv.parentElement; if (!p || !this.box) return;
    const W = p.clientWidth, H = p.clientHeight; if (!W || !H) return; this.H = H;
    if (cv.width !== Math.round(W * R.getPixelRatio()) || cv.height !== Math.round(H * R.getPixelRatio())) R.setSize(W, H, false);
    const o = this.orb, cam = this.cam;
    cam.position.set(o.tx + o.r * Math.sin(o.ph) * Math.cos(o.th), o.ty + o.r * Math.sin(o.ph) * Math.sin(o.th), o.tz + o.r * Math.cos(o.ph)); cam.lookAt(o.tx, o.ty, o.tz); cam.updateMatrixWorld();
    if (this.overlay3d) cam.layers.enable(1); else cam.layers.disable(1);
    const hz = () => new THREE.Plane(new THREE.Vector3(0, 0, -1), this.cutZ()), sp = this.secPlane();
    const panes = [];
    const persp = (x, w) => { const planes = [...(this.cut ? [hz()] : []), ...(this.sec3d ? [sp] : [])]; panes.push({ type: "persp", x, w, cam, planes });
      cam.aspect = w / H; cam.updateProjectionMatrix(); R.clippingPlanes = planes; this.setCaps(this.cut ? planes[0] : null, this.sec3d ? sp : null);
      R.setViewport(x, 0, w, H); R.setScissor(x, 0, w, H); R.render(this.scene, cam); };
    const ortho = (x, w, type) => {
      const oc = type === "plan" ? this.ocam : this.scam, c = this.center, b = this.box, asp = w / H;
      const st = this.ov[type], half = (type === "plan" ? 9.5 : 6.2) * st.z;
      if (asp > 1) { oc.left = -half * asp; oc.right = half * asp; oc.top = half; oc.bottom = -half; } else { oc.left = -half; oc.right = half; oc.top = half / asp; oc.bottom = -half / asp; }
      const scale = (oc.right - oc.left) / w; let planes;
      if (type === "plan") { oc.position.set(c.x + st.x, c.y + st.y, 60); oc.up.set(0, 1, 0); oc.lookAt(c.x + st.x, c.y + st.y, 0); planes = [hz()]; this.setCaps(planes[0], null); }
      else { const s = this.sec, d = new THREE.Vector3(Math.cos(s.a), Math.sin(s.a), 0), n = sp.normal, mid = new THREE.Vector3(s.x, s.y, (b.min.z + b.max.z) / 2).addScaledVector(d, st.u); mid.z += st.v;
        oc.position.copy(mid).addScaledVector(n, -80); oc.up.set(0, 0, 1); oc.lookAt(mid.clone().addScaledVector(n, 1)); planes = [sp]; this.setCaps(null, sp); }
      oc.near = 0.1; oc.far = 400; oc.updateProjectionMatrix(); oc.updateMatrixWorld();
      panes.push({ type, x, w, cam: oc, scale, planes }); R.clippingPlanes = planes; R.setViewport(x, 0, w, H); R.setScissor(x, 0, w, H); R.render(this.scene, oc); };
    R.setScissorTest(true);
    const sx = Math.floor(W * this.splitX);
    if (this.view === "split") { persp(0, sx); ortho(sx, W - sx, "plan"); }
    else if (this.view === "section") { ortho(0, sx, "plan"); ortho(sx, W - sx, "sec"); }
    else if (this.view === "plan") ortho(0, W, "plan"); else persp(0, W);
    R.setScissorTest(false); this.setCaps(null, null);
    this.panes = panes; this.drawLabels(panes, H); if (this.onRendered) this.onRendered();
  }
  // label: 3D ringkas (angka saja; nama + angka untuk ruang di bawah kursor), denah & potongan lengkap; anti-tumpuk
  drawLabels(panes, H) {
    const box = this.labelBox; if (!box) return; const out = [], v = new THREE.Vector3(), cz = this.cutZ(), lz = this.levelZ[this.level - 1] - 0.3, mode = this.labelMode || "num";
    const boxes = [], fits = (x, y, w, h) => { for (const q of boxes) if (Math.abs(q[0] - x) < (q[2] + w) / 2 + 2 && Math.abs(q[1] - y) < (q[3] + h) / 2 + 1) return false; boxes.push([x, y, w, h]); return true; };
    for (const P of panes) {
      const src = P.type === "sec" ? this.secLabels || [] : this.labels;
      const order = src.slice().sort((a, b) => (b.key && b.key === this.hoverKey) - (a.key && a.key === this.hoverKey));
      for (const L of order) {
        if (mode === "off" && L.k !== "lvl" && !(L.key && L.key === this.hoverKey)) continue;
        if (P.type === "plan" && (L.plan === false || (L.level != null ? L.level !== this.level - 1 : L.p[2] < lz || L.p[2] > cz + 0.2))) continue;
        if (P.type === "persp" && (L.in3d === false || (P.planes || []).some((pl) => pl.distanceToPoint(v.set(L.p[0], L.p[1], L.p[2])) < -0.05))) continue;
        if (L.n && P.type === "persp" && (L.p[0] - P.cam.position.x) * L.n[0] + (L.p[1] - P.cam.position.y) * L.n[1] + (L.p[2] - P.cam.position.z) * L.n[2] > 0) continue;
        v.set(L.p[0], L.p[1], L.p[2]).project(P.cam); if (v.z > 1 || v.z < -1) continue;
        const x = P.x + (v.x + 1) / 2 * P.w, y = (1 - v.y) / 2 * H; if (x < P.x + 6 || x > P.x + P.w - 6 || y < 6 || y > H - 6) continue;
        const hov = L.key && L.key === this.hoverKey, full = P.type !== "persp" || mode === "name" || hov || L.k === "lvl";
        const t = full ? L.t : null, vv = L.v, w = Math.max(t ? t.length * 6.2 + 12 : 0, vv != null ? String(vv).length * 6.4 + 10 : 0), h = (t ? 16 : 0) + (vv != null ? 16 : 0);
        if (!hov && !fits(x, y, w, h)) continue; if (hov) boxes.push([x, y, w, h]);
        out.push({ x, y, t, v: vv, c: L.c, k: (L.k || "") + (hov ? " hov" : "") + (full ? "" : " mini") });
      }
    }
    while (box.children.length < out.length) box.appendChild(document.createElement("div"));
    [...box.children].forEach((d, i) => { const L = out[i]; if (!L) { d.style.display = "none"; return; } d.style.display = ""; d.className = "l3 " + L.k; d.style.left = L.x + "px"; d.style.top = L.y + "px";
      const html = (L.t ? `<b>${L.t}</b>` : "") + (L.v != null ? `<span${L.c ? ` style="background:${L.c}"` : ""}>${L.v}</span>` : ""); if (d._h !== html) { d.innerHTML = html; d._h = html; } });
    this.lastLabels = out;
  }

  // ------------------------------------------------------------ matahari
  setSite({ lat, lon, tz, north }) { this.site = { lat, lon, tz: tz ?? 7, north: north ?? 90 }; }
  sunPos(doy, h) { const { lat, lon, tz } = this.site, g = 2 * Math.PI / 365 * (doy - 1 + (h - 12) / 24);
    const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g);
    const ha = ((h * 60 + eqt + 4 * lon - 60 * tz) / 4 - 180) * D2R, la = lat * D2R, cz = Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha), z = Math.acos(Math.max(-1, Math.min(1, cz)));
    let az = Math.acos(Math.max(-1, Math.min(1, (Math.sin(la) * Math.cos(z) - Math.sin(dec)) / (Math.cos(la) * Math.sin(z) || 1e-9)))) / D2R; az = ha > 0 ? (az + 180) % 360 : (540 - az) % 360;
    return { alt: 90 - z / D2R, az }; }
  sunVec(az, alt) { const a = (this.site.north - az) * D2R, c = Math.cos(alt * D2R); return new THREE.Vector3(Math.cos(a) * c, Math.sin(a) * c, Math.sin(alt * D2R)); }
  // opsi: { doy, hour, path, rays, patches, on }
  updateSun(o) {
    const sp = this.sunPos(o.doy, o.hour), v = this.sunVec(sp.az, sp.alt), c = this.center, up = sp.alt > 0; this.sunNow = { ...sp, v };
    this.sun.visible = up; this.sun.position.copy(c).addScaledVector(v, 70); this.sun.target.position.copy(c);
    this.hemi.intensity = up ? 0.55 : 0.32; this.hemi.color.set(up ? 0xffffff : 0xb8c6e0);
    const gp = this.gPath; gp.clear(); const R0 = 17, base = new THREE.Vector3(c.x, c.y, 0);
    if (o.path) {
      const arc = (doy, color, op) => { const pts = []; for (let h = 5; h <= 19; h += 0.25) { const p = this.sunPos(doy, h); if (p.alt > -2) pts.push(base.clone().addScaledVector(this.sunVec(p.az, Math.max(0, p.alt)), R0)); }
        gp.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color, transparent: true, opacity: op }))); };
      arc(172, 0xff9f0a, 0.55); arc(355, 0x0071e3, 0.55); arc(80, 0x8e8e93, 0.45); arc(o.doy, 0xff3b30, 0.95);
      const ring = []; for (let a = 0; a <= 360; a += 4) ring.push(base.clone().addScaledVector(this.sunVec(a, 0), R0));
      gp.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(ring), new THREE.LineBasicMaterial({ color: 0xaeaeb2 })));
      for (const az of [0, 90, 180, 270]) gp.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([base.clone().addScaledVector(this.sunVec(az, 0), R0), base.clone().addScaledVector(this.sunVec(az, 0), R0 + (az ? 1 : 2.4))]), new THREE.LineBasicMaterial({ color: az ? 0x8e8e93 : 0xff3b30 })));
      for (let h = 6; h <= 18; h++) { const p = this.sunPos(o.doy, h); if (p.alt <= 0) continue; const m = new THREE.Mesh(new THREE.SphereGeometry(0.16, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff9f0a })); m.position.copy(base).addScaledVector(this.sunVec(p.az, p.alt), R0); gp.add(m); }
      if (up) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.7, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffc928 })); m.position.copy(base).addScaledVector(v, R0); gp.add(m); }
    }
    const gr = this.gRays; gr.clear(); let through = 0;
    if (up && o.rays) {
      const targets = this.glass.map((m) => new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3())), b = this.box;
      for (let x = b.min.x - 2; x <= b.max.x + 2; x += 2.4) for (let y = b.min.y - 2; y <= b.max.y + 2; y += 3.2) targets.push(new THREE.Vector3(x, y, 0));
      const outer = new THREE.LineBasicMaterial({ color: 0xffb300, transparent: true, opacity: 0.55 }), inner = new THREE.LineBasicMaterial({ color: 0xff7a00 }), obj = this.opaque.concat(this.gNeigh.children);
      targets.forEach((t, i) => {
        const org = t.clone().addScaledVector(v, 25); this.ray.set(org, v.clone().negate()); this.ray.far = 60;
        const hs = this.ray.intersectObjects(obj, false), gh = this.ray.intersectObjects(this.glass, false);
        const hp = hs.length ? hs[0].point : t.clone().setZ(Math.max(0, t.z)), g0 = gh.length && (!hs.length || gh[0].distance < hs[0].distance) ? gh[0].point : null;
        if (g0) { through++; gr.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([org, g0]), outer)); gr.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([g0, hp]), inner));
          const d = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff7a00 })); d.position.copy(hp); gr.add(d); }
        else if (i % 3 === 0) gr.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([org, hp]), outer));
      });
    }
    let lit = null; if (o.patches != null) lit = this.computePatches(up && o.patches, v, o.rooms);
    this.dirty = true; return { ...sp, through, lit };
  }
  precomputeFloor() {
    const b = this.box, pts = [], st = 0.22, obj = this.opaque, dn = new THREE.Vector3(0, 0, -1), upv = new THREE.Vector3(0, 0, 1);
    for (let li = 0; li < this.levelZ.length; li++) { const z = this.levelZ[li];
      for (let x = b.min.x + 0.1; x < b.max.x; x += st) for (let y = b.min.y + 0.1; y < b.max.y; y += st) {
        this.ray.set(new THREE.Vector3(x, y, z + 0.35), dn); this.ray.far = 0.6; const h = this.ray.intersectObjects(obj, false); if (!h.length) continue;
        const fp = h[0].point; if (Math.abs(fp.z - z) > 0.3) continue;
        this.ray.set(fp.clone().setZ(fp.z + 0.05), upv); this.ray.far = 7; if (!this.ray.intersectObjects(obj, false).length) continue;
        pts.push({ p: new THREE.Vector3(x, y, fp.z + 0.025), li }); } }
    this.floorPts = pts;
  }
  computePatches(on, v, rooms) {
    if (!this.floorPts) this.precomputeFloor();
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1); let n = 0; const lit = this.levelZ.map(() => 0), per = {};
    if (on) { const obj = this.opaque.concat(this.gNeigh.children);
      for (const f of this.floorPts) { this.ray.set(f.p, v); this.ray.far = 60; if (this.ray.intersectObjects(obj, false).length) continue;
        if (n < 8000) { M.compose(f.p, q, s); this.patch.setMatrixAt(n++, M); } lit[f.li] += 0.0484; const r = rooms && rooms(f.p, f.li); if (r) per[r] = (per[r] || 0) + 0.0484; } }
    this.patch.count = n; this.patch.instanceMatrix.needsUpdate = true; this.patch.visible = on; this.dirty = true;
    return { levels: lit, per };
  }
  setNeighbors(h) {
    const g = this.gNeigh; g.clear(); this.nH = h; if (h) { const b = this.box, mat = new THREE.MeshLambertMaterial({ color: 0xc9c6bf, transparent: true, opacity: 0.85 });
      const add = (x0, x1, y0, y1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, h), mat); m.position.set((x0 + x1) / 2, (y0 + y1) / 2, h / 2); m.castShadow = m.receiveShadow = true; g.add(m); };
      add(b.min.x - 10, b.min.x - 0.05, b.min.y, b.max.y); add(b.max.x + 0.05, b.max.x + 10, b.min.y, b.max.y); add(b.min.x - 10, b.max.x + 10, b.max.y + 0.05, b.max.y + 9); }
    this.openings = null; this.dirty = true;
  }

  // ------------------------------------------------------------ angin 3D: panah besar dari bukaan masuk ke bukaan keluar
  // o: { windFromDeg, v10, operable(part) -> bool, doors: bool }
  setWind(o) {
    this.gWind.clear(); this.wind = null; this.windOn = !!o; this.windPlay = !!o; if (!o) { this.dirty = true; return null; }
    const U = (() => { const a = (this.site.north - (o.windFromDeg + 180)) * D2R; return new THREE.Vector3(Math.cos(a), Math.sin(a), 0); })();
    const ops = [];
    for (const p of this.parts) {
      const door = p.cls === "pintu" || p.cls === "kaca_pintu";
      const isOpen = (p.glass && p.cls !== "kaca_pintu" && o.operable(p)) || p.cls === "roster" || (o.doors && door); if (!isOpen) continue;
      const bb = new THREE.Box3().setFromObject(p.mesh), c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3()); if (sz.z < 0.25 || Math.max(sz.x, sz.y) < 0.2) continue;
      const ax = sz.x < sz.y ? "x" : "y", n = ax === "x" ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
      const free = (d) => { this.ray.set(c.clone().addScaledVector(d, 0.2), d); this.ray.far = 8; const h = this.ray.intersectObjects(this.opaque, false); return h.length ? h[0].distance : 8; };
      const fp = free(n), fn = free(n.clone().negate()); if (fp >= 8 && fn >= 8) continue;   // tidak di selubung (dua sisi lapang) → bukan bukaan luar
      if (fn > fp) n.negate();
      ops.push({ c, w: Math.max(sz.x, sz.y), h: sz.z, n, ax, cls: p.cls, door, A: Math.max(sz.x, sz.y) * sz.z * (door ? 0.9 : p.cls === "roster" ? 0.5 : 0.45), eid: p.obj.pid });
    }
    const inn = [], out = []; for (const q of ops) { const f = -q.n.dot(U); (f > 0.25 ? inn : out).push(Object.assign(q, { f })); }
    for (const q of inn) { let best = null, bd = 1e9; for (const x of out) { if (Math.abs(x.c.z - q.c.z) > 2.4) continue; const d = x.c.distanceTo(q.c); if (d < bd && d > 1) { bd = d; best = x; } } q.exit = best; }
    const vH = o.v10 * 0.35 * Math.pow(4 / 10, 0.25);
    // panah datar ramping (glyph peta): ekor tipis + kepala lancip, sumbu +X, bidang XY
    const mkArrow = (L) => { const w = L * 0.07, hw = L * 0.22, hl = L * 0.36, sh = new THREE.Shape();
      sh.moveTo(-L / 2, -w); sh.lineTo(L / 2 - hl, -w); sh.lineTo(L / 2 - hl * 1.1, -hw); sh.lineTo(L / 2, 0); sh.lineTo(L / 2 - hl * 1.1, hw); sh.lineTo(L / 2 - hl, w); sh.lineTo(-L / 2, w); sh.lineTo(-L / 2 + w * 1.2, 0); sh.closePath();
      return new THREE.ShapeGeometry(sh); };
    const A = [];   // daftar panah { k: 0 luar | 1 masuk, o, t, u, w }
    const lanesOut = []; for (let lat = -12; lat <= 12; lat += 4) for (const z of [1.4, 4.2]) lanesOut.push([lat, z]);
    lanesOut.forEach(([lat, z], i) => { for (let j = 0; j < 2; j++) A.push({ k: 0, lat, z0: z, t: (j / 2 + (i * 0.37) % 1) % 1 }); });
    for (const q of inn) { const lanes = q.w > 1.4 ? [-0.25, 0.25] : [0]; for (const u of lanes) for (let j = 0; j < 3; j++) A.push({ k: 1, o: q, u, w: 0, t: (j / 3 + Math.abs(u)) % 1 }); }
    const nIn = A.filter((a) => a.k === 1).length, nOut = A.length - nIn;
    const mIn = new THREE.InstancedMesh(mkArrow(0.62), new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, transparent: true, opacity: 0.92, depthWrite: false }), Math.max(1, nIn));
    const mOut = new THREE.InstancedMesh(mkArrow(0.95), new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide, transparent: true, opacity: 0.3, depthWrite: false }), Math.max(1, nOut));
    for (const m of [mIn, mOut]) { m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.gWind.add(m); }
    // bukaan: masuk (cyan) / keluar (ungu) + jalur tipis masuk → keluar
    for (const q of ops) { const m = new THREE.Mesh(new THREE.PlaneGeometry(q.w, q.h), new THREE.MeshBasicMaterial({ color: inn.includes(q) ? 0x00c2ff : 0x7d7aff, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false }));
      m.position.copy(q.c).addScaledVector(q.n, 0.03); m.lookAt(q.c.clone().add(q.n)); this.gWind.add(m); }
    this.wind = { A, U, vH, mIn, mOut, v10: o.v10, ops, inn };
    const path = []; for (const q of inn) { const p = { k: 1, o: q, u: 0, w: 0, t: 0 }; for (let k = 0; k <= 30; k++) { p.t = k / 30; this.windPlace(p); path.push(this._tmp.clone()); } }
    if (path.length) { const pts = []; for (let i = 0; i < path.length; i++) if (i % 31) pts.push(path[i - 1], path[i]);
      const lg = new THREE.BufferGeometry().setFromPoints(pts); this.gWind.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x00a6e0, transparent: true, opacity: 0.35, depthWrite: false }))); }
    this.stepWind(0); this.dirty = true;
    return { inn: inn.length, out: out.length, pairs: inn.filter((q) => q.exit).length, A: inn.reduce((a, q) => a + q.A, 0),
      openings: ops.map((q) => ({ eid: q.eid, masuk: inn.includes(q), pintu: q.door, c: [q.c.x, q.c.y, q.c.z], n: [q.n.x, q.n.y], keluar_ke: q.exit ? q.exit.eid : null })) };
  }
  // posisi pada jalur (hasil di this._tmp), kembalikan kecepatan (m/s)
  windPlace(p) {
    const W = this.wind, U = W.U, b = this.box, tmp = this._tmp || (this._tmp = new THREE.Vector3()), Z = new THREE.Vector3(0, 0, 1);
    if (p.k === 0) { const hx = (b.max.x - b.min.x) / 2 + 0.6, hy = (b.max.y - b.min.y) / 2 + 0.6, cx = (b.min.x + b.max.x) / 2, cy = (b.min.y + b.max.y) / 2, top = b.max.z + 0.8, D = 24, perp = new THREE.Vector3(-U.y, U.x, 0);
      const s = (p.t * 2 - 1) * D, x = cx + U.x * s + perp.x * p.lat, y = cy + U.y * s + perp.y * p.lat, inside = Math.max(Math.abs(x - cx) / hx, Math.abs(y - cy) / hy); let z = p.z0;
      if (z < top && inside < 1.5) z = z + (top - z) * Math.min(1, (1.5 - inside) / 0.6);
      tmp.set(x, y, z); return W.v10 * 0.35 * Math.pow(Math.max(1, z) / 10, 0.25); }
    const o = p.o, e = o.exit, inw = o.n.clone().negate(), side = o.ax === "x" ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0), t = p.t;
    const s0 = o.c.clone().addScaledVector(side, p.u * o.w).addScaledVector(Z, p.w * o.h), p0 = s0.clone().addScaledVector(o.n, 2.4), p1 = s0.clone().addScaledVector(inw, 1.8);
    let p2, p3;
    if (e) { const s1 = e.c.clone().addScaledVector(e.ax === "x" ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0), p.u * e.w * 0.8); p2 = s1.clone().addScaledVector(e.n, -1.6); p3 = s1.clone().addScaledVector(e.n, 2.4); }
    else { p2 = s0.clone().addScaledVector(inw, 2.6).setZ(s0.z + 0.6); p3 = s0.clone().addScaledVector(inw, 3.2).setZ(s0.z + 1.2); }
    const u = 1 - t; tmp.set(0, 0, 0).addScaledVector(p0, u * u * u).addScaledVector(p1, 3 * u * u * t).addScaledVector(p2, 3 * u * t * t).addScaledVector(p3, t * t * t);
    return W.vH * (0.35 + 0.65 * o.f) * (e ? 1 : 0.45) * (1 - 0.5 * Math.sin(Math.PI * t));
  }
  stepWind(dt = 0.016) {
    const W = this.wind; if (!W) return; const M = new THREE.Matrix4(), q = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), sc = new THREE.Vector3(), c = new THREE.Color();
    let iI = 0, iO = 0;
    for (const p of W.A) {
      const sp = this.windPlace(p), pos = this._tmp.clone(), t0 = p.t; p.t = Math.min(1, t0 + 0.012); this.windPlace(p); const dir = this._tmp.clone().sub(pos); p.t = t0;
      if (dir.lengthSq() < 1e-8) dir.copy(W.U); dir.normalize();
      // panah tetap "rebah" (bidangnya sedatar mungkin) supaya terbaca dari atas maupun samping
      const yb = new THREE.Vector3(-dir.y, dir.x, 0); if (yb.lengthSq() < 1e-6) yb.set(0, 1, 0); yb.normalize(); const zb = new THREE.Vector3().crossVectors(dir, yb);
      const fade = Math.min(1, Math.sin(Math.PI * p.t) * 2.5), f = Math.max(0.01, fade);
      M.makeBasis(dir.clone().multiplyScalar(f), yb.multiplyScalar(f), zb.multiplyScalar(f)).setPosition(pos);
      const v = Math.min(1, sp / 1.2);
      if (p.k === 1) { c.setRGB(0 + 0.2 * v, 0.55 + 0.25 * v, 0.95 - 0.3 * v); W.mIn.setMatrixAt(iI, M); W.mIn.setColorAt(iI++, c); }
      else { c.setRGB(0.45, 0.62, 0.85); W.mOut.setMatrixAt(iO, M); W.mOut.setColorAt(iO++, c); }
      const len = p.k === 0 ? 48 : 9; p.t += dt * Math.max(0.2, sp) / len * (p.k === 0 ? 2.2 : 1.1); if (p.t > 1) p.t -= 1;   // gerak pelan
    }
    for (const m of [W.mIn, W.mOut]) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
  }
}
