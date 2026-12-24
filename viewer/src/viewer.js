// Three.js scene: loads the skeleton GLBs, owns materials, picking, camera framing and on-demand rendering.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const KIND_COLOR = { bone: 0xe6dcc4, tooth: 0xf3efe6, cartilage: 0x9fb4c4, disc: 0x93a9bb, muscle: 0xc0584f, tendon: 0xe4d8c8, artery: 0xc0302c, vein: 0x3c4f8a };
const SELECT_COLOR = 0x3d8bfd;
const HOVER_COLOR = 0xffbf47;

export class Viewer extends EventTarget {
  constructor(container) {
    super();
    this.container = container;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(this.renderer.domElement);
    this.canvas = this.renderer.domElement;
    this.canvas.setAttribute('aria-hidden', 'true');   // the tree and search are the accessible route

    this.scene = new THREE.Scene();
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x50555e, 1.9));
    this.camera = new THREE.PerspectiveCamera(32, 1, 0.005, 30);
    const key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(0.6, 1.2, 1.5);
    this.camera.add(key);                               // light follows the camera, so every side reads
    this.scene.add(this.camera);

    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.12;
    this.controls.minDistance = 0.03;
    this.controls.maxDistance = 8;
    this.controls.addEventListener('change', () => this.requestRender());

    this.meshes = [];            // one THREE.Mesh per structure
    this.byId = new Map();       // id -> mesh
    this.materials = {};
    this.ray = new THREE.Raycaster();
    this.ndc = new THREE.Vector2();
    this.anim = null;
    this.running = false;
    this.dirty = true;
    this.lastRayMs = 0;
    this.inset = 0; this.insetTarget = 0;   // px on the right covered by the info panel (desktop)
    this.insetB = 0;                          // px at the bottom covered by the info sheet (phone)
    this.fov0 = this.camera.fov;
    this.frameTimes = [];

    this._resize = this.resize.bind(this);
    new ResizeObserver(this._resize).observe(container);
    this.resize();
    this.canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.dispatchEvent(new Event('contextlost')); });
  }

  material(kind, state) {
    const key = kind + ':' + state;
    if (this.materials[key]) return this.materials[key];
    const base = KIND_COLOR[kind] ?? KIND_COLOR.bone;
    const p = { color: base, roughness: kind === 'tooth' ? 0.35 : 0.72, metalness: 0 };
    if (state === 'selected') Object.assign(p, { color: SELECT_COLOR, emissive: 0x0b2a5c, roughness: 0.5 });
    if (state === 'hover') Object.assign(p, { color: HOVER_COLOR, emissive: 0x3a2500, roughness: 0.55 });
    if (state === 'faded') Object.assign(p, { transparent: true, opacity: 0.14, depthWrite: false });
    if (state === 'selfaded') Object.assign(p, { color: SELECT_COLOR, emissive: 0x0b2a5c, transparent: true, opacity: 0.38, depthWrite: false });
    if (state === 'correct') Object.assign(p, { color: 0x2fb36d, emissive: 0x08351f });
    return (this.materials[key] = new THREE.MeshStandardMaterial(p));
  }

  async load(urls, structures, onProgress) {
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    const done = new Array(urls.length).fill(0), total = new Array(urls.length).fill(0);
    const gltfs = await Promise.all(urls.map((u, i) => loader.loadAsync(u, e => {
      done[i] = e.loaded; total[i] = e.total || 0;
      const t = total.reduce((a, b) => a + b, 0);
      if (onProgress && t) onProgress(done.reduce((a, b) => a + b, 0) / t);
    })));
    for (const g of gltfs) {
      g.scene.traverse(o => {
        if (!o.isMesh) return;
        // gltfpack -kn keeps the named bone node and puts the mesh on an unnamed child (research a1/a3)
        const id = o.userData.id || o.parent?.userData.id || o.parent?.name;
        const s = structures[id];
        if (!s) { console.warn('mesh without structure', id); return; }
        o.name = id;
        o.userData.id = id;
        o.userData.kind = s.kind;
        o.material = this.material(s.kind, 'base');
        this.meshes.push(o);
        this.byId.set(id, o);
      });
      this.scene.add(g.scene);
    }
    this.scene.updateMatrixWorld(true);
    for (const m of this.meshes) {
      m.geometry.computeBoundingSphere();
      m.userData.box = new THREE.Box3().setFromObject(m);
      m.userData.center = m.userData.box.getCenter(new THREE.Vector3());
    }
    this.requestRender();
  }

  setState(id, state) {
    const m = this.byId.get(id); if (!m) return;
    m.material = this.material(m.userData.kind, state);
    m.renderOrder = state === 'faded' || state === 'selfaded' ? 1 : 0;
  }

  resize() {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1;
    this.renderer.setSize(w, h, false);
    this.canvas.style.width = '100%'; this.canvas.style.height = '100%';
    this.applyInset();
    this.requestRender();
  }

  // Keep the scene centred in the part of the canvas not covered by the info panel: render a window of a wider
  // virtual view so the principal point moves left by inset/2 without changing scale (camera.setViewOffset).
  setInsetRight(px) {
    if (Math.abs(px - this.insetTarget) < 0.5) return;
    this.insetTarget = px;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { this.inset = px; this.applyInset(); }
    this.requestRender();
  }
  // Same for a bottom sheet: the principal point moves up by px/2; fov is widened so the scale stays the same.
  setInsetBottom(px) {
    if (Math.abs(px - this.insetB) < 0.5) return;
    this.insetB = px; this.applyInset(); this.requestRender();
  }
  applyInset() {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1, i = this.inset, b = this.insetB;
    this.camera.aspect = (w + i) / (h + b);
    this.camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(this.fov0) / 2) * (h + b) / h));
    if (i > 0.5 || b > 0.5) this.camera.setViewOffset(w + i, h + b, i, b, w, h); else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }

  // --- picking ----------------------------------------------------------------------------------------------
  pick(clientX, clientY, candidates) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((clientX - r.left) / r.width * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const t = performance.now();
    const hit = this.ray.intersectObjects(candidates, false)[0];
    this.lastRayMs = performance.now() - t;
    return hit ? hit.object.userData.id : null;
  }

  // A screen point on the mesh whose ray hits it first among `candidates` (null if hidden from this view).
  // Samples the most camera-facing triangles; also requires the canvas to be the top element at that point.
  clickablePoint(id, candidates, tries = 60) {
    const m = this.byId.get(id); if (!m) return null;
    const pos = m.geometry.attributes.position, idx = m.geometry.index, cam = this.camera.position;
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), t = new THREE.Vector3();
    const tri = (idx ? idx.count : pos.count) / 3, step = Math.max(1, Math.floor(tri / 3000)), cands = [];
    for (let k = 0; k < tri; k += step) {
      const i0 = idx ? idx.getX(3 * k) : 3 * k, i1 = idx ? idx.getX(3 * k + 1) : 3 * k + 1, i2 = idx ? idx.getX(3 * k + 2) : 3 * k + 2;
      a.fromBufferAttribute(pos, i0).applyMatrix4(m.matrixWorld);
      b.fromBufferAttribute(pos, i1).applyMatrix4(m.matrixWorld);
      c.fromBufferAttribute(pos, i2).applyMatrix4(m.matrixWorld);
      n.subVectors(c, b).cross(t.subVectors(a, b));
      const area = n.length(); if (area === 0) continue;
      const centroid = a.clone().add(b).add(c).multiplyScalar(1 / 3);
      const facing = Math.abs(n.dot(t.subVectors(cam, centroid).normalize())) / area;
      cands.push({ p: centroid, s: area * facing * facing });
    }
    cands.sort((x, y) => y.s - x.s);
    for (const { p } of cands.slice(0, tries)) {
      const s = this.screenOf(p);
      if (document.elementFromPoint(s.x, s.y) !== this.canvas) continue;
      if (this.pick(s.x, s.y, candidates) === id) return [s.x, s.y];
    }
    return null;
  }

  // --- camera -----------------------------------------------------------------------------------------------
  frame(ids, { direction = null, instant = false, minRadius = 0 } = {}) {
    const box = new THREE.Box3();
    for (const id of ids) { const m = this.byId.get(id); if (m) box.union(m.userData.box); }
    if (box.isEmpty()) return;
    const center = box.getCenter(new THREE.Vector3());
    const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, minRadius, 0.01);
    const h = this.container.clientHeight || 1, fh = Math.max(h * 0.2, h - this.insetB);   // free height above a sheet
    const vfov = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(this.fov0) / 2) * fh / h);
    const free = (this.container.clientWidth - this.insetTarget) / fh;
    const hfov = 2 * Math.atan(Math.tan(vfov / 2) * Math.max(0.2, free));
    const dist = radius / Math.sin(Math.min(vfov, hfov) / 2) * 1.04;
    const dir = direction
      ? direction.clone().normalize()
      : this.camera.position.clone().sub(this.controls.target).normalize();
    if (!isFinite(dir.x) || dir.lengthSq() === 0) dir.set(0, 0.12, 1).normalize();
    this.flyTo(center.clone().add(dir.multiplyScalar(dist)), center, instant);
  }

  flyTo(pos, target, instant) {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (instant || reduce) {
      this.anim = null;
      this.camera.position.copy(pos); this.controls.target.copy(target); this.controls.update();
      this.requestRender(); return;
    }
    this.anim = { t0: performance.now(), ms: 520, p0: this.camera.position.clone(), p1: pos, q0: this.controls.target.clone(), q1: target };
    this.requestRender();
  }

  // Pan (no rotation or zoom) so the orbit/zoom pivot is the bone's centre: scrolling then zooms into that bone.
  focus(id) {
    const m = this.byId.get(id); if (!m) return;
    const d = m.userData.center.clone().sub(this.anim ? this.anim.q1 : this.controls.target);
    const pos = (this.anim ? this.anim.p1 : this.camera.position).clone().add(d);
    this.flyTo(pos, m.userData.center.clone());
  }

  // Front of the body is +Z (Blender -Y anterior becomes glTF +Z); subject's left is +X.
  static VIEWS = {
    front: new THREE.Vector3(0, 0.12, 1), back: new THREE.Vector3(0, 0.12, -1),
    left: new THREE.Vector3(1, 0.1, 0), right: new THREE.Vector3(-1, 0.1, 0),
    top: new THREE.Vector3(0, 1, 0.0001), bottom: new THREE.Vector3(0, -1, 0.0001),
  };

  screenOf(point) {
    const p = point.clone().project(this.camera);
    const r = this.canvas.getBoundingClientRect();
    return { x: r.left + (p.x + 1) / 2 * r.width, y: r.top + (1 - p.y) / 2 * r.height, behind: p.z > 1 };
  }

  // --- render loop (renders only when something changed; saves phone battery) --------------------------------
  requestRender() {
    this.dirty = true;
    if (!this.running) { this.running = true; requestAnimationFrame(this._tick ??= this.tick.bind(this)); }
  }

  tick(now) {
    let moving = false;
    if (this.inset !== this.insetTarget) {
      const d = this.insetTarget - this.inset;
      this.inset = Math.abs(d) < 1 ? this.insetTarget : this.inset + d * 0.25;
      this.applyInset(); moving = true;
    }
    if (this.anim) {
      const a = this.anim, k = Math.min(1, (now - a.t0) / a.ms), e = 1 - Math.pow(1 - k, 3);
      this.camera.position.lerpVectors(a.p0, a.p1, e);
      this.controls.target.lerpVectors(a.q0, a.q1, e);
      if (k >= 1) this.anim = null;
      moving = true;
    }
    const changed = this.controls.update();
    if (changed || moving || this.dirty) {
      const t = performance.now();
      this.renderer.render(this.scene, this.camera);
      this.frameTimes.push(t); if (this.frameTimes.length > 120) this.frameTimes.shift();
      this.dirty = false;
      this.dispatchEvent(new Event('render'));
    }
    if (changed || moving || this.dirty) requestAnimationFrame(this._tick);
    else this.running = false;
  }

  fps() {
    const f = this.frameTimes; if (f.length < 2) return 0;
    return (f.length - 1) * 1000 / (f[f.length - 1] - f[0]);
  }
}
