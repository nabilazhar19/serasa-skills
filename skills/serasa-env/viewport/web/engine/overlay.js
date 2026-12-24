// engine/overlay.js - lapisan warna di atas lantai ruang (per sel grid) dan label ruang, dipakai tab termal/daylight/angin.
import * as THREE from "three";

let G = null;
export function clearOverlay(viewer) { if (G) { viewer.scene.remove(G); G.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); G = null; viewer.redraw(); } }

// cellColor(li, ix, iy, label) -> [r,g,b] | null ; dz = tinggi di atas lantai (m)
export function gridOverlay(viewer, Z, cellColor, dz = 0.03, opacity = 0.92) {
  clearOverlay(viewer); G = new THREE.Group(); G.renderOrder = 5;
  for (let li = 0; li < Z.levels.length; li++) {
    const L = Z.levels[li], pos = [], col = [], c = Z.cell, z = L.z + dz;
    for (let iy = 0; iy < Z.H; iy++) for (let ix = 0; ix < Z.W; ix++) {
      const k = cellColor(li, ix, iy, L.lab[iy * Z.W + ix]); if (!k) continue;
      const x = Z.x0 + ix * c, y = Z.y0 + iy * c;
      pos.push(x, y, z, x + c, y, z, x + c, y + c, z, x, y, z, x + c, y + c, z, x, y + c, z);
      for (let q = 0; q < 6; q++) col.push(k[0], k[1], k[2]);
    }
    if (!pos.length) continue;
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    const op = viewer.ovOpacity ?? opacity, m = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, transparent: op < 1, opacity: op, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4 });
    m.clippingPlanes = viewer.clip; const mesh = new THREE.Mesh(g, m); mesh.userData.fill = true; mesh.renderOrder = 5; mesh.layers.set(1); mesh.userData.level = li; G.add(mesh);
  }
  viewer.scene.add(G); viewer.redraw(); return G;
}

// garis arus/vektor (angin): segs = Float32Array [x1,y1,z1,x2,y2,z2...], cols sama panjang
export function lineOverlay(viewer, segs, cols) {
  if (!G) { G = new THREE.Group(); viewer.scene.add(G); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(segs, 3)); g.setAttribute("color", new THREE.BufferAttribute(cols, 3));
  const m = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9, depthTest: false }); m.clippingPlanes = viewer.clip;
  const l = new THREE.LineSegments(g, m); l.renderOrder = 6; l.layers.set(1); G.add(l); viewer.redraw(); return l;
}

// sel grid dari titik klik
export function cellAt(Z, x, y) { const ix = Math.floor((x - Z.x0) / Z.cell), iy = Math.floor((y - Z.y0) / Z.cell); return ix >= 0 && iy >= 0 && ix < Z.W && iy < Z.H ? [ix, iy] : null; }

// atur opasitas lapisan warna lantai (slider di legenda)
export function setOverlayOpacity(viewer, a) { viewer.ovOpacity = a; if (G) G.traverse((o) => { if (o.userData && o.userData.fill) { o.material.opacity = a; o.material.transparent = a < 1; o.material.needsUpdate = true; } }); viewer.redraw(); }
