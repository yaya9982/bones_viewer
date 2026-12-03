// Three.js scene: loads the skeleton GLBs, owns materials, picking, camera framing and on-demand rendering.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const KIND_COLOR = { bone: 0xe6dcc4, tooth: 0xf3efe6, cartilage: 0x9fb4c4, disc: 0x93a9bb };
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
    m.renderOrder = state === 'faded' ? 1 : 0;
  }

  resize() {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1;
    this.renderer.setSize(w, h, false);
    this.canvas.style.width = '100%'; this.canvas.style.height = '100%';
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
    this.requestRender();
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

  // --- camera -----------------------------------------------------------------------------------------------
  frame(ids, { direction = null, instant = false, minRadius = 0 } = {}) {
    const box = new THREE.Box3();
    for (const id of ids) { const m = this.byId.get(id); if (m) box.union(m.userData.box); }
    if (box.isEmpty()) return;
    const center = box.getCenter(new THREE.Vector3());
    const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, minRadius, 0.01);
    const vfov = THREE.MathUtils.degToRad(this.camera.fov);
    const hfov = 2 * Math.atan(Math.tan(vfov / 2) * this.camera.aspect);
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
