// Front end: runs the week (baseline, then every Monday move), loads the Blender GLB and replays the
// log in three.js. Every frame is a pure function of the clock, so play, pause, speed and jumps
// are exact.
import * as THREE from 'three';
import { MapControls } from 'three/addons/controls/MapControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Line2 } from 'three/addons/lines/Line2.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { runWeek, movesOf, sampleHist, TICK } from './model.js';
import { WEEK, T, dist } from './core.js';
import { buildPeople, personAt } from './people.js';
import * as S from './scenario.js';
import { initUI } from './ui.js';

const FLOOR = 0.3, ROADY = 0.13, OUTY = 0.17;
const BASE_RATE = WEEK / 300;                      // normal speed: the week in five minutes
const SPEEDS = { slow: 0.2, normal: 1, fast: 4 };
const START_T = T(0, 6);                           // open in daylight, at the first shift
const isTouch = matchMedia('(pointer: coarse)').matches;
const $ = (id) => document.getElementById(id);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const smooth = (u) => u * u * (3 - 2 * u);

export const ST = {
  t: START_T, playing: true, speed: 'normal', scen: 'base', logs: {}, layout: null, sel: null, hidden: false,
  ao: !isTouch, real: 0, ready: false,
};
window.SIM_STATE = ST;

// ------------------------------------------------------------------ boot
async function boot() {
  const layout = window.SIM_LAYOUT || await (await fetch('../build/layout.json')).json();
  ST.layout = layout;
  setLoading('Running the week…');
  await frame();
  const t0 = performance.now();
  ST.logs.base = prepLog(runWeek(layout, { whatIf: false }));
  ST.simMs = performance.now() - t0;
  setLoading('Loading the 3D assets…');
  await frame();
  const glb = await loadGLB();
  setLoading('Building the board…');
  await frame();
  buildScene(layout, glb);
  ST.people = buildPeople(layout);
  ST.ui = initUI(ST, api);
  applyViewOffset();
  resetCamera();
  ST.ready = true;
  $('loading').hidden = true;
  requestAnimationFrame(loop);
  // every Monday move runs on top of the baseline; ST.logs.whatif is the chosen one (the default first)
  if (S.WHAT_IF) setTimeout(() => {
    ST.moveLogs = {};
    for (const mv of movesOf(S)) ST.moveLogs[mv.id] = prepLog(runWeek(layout, { whatIf: true, move: mv }));
    ST.moveId = S.WHAT_IF.id;
    ST.logs.whatif = ST.moveLogs[ST.moveId];
    ST.ui.whatIfReady();
  }, 400);
}
const frame = () => new Promise((r) => setTimeout(r, 30));     // yield so the loading text paints (rAF stalls in hidden tabs)
function setLoading(m) { const el = $('loading-msg'); if (el) el.textContent = m; $('loading').classList.remove('err'); }   // a late boot clears the guard's message

async function loadGLB() {
  let buf;
  if (window.SIM_GLB) {
    const bin = atob(window.SIM_GLB);
    const u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    buf = u8.buffer;
  } else buf = await (await fetch('../build/world.glb')).arrayBuffer();
  return new Promise((res, rej) => new GLTFLoader().parse(buf, '', res, rej));
}

function prepLog(L) {
  for (const tr of L.trucks) {
    tr.segs.sort((a, b) => a.t0 - b.t0);
    tr.ts = tr.segs.length ? tr.segs[0].t0 : Infinity;
    const last = tr.segs[tr.segs.length - 1];
    tr.te = tr.gone ?? (last ? last.t1 : -Infinity);
    tr._i = 0;
  }
  for (const lf of L.lifts) { lf.segs.sort((a, b) => a.t0 - b.t0); lf._i = 0; }
  return L;
}
export const kAt = (L, key, t) => L.k[key][clamp(Math.floor(t / TICK), 0, L.nT - 1)];

// ------------------------------------------------------------------ three.js scene
let renderer, scene, camera, controls, composer, gtao, sun, hemi, moon;
const PROTO = {};
const IM = {};
const matVC = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.86, metalness: 0, flatShading: true });
const matGround = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0, flatShading: true });
const matGlass = new THREE.MeshStandardMaterial({ color: 0xd2e8f5, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide });
const matRoof = new THREE.MeshStandardMaterial({ color: 0xdcecf7, roughness: 0.1, metalness: 0, transparent: true, opacity: 0.045, depthWrite: false, side: THREE.DoubleSide });
const lightMat = new THREE.MeshBasicMaterial({ toneMapped: false });
const STATIC = {};
let siteGlow = [], lampGlow, zoneMeshes = {}, pings = [], selRing, BOARD_C = [0, 0];

const pileLoadOf = {};       // pile id -> load prototype
function pileLoad(p) {
  if (pileLoadOf[p.id]) return pileLoadOf[p.id];
  let ld = 'load_cases';
  if (S.MATERIALS[p.material]) ld = S.MATERIALS[p.material].load;
  else if (p.load) ld = p.load;
  return (pileLoadOf[p.id] = PROTO[ld] ? ld : 'load_generic');
}

function buildScene(layout, glb) {
  const canvas = $('c');
  const B = layout.board;
  BOARD_C = [(B[0] + B[2]) / 2, (B[1] + B[3]) / 2];
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, isTouch ? 1.5 : 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.NeutralToneMapping;
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe7edf2);
  camera = new THREE.PerspectiveCamera(34, 1, 2, 4200);
  camera.layers.enable(1);

  hemi = new THREE.HemisphereLight(0xe1ebf6, 0xa9b48f, 1.0);
  scene.add(hemi);
  sun = new THREE.DirectionalLight(0xfff3e2, 2.6);
  sun.castShadow = true;
  const sm = isTouch ? 2048 : 4096;
  sun.shadow.mapSize.set(sm, sm);
  const half = Math.max(B[2] - B[0], B[3] - B[1]) * 0.68;
  Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 20, far: 1800 });
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.5;
  sun.target.position.set(BOARD_C[0], 0, BOARD_C[1]);
  scene.add(sun, sun.target);
  moon = new THREE.DirectionalLight(0x9db5ff, 0.0);
  moon.position.set(BOARD_C[0] - 400, 500, BOARD_C[1] + 300); moon.target.position.set(BOARD_C[0], 0, BOARD_C[1]);
  scene.add(moon, moon.target);

  // static world + prototypes from the Blender GLB
  glb.scene.updateMatrixWorld(true);
  glb.scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    if (!g.attributes.normal) g.computeVertexNormals();
    if (o.name.startsWith('P_')) { PROTO[o.name.slice(2)] = g; return; }
    let m = matVC;
    if (o.name === 'W_glass') m = matGlass;
    else if (o.name === 'W_roofglass') m = matRoof;
    else if (o.name === 'W_ground' || o.name === 'W_roads' || o.name === 'W_pads') m = matGround;
    const mesh = new THREE.Mesh(g, m);
    mesh.name = o.name;
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(o.matrixWorld);
    mesh.receiveShadow = true;
    mesh.castShadow = !['W_ground', 'W_roads', 'W_pads', 'W_glass', 'W_roofglass'].includes(o.name);
    if (m === matGlass || m === matRoof) mesh.layers.set(1);   // layer 1 is skipped by the AO pass
    STATIC[o.name] = mesh;
    scene.add(mesh);
  });

  // static instanced props
  const trees = layout.scenery.trees;
  staticIM('tree', trees.filter((t) => t[0] === 'tree').map((t) => [t[1], 0, t[2], t[3], t[4]]));
  staticIM('pine', trees.filter((t) => t[0] === 'pine').map((t) => [t[1], 0, t[2], t[3], t[4]]));
  staticIM('lamp', layout.scenery.lamps.map((l) => [l[1], 0, l[2], 0, 1]), { cast: false });
  const booths = [], racks = [], tables = [], lines = {};
  for (const s of layout.sites) {
    for (const p of s.props) if (p[0] === 'booth') booths.push([p[1], OUTY, p[2], p[3], 1]);
    for (const rk of s.racks) for (let b = 0; b < rk.bays; b++) racks.push([rk.rect[0] + 2.7 * b, FLOOR, rk.rect[1], 0, 1]);
    for (const tb of s.tables) tables.push([tb.rect[0], FLOOR, (tb.rect[1] + tb.rect[3]) / 2, 0, (tb.rect[2] - tb.rect[0]) / 14]);
    for (const L of s.lines) (lines[L.proto] = lines[L.proto] || []).push([L.from[0], FLOOR, L.from[1], 0, 1]);
  }
  staticIM('booth', booths);
  staticIM('rack_bay', racks);
  staticIM('table_work', tables);
  for (const [k, v] of Object.entries(lines)) STATIC['lines_' + k] = staticIM(k, v);
  ST.lineInst = lines;

  // dynamic instanced meshes
  IM.tractor = dynIM('tractor', 260, { color: true });
  IM.trailer_dry = dynIM('trailer_dry', 260, { color: true });
  IM.trailer_reefer = dynIM('trailer_reefer', 160, { color: true });
  IM.forklift = dynIM('forklift', 120);
  IM.person_plant = dynIM('person_plant', 420);
  IM.person_plant2 = dynIM('person_plant2', 420);
  IM.person_wh = dynIM('person_wh', 200);
  IM.car = dynIM('car', 1500, { color: true });
  const cap = {};
  for (const s of layout.sites) {
    for (const p of s.piles) cap[pileLoad(p)] = (cap[pileLoad(p)] || 0) + p.slots.length;
    if (s.rackSlots) cap.load_cases = (cap.load_cases || 0) + s.rackSlots.length;
  }
  for (const k of Object.keys(PROTO)) if (k.startsWith('load_')) IM[k] = dynIM(k, (cap[k] || 0) + 80);
  const bitG = new THREE.BoxGeometry(0.42, 0.22, 0.42);
  IM.bits = new THREE.InstancedMesh(bitG, new THREE.MeshStandardMaterial({ roughness: 0.6, metalness: 0 }), 500);
  IM.bits.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(500 * 3).fill(1), 3);
  IM.bits.count = 0; IM.bits.frustumCulled = false; IM.bits.castShadow = false;
  scene.add(IM.bits);
  IM.lights = new THREE.InstancedMesh(new THREE.BoxGeometry(0.36, 0.5, 0.36), lightMat, 80);
  IM.lights.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(80 * 3).fill(1), 3);
  IM.lights.count = 0; IM.lights.frustumCulled = false;
  scene.add(IM.lights);

  // zones (status decals), building night glow, lamp glow, pings, lanes, selection ring
  for (const s of layout.sites) for (const z of s.zones) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(z.rect[2] - z.rect[0], z.rect[3] - z.rect[1]), new THREE.MeshBasicMaterial({ color: 0x2f9e62, transparent: true, opacity: 0.15, depthWrite: false, toneMapped: false }));
    m.rotation.x = -Math.PI / 2;
    m.position.set((z.rect[0] + z.rect[2]) / 2, FLOOR + 0.08, (z.rect[1] + z.rect[3]) / 2);
    m.layers.set(1); m.renderOrder = 2;
    scene.add(m);
    zoneMeshes[z.id] = m;
  }
  const glowTex = radialTexture();
  for (const s of layout.sites) for (const b of s.buildings) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(b.rect[2] - b.rect[0] - 1, b.rect[3] - b.rect[1] - 1), new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    m.rotation.x = -Math.PI / 2;
    m.position.set((b.rect[0] + b.rect[2]) / 2, FLOOR + 0.06, (b.rect[1] + b.rect[3]) / 2);
    m.layers.set(1);
    scene.add(m);
    siteGlow.push(m);
  }
  {
    const pos = [];
    for (const l of layout.scenery.lamps) pos.push(l[1] + 1.55, 5.9, l[2]);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    lampGlow = new THREE.Points(g, new THREE.PointsMaterial({ size: 9, map: glowTex, color: 0xffd28a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true, toneMapped: false }));
    lampGlow.layers.set(1);
    scene.add(lampGlow);
  }
  // where a plan or a PO lands on the board: a blue ring (the planning files themselves are 2D)
  for (let i = 0; i < 16; i++) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.86, 1.0, 64), new THREE.MeshBasicMaterial({ color: 0x3b82f6, transparent: true, opacity: 0, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.visible = false; m.layers.set(1); m.renderOrder = 4;
    scene.add(m); pings.push(m);
  }
  buildLanes();
  selRing = new THREE.Mesh(new THREE.RingGeometry(1.7, 2.2, 40), new THREE.MeshBasicMaterial({ color: 0x2f7df6, transparent: true, opacity: 0.9, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
  selRing.rotation.x = -Math.PI / 2; selRing.visible = false; selRing.layers.set(1); selRing.renderOrder = 5;
  scene.add(selRing);

  controls = new MapControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.08;
  controls.screenSpacePanning = false;
  controls.minDistance = 30; controls.maxDistance = 2600;      // a low max distance silently caps the wide fit
  controls.maxPolarAngle = 1.2; controls.minPolarAngle = 0.12;
  controls.zoomSpeed = 1.1;
  resetCamera();
  setupComposer();
  addEventListener('resize', onResize);
  onResize();
  setupPicking(canvas);
}

function staticIM(name, list, o = {}) {
  const g = PROTO[name];
  if (!g || !list.length) return null;
  const im = new THREE.InstancedMesh(g, matVC, list.length);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), sc = new THREE.Vector3();
  list.forEach((it, i) => {
    q.setFromEuler(e.set(0, it[3], 0));
    m4.compose(v.set(it[0], it[1], it[2]), q, sc.set(it[4], it[4], it[4]));
    im.setMatrixAt(i, m4);
  });
  im.castShadow = o.cast ?? true; im.receiveShadow = true;
  im.computeBoundingSphere();
  im.userData.kind = name;
  scene.add(im);
  return im;
}
function dynIM(name, cap, o = {}) {
  const g = PROTO[name];
  if (!g) { console.warn('missing prototype', name); return null; }
  const im = new THREE.InstancedMesh(g, matVC, cap);
  im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  if (o.color) { im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3).fill(1), 3); im.instanceColor.setUsage(THREE.DynamicDrawUsage); }
  im.count = 0; im.frustumCulled = false; im.castShadow = true; im.receiveShadow = true;
  im.userData = { kind: name, map: new Array(cap) };
  scene.add(im);
  return im;
}
function radialTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,0.75)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function setupComposer() {
  const rt = new THREE.WebGLRenderTarget(2, 2, { samples: 4, type: THREE.HalfFloatType });
  composer = new EffectComposer(renderer, rt);
  composer.addPass(new RenderPass(scene, camera));
  gtao = new GTAOPass(scene, camera, 2, 2);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = 0.9;
  try {
    gtao.updateGtaoMaterial({ radius: 3.2, distanceExponent: 1.4, thickness: 2.0, scale: 1.15, samples: 12, distanceFallOff: 1, screenSpaceRadius: false });
    gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 5, rings: 2, samples: 12 });
  } catch (e) { /* older three: defaults */ }
  // glass, decals and lanes live on layer 1: hide them from the AO normal/depth pass
  const orig = gtao._renderOverride && gtao._renderOverride.bind(gtao);
  if (orig) gtao._renderOverride = (...a) => { camera.layers.disable(1); orig(...a); camera.layers.enable(1); };
  composer.addPass(gtao);
  composer.addPass(new OutputPass());
}
function onResize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  composer.setSize(w, h);
  if (gtao) gtao.setSize(w, h);
  applyViewOffset();
}
function freeArea() {
  // the part of the window not covered by the panels: the board is centred and fitted inside it
  const w = innerWidth, h = innerHeight;
  if (ST.hidden) return { x0: 0, x1: w, y0: 0, y1: h };
  const g = (id) => { const el = document.getElementById(id); return el ? el.getBoundingClientRect() : null; };
  const Lr = g('left'), Rr = g('right'), Br = g('bar');
  const phone = w <= 860;
  let x0 = 0, x1 = w, y0 = 0, y1 = Br && Br.height ? Br.top - 6 : h;
  if (!phone) { if (Lr && Lr.width) x0 = Lr.right + 6; if (Rr && Rr.width) x1 = Rr.left - 6; }
  else y0 = Math.max(Lr ? Lr.bottom : 0, Rr ? Rr.bottom : 0) + 4;
  if (x1 - x0 < 200) { x0 = 0; x1 = w; }
  if (y1 - y0 < 160) { y0 = 0; y1 = h; }
  return { x0, x1, y0, y1 };
}
function applyViewOffset() {
  const w = innerWidth, h = innerHeight;
  const f = freeArea();
  ST.free = f;
  camera.setViewOffset(w, h, -((f.x0 + f.x1) / 2 - w / 2), -((f.y0 + f.y1) / 2 - h / 2), w, h);
  camera.updateProjectionMatrix();
}
export function resetCamera() {
  const w = innerWidth, h = innerHeight;
  const f = ST.free || freeArea();
  const fw = Math.max(200, f.x1 - f.x0), fh = Math.max(160, f.y1 - f.y0);
  const lay = ST.layout, B = lay.board;
  const phoneLike = w <= 860 && h > w;
  let tx = BOARD_C[0], tz = BOARD_C[1] + 4, span = (B[2] - B[0]) * 1.12;
  if (phoneLike && lay.columns.length > 2) {
    // portrait phones start on the middle of the flow (make + distribute)
    const mid = lay.columns.slice(1, -1).map((c) => c.x);
    tx = (Math.min(...mid) + Math.max(...mid)) / 2;
    span = Math.max(...mid) - Math.min(...mid) + 190;
    tz = BOARD_C[1] + 10;
  }
  const fov = camera.fov * Math.PI / 180;
  const hfov = 2 * Math.atan(Math.tan(fov / 2) * (w / h));
  const dW = (span / 2) / Math.tan(hfov / 2) * (w / fw);
  const dH = (phoneLike ? 0 : (B[3] - B[1]) * 0.62 / 2) / Math.tan(fov / 2) * (h / fh);
  const d = Math.max(dW, dH);
  const pol = 0.72;
  camera.position.set(tx, d * Math.cos(pol), tz + d * Math.sin(pol));
  controls.target.set(tx, 0, tz);
  controls.update();
}

// ------------------------------------------------------------------ matrices + motion along segments
function setTRS(im, i, x, y, z, yaw, s = 1) {
  const c = Math.cos(yaw) * s, sn = Math.sin(yaw) * s;
  const e = im.instanceMatrix.array, o = i * 16;
  e[o] = c; e[o + 1] = 0; e[o + 2] = -sn; e[o + 3] = 0;
  e[o + 4] = 0; e[o + 5] = s; e[o + 6] = 0; e[o + 7] = 0;
  e[o + 8] = sn; e[o + 9] = 0; e[o + 10] = c; e[o + 11] = 0;
  e[o + 12] = x; e[o + 13] = y; e[o + 14] = z; e[o + 15] = 1;
}
function setCol(im, i, r, g, b) { const a = im.instanceColor.array; a[i * 3] = r; a[i * 3 + 1] = g; a[i * 3 + 2] = b; }
function finish(im, n) { if (!im) return; im.count = n; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; }
const _p = { x: 0, z: 0, yaw: 0, moving: false };
function cumOf(seg) {
  if (seg.cum) return seg.cum;
  const c = [0];
  for (let i = 1; i < seg.pts.length; i++) c.push(c[i - 1] + dist(seg.pts[i - 1], seg.pts[i]));
  return (seg.cum = c);
}
function segAt(seg, t, out) {
  if (seg.at) { out.x = seg.at[0]; out.z = seg.at[1]; if (seg.yaw != null) out.yaw = seg.yaw; out.moving = false; return; }
  let u = seg.t1 > seg.t0 ? clamp((t - seg.t0) / (seg.t1 - seg.t0), 0, 1) : 1;
  if (seg.ease) u = smooth(u);
  const c = cumOf(seg), L = u * c[c.length - 1];
  let lo = 0, hi = c.length - 1;
  while (lo < hi - 1) { const m = (lo + hi) >> 1; if (c[m] <= L) lo = m; else hi = m; }
  const a = seg.pts[lo], b = seg.pts[hi] || a;
  const d = c[hi] - c[lo];
  const f = d > 1e-6 ? (L - c[lo]) / d : 0;
  out.x = a[0] + (b[0] - a[0]) * f; out.z = a[1] + (b[1] - a[1]) * f;
  const dx = b[0] - a[0], dz = b[1] - a[1];
  if (dx * dx + dz * dz > 1e-8) out.yaw = Math.atan2(-dz, dx) + (seg.rev ? Math.PI : 0);
  out.moving = u > 0 && u < 1;
}
function findSeg(segs, t, ent) {
  // last segment with t0 <= t: cached pointer, binary search after jumps
  let i = ent._i || 0;
  if (i >= segs.length || segs[i].t0 > t || (i + 1 < segs.length && segs[i + 1].t0 <= t)) {
    if (i < segs.length && segs[i].t0 <= t && i + 1 < segs.length && segs[i + 1].t0 <= t && (i + 2 >= segs.length || segs[i + 2].t0 > t)) i = i + 1;
    else {
      let lo = 0, hi = segs.length - 1;
      if (segs[0].t0 > t) { ent._i = 0; return -1; }
      while (lo < hi) { const m = (lo + hi + 1) >> 1; if (segs[m].t0 <= t) lo = m; else hi = m - 1; }
      i = lo;
    }
  }
  ent._i = i;
  return i;
}
function poseAt(ent, t, out) {
  const segs = ent.segs;
  if (!segs.length) return false;
  const i = findSeg(segs, t, ent);
  if (i < 0) return false;
  const s = segs[i];
  if (t <= s.t1 || s.at) segAt(s, Math.min(t, s.t1), out);
  else { segAt(s, s.t1, out); out.moving = false; }
  return true;
}
function smoothYaw(ent, yaw, t) {
  if (ent._yaw == null || Math.abs(t - ent._yt) > 20) { ent._yaw = yaw; ent._yt = t; return yaw; }
  let d = yaw - ent._yaw;
  while (d > Math.PI) d -= 2 * Math.PI;
  while (d < -Math.PI) d += 2 * Math.PI;
  ent._yaw += d * (1 - Math.exp(-Math.max(0, t - ent._yt) / 0.35)); ent._yt = t;
  return ent._yaw;
}

// ------------------------------------------------------------------ per-frame update
const TINT = { inbound: [1, 1, 1], transfer: [0.93, 0.91, 0.86], shuttle: [0.86, 0.95, 0.9], pickup: [0.84, 0.88, 0.94] };
const CAR_COL = [[0.78, 0.8, 0.83], [0.32, 0.36, 0.42], [0.9, 0.9, 0.88], [0.55, 0.62, 0.7], [0.72, 0.36, 0.32], [0.38, 0.47, 0.42], [0.86, 0.76, 0.56], [0.2, 0.22, 0.25]];
const STATE_COL = { run: [0.18, 0.85, 0.42], changeover: [1.0, 0.7, 0.1], starved: [1.0, 0.18, 0.15], down: [1.0, 0.18, 0.15], off: [0.35, 0.38, 0.42], idle: [0.35, 0.38, 0.42] };
const skuCol = {};
for (const [k, v] of Object.entries(S.SKUS)) { const c = new THREE.Color(v.color || '#c8a27a'); skuCol[k] = [c.r, c.g, c.b]; }
export function lineStateAt(line, t) {
  const s = line.states;
  if (!s.length || s[0][0] > t) return ['off', ''];
  let lo = 0, hi = s.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (s[m][0] <= t) lo = m; else hi = m - 1; }
  return [s[lo][1], s[lo][2], s[lo][0]];
}
export function runAt(line, t) {
  let r = line.runs[0];
  for (const x of line.runs) { if (x[0] <= t) r = x; else break; }
  return r;
}

function update(t) {
  const L = ST.logs[ST.scen];
  const layout = ST.layout;
  let nt = 0, nd = 0, nr = 0;
  const tm = IM.tractor.userData.map, dm = IM.trailer_dry.userData.map, rm = IM.trailer_reefer.userData.map;
  for (const tr of L.trucks) {
    if (t < tr.ts || t > tr.te) { tr._pos = null; continue; }
    if (!poseAt(tr, t, _p)) continue;
    const yaw = smoothYaw(tr, _p.yaw, t);
    const tint = TINT[tr.kind] || TINT.inbound;
    setTRS(IM.tractor, nt, _p.x, ROADY, _p.z, yaw); setCol(IM.tractor, nt, tint[0], tint[1], tint[2]); tm[nt] = tr; nt++;
    if (tr.reefer) { setTRS(IM.trailer_reefer, nr, _p.x, ROADY, _p.z, yaw); setCol(IM.trailer_reefer, nr, tint[0], tint[1], tint[2]); rm[nr] = tr; nr++; }
    else { setTRS(IM.trailer_dry, nd, _p.x, ROADY, _p.z, yaw); setCol(IM.trailer_dry, nd, tint[0], tint[1], tint[2]); dm[nd] = tr; nd++; }
    tr._pos = [_p.x, _p.z];
  }
  finish(IM.tractor, nt); finish(IM.trailer_dry, nd); finish(IM.trailer_reefer, nr);
  let nf = 0;
  const fm = IM.forklift.userData.map;
  const carried = [];
  for (const lf of L.lifts) {
    if (!poseAt(lf, t, _p)) continue;
    const yaw = smoothYaw(lf, _p.yaw, t);
    setTRS(IM.forklift, nf, _p.x, FLOOR, _p.z, yaw);
    fm[nf] = lf; nf++;
    lf._pos = [_p.x, _p.z];
    const s = lf.segs[lf._i];
    if (s && s.carry && t >= s.t0 && t <= s.t1 + 0.01) carried.push([s.carry, _p.x + Math.cos(yaw) * 1.45, _p.z - Math.sin(yaw) * 1.45, yaw, lf]);
  }
  finish(IM.forklift, nf);
  // stock piles, staging piles, racks, the pallet on a forklift's forks
  const pileMap = ST.pileMap || (ST.pileMap = Object.fromEntries(layout.sites.flatMap((s) => s.piles.map((p) => [p.id, p]))));
  for (const k of Object.keys(IM)) if (k.startsWith('load_') && IM[k]) IM[k]._n = 0;
  const put = (load, x, y, z, yaw, ref) => {
    const im = IM[load] || IM.load_generic;
    if (!im || im._n >= im.instanceMatrix.count) return;
    setTRS(im, im._n, x, y, z, yaw);
    im.userData.map[im._n] = ref;
    im._n++;
  };
  for (const [key, st] of Object.entries(L.stocks)) {
    const v = sampleHist(st.hist, t);
    let n = v > 1e-6 ? Math.ceil(v / st.perPallet - 1e-9) : 0;
    for (const pid of st.piles) {
      const p = pileMap[pid];
      if (!p) continue;
      const k = Math.min(n, p.slots.length);
      for (let i = 0; i < k; i++) { const sl = p.slots[i]; put(st.load, sl[0], FLOOR + sl[1], sl[2], 0, { kind: 'stock', key, pile: pid }); }
      n -= k;
      if (n <= 0) break;
    }
  }
  for (const [pid, pc] of Object.entries(L.piles)) {
    const p = pileMap[pid];
    if (!p) continue;
    const n = Math.min(p.slots.length, Math.max(0, Math.round(sampleHist(pc.hist, t))));
    const ld = pileLoad(p);
    for (let i = 0; i < n; i++) { const sl = p.slots[i]; put(ld, sl[0], FLOOR + sl[1], sl[2], 0, { kind: 'pile', pile: pid }); }
  }
  for (const s of layout.sites) if (s.rackSlots && L.racks[s.id]) {
    const n = Math.min(s.rackSlots.length, Math.round(sampleHist(L.racks[s.id].hist, t)));
    for (let i = 0; i < n; i++) { const sl = s.rackSlots[i].p; put('load_cases', sl[0], FLOOR + sl[1], sl[2], 0, { kind: 'rack', site: s.id }); }
  }
  for (const [load, x, z, yaw, lf] of carried) put(load, x, FLOOR + 0.22, z, yaw, { kind: 'carried', lift: lf.id });
  for (const k of Object.keys(IM)) if (k.startsWith('load_') && IM[k]) finish(IM[k], IM[k]._n);
  // lines: stack lights + product moving on the belts
  let nl = 0, nb = 0;
  const phase = (t * 0.9) % 1;
  for (const s of layout.sites) for (const ln of s.lines) {
    const line = L.lines[ln.id];
    if (!line) continue;
    const [st] = lineStateAt(line, t);
    line._st = st;
    const c = STATE_COL[st] || STATE_COL.off;
    setTRS(IM.lights, nl, ln.light[0], FLOOR + ln.light[1], ln.light[2], 0);
    setCol(IM.lights, nl, c[0], c[1], c[2]);
    nl++;
    if (st === 'run' && nb < 490) {
      const run = runAt(line, t);
      const fc = (run && skuCol[run[1]]) || [0.8, 0.65, 0.45];
      const x0 = ln.from[0] + 3.6, x1 = ln.to[0] - 2.4, len = x1 - x0;
      for (let k = 0; k < 10; k++) {
        const u = (k / 10 + phase) % 1;
        setTRS(IM.bits, nb, x0 + u * len, FLOOR + 0.97, ln.from[1], 0);
        setCol(IM.bits, nb, fc[0], fc[1], fc[2]);
        nb++;
      }
    }
  }
  finish(IM.lights, nl); finish(IM.bits, nb);
  // people + their cars
  const P = ST.people;
  const pc = { person_plant: 0, person_plant2: 0, person_wh: 0 };
  const out = { x: 0, z: 0, yaw: 0, state: '' };
  for (let i = 0; i < P.people.length; i++) {
    const p = P.people[i];
    if (t < p.t0 - 20 || t > p.t1 + 15) continue;
    if (!personAt(p, t, out)) continue;
    const im = IM[p.variant];
    const k = pc[p.variant]++;
    if (k >= im.instanceMatrix.count) continue;
    let y = out.state === 'work' ? FLOOR : FLOOR - 0.08;
    let yaw = out.yaw;
    if (out.state === 'work') {
      const ls = p.line ? (L.lines[p.line] && L.lines[p.line]._st) : 'run';
      if (ls === 'run' || ls === 'changeover' || !p.line) { y += Math.abs(Math.sin(ST.real * 5.2 + i)) * 0.06; yaw += Math.sin(ST.real * 1.7 + i) * 0.25; }
    }
    setTRS(im, k, out.x, y, out.z, yaw);
    im.userData.map[k] = p;
  }
  for (const k of Object.keys(pc)) finish(IM[k], pc[k]);
  let nc = 0;
  for (const c of P.cars) {
    if (t < c.t0 || t > c.t1) continue;
    setTRS(IM.car, nc, c.x, 0.18, c.z, c.yaw);
    const col = CAR_COL[c.c];
    setCol(IM.car, nc, col[0], col[1], col[2]);
    if (++nc >= 1500) break;
  }
  finish(IM.car, nc);
  const ti = clamp(Math.floor(t / TICK), 0, L.nT - 1);
  for (const [zid, m] of Object.entries(zoneMeshes)) {
    const st = L.zones[zid] ? L.zones[zid].st[ti] : 0;
    m.material.color.setHex(st === 2 ? 0xd64535 : st === 1 ? 0xe0a21a : 0x2f9e62);
    m.material.opacity = st === 2 ? 0.30 + 0.12 * Math.sin(ST.real * 4) : st === 1 ? 0.26 : 0.10;
  }
  let np = 0;
  for (const p of L.pulses) {
    if (np >= pings.length || t < p.t0 || t > p.t1 || !p.to.startsWith('site:')) continue;
    const c = api.siteCenter(p.to.slice(5));
    if (!c) continue;
    const u = (t - p.t0) / (p.t1 - p.t0);
    const m = pings[np++];
    const ph = (u * 2.2) % 1;
    m.position.set(c[0], 0.6, c[1]);
    m.scale.setScalar(6 + ph * (p.kind === 'to' ? 18 : 30));
    m.material.opacity = (1 - ph) * (p.kind === 'to' ? 0.45 : 0.85);
    m.visible = true;
  }
  for (let i = np; i < pings.length; i++) pings[i].visible = false;
  dayLight(t);
  updLanes(L, t);
}

// ------------------------------------------------------------------ goods lanes: solid = confirmed, dashed = not
const lanes = {};
const LANE_DAY = new THREE.Color(0x2b3340), LANE_NIGHT = new THREE.Color(0xa9b6c8);
function laneAnchor(key) {
  const s = ST.layout.sites.find((x) => x.id === key);
  return s ? [(s.campus[0] + s.campus[2]) / 2, (s.campus[1] + s.campus[3]) / 2] : null;
}
function buildLanes() {
  const keys = new Map();
  for (const tr of ST.logs.base.trucks) { const k = tr.from + '>' + tr.to; if (!keys.has(k)) keys.set(k, tr); }
  for (const [k, tr] of keys) {
    const [a, b] = k.split('>');
    if (a === b) continue;
    const A = laneAnchor(a), B = laneAnchor(b);
    if (!A || !B) continue;
    const pa = new THREE.Vector3(A[0], 3.5, A[1]), pb = new THREE.Vector3(B[0], 3.5, B[1]);
    const mid = pa.clone().add(pb).multiplyScalar(0.5);
    mid.y += 5 + pa.distanceTo(pb) * 0.06;
    const g = new LineGeometry();
    g.setPositions(new THREE.QuadraticBezierCurve3(pa, mid, pb).getPoints(40).flatMap((p) => [p.x, p.y, p.z]));
    // screen-space lines (2-3 px): a 1 px WebGL line disappears at the overview distance
    const mat = new LineMaterial({ color: 0x2b3340, linewidth: 2.2, transparent: true, opacity: 0.5, depthWrite: false, dashed: !tr.solid, dashSize: 4, gapSize: 3 });
    const line = new Line2(g, mat);
    if (!tr.solid) line.computeLineDistances();
    line.layers.set(1);
    line.visible = false;
    scene.add(line);
    lanes[k] = { line, solid: tr.solid };
  }
}
function laneFocus(L) {
  const sel = ST.sel;
  if (!sel) return null;
  if (sel.type === 'truck') { const tr = L.trucks.find((x) => x.id === sel.id); return tr ? new Set([tr.from + '>' + tr.to]) : null; }
  let site = null;
  if (sel.type === 'site') site = sel.id;
  else if (sel.type === 'zone' && L.zones[sel.id]) site = L.zones[sel.id].def.site;
  else if (sel.type === 'line' && L.lines[sel.id]) site = L.lines[sel.id].site;
  else if (sel.type === 'stock' && L.stocks[sel.key]) site = L.stocks[sel.key].site;
  if (!site) return null;
  const out = new Set();
  for (const k of Object.keys(lanes)) { const [a, b] = k.split('>'); if (a === site || b === site) out.add(k); }
  return out;
}
function updLanes(L, t) {
  const night = ST.night || 0;
  const focus = laneFocus(L);
  const busy = {};
  if (focus || ST.showLanes) for (const tr of L.trucks) if (tr.departed != null && t >= tr.departed && tr.arrived != null && t <= tr.arrived) busy[tr.from + '>' + tr.to] = 1;
  for (const [k, ln] of Object.entries(lanes)) {
    const sel = focus && focus.has(k);
    const on = ST.showLanes || sel || ln.solid;          // lanes the materials confirm always show, thin
    ln.line.visible = !!on;
    if (!on) continue;
    const quiet = !ST.showLanes && !sel;
    ln.line.material.color.copy(LANE_DAY).lerp(LANE_NIGHT, night);
    ln.line.material.opacity = busy[k] ? 0.95 : sel ? 0.7 : quiet ? 0.3 : 0.45;
    ln.line.material.linewidth = busy[k] ? 3.2 : quiet ? 1.3 : 2.2;
  }
}

// ------------------------------------------------------------------ day and night (nights stay readable)
const C_DAY = new THREE.Color(0xe6edf2), C_DUSK = new THREE.Color(0xf0cfb4), C_NIGHT = new THREE.Color(0x1e2b42);
const _c = new THREE.Color();
export function nightOf(t) {
  const h = ((t / 60) % 24 + 24) % 24;
  const rise = 6.4, set = 19.6;
  if (h > rise + 0.8 && h < set - 0.8) return 0;
  if (h < rise - 0.6 || h > set + 0.6) return 1;
  if (h <= rise + 0.8) return clamp((rise + 0.8 - h) / 1.4, 0, 1);
  return clamp((h - (set - 0.8)) / 1.4, 0, 1);
}
function dayLight(t) {
  const h = ((t / 60) % 24 + 24) % 24;
  const night = nightOf(t);
  const df = clamp((h - 6.4) / (19.6 - 6.4), 0, 1);
  const elev = Math.sin(df * Math.PI) * 1.05 + 0.08;
  const az = THREE.MathUtils.lerp(-1.9, 1.9, df);
  const R = 700;
  sun.position.set(BOARD_C[0] + Math.sin(az) * Math.cos(elev) * R, Math.sin(elev) * R + 60, BOARD_C[1] + Math.cos(az) * Math.cos(elev) * R * 0.55 + 260);
  sun.intensity = 2.7 * (1 - night);
  sun.color.setHSL(0.09, 0.55 - 0.4 * (1 - Math.abs(df - 0.5) * 2), 0.92);
  hemi.intensity = 1.05 - night * 0.52;
  hemi.color.setHex(night > 0.5 ? 0x8ea4d6 : 0xe1ebf6);
  hemi.groundColor.setHex(night > 0.5 ? 0x2a3326 : 0xa9b48f);
  moon.intensity = night * 0.8;
  const dusk = Math.max(0, 1 - Math.abs(night - 0.5) * 2) * (h > 12 ? 1 : 0.8);
  _c.copy(C_DAY).lerp(C_NIGHT, night).lerp(C_DUSK, dusk * 0.55);
  scene.background.copy(_c);
  for (const g of siteGlow) g.material.opacity = night * 0.22;
  lampGlow.material.opacity = night * 0.95;
  renderer.toneMappingExposure = 1.0 + night * 0.18;
  ST.night = night;
}

// ------------------------------------------------------------------ main loop
let lastNow = performance.now();
function loop(now) {
  const dt = Math.min(0.1, (now - lastNow) / 1000);
  lastNow = now;
  ST.real += dt;
  if (ST.playing) {
    ST.t += dt * BASE_RATE * SPEEDS[ST.speed];
    if (ST.t >= WEEK) { ST.t = WEEK; ST.playing = false; ST.ui && ST.ui.ended(); }
  }
  controls.update();
  const p0 = performance.now();
  update(ST.t);
  const p1 = performance.now();
  if (ST.sel) followSel();
  if (ST.ao) composer.render(dt); else renderer.render(scene, camera);
  const p2 = performance.now();
  ST.ui.frame(ST.t, camera, renderer);
  ST.perf = { update: p1 - p0, render: p2 - p1, ui: performance.now() - p2 };
  requestAnimationFrame(loop);
}

// ------------------------------------------------------------------ picking: tap anything to inspect it
const ray = new THREE.Raycaster();
const _v2 = new THREE.Vector2();
function setupPicking(canvas) {
  let down = null;
  canvas.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY, performance.now()]; });
  canvas.addEventListener('pointerup', (e) => {
    if (!down) return;
    if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 7 && performance.now() - down[2] < 600) pick(e.clientX, e.clientY);
    down = null;
  });
}
function pick(x, y) {
  _v2.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
  ray.setFromCamera(_v2, camera);
  const dyn = [IM.tractor, IM.trailer_dry, IM.trailer_reefer, IM.forklift, IM.person_plant, IM.person_plant2, IM.person_wh];
  for (const k of Object.keys(IM)) if (k.startsWith('load_')) dyn.push(IM[k]);
  for (const im of dyn) if (im && im.count) im.computeBoundingSphere();
  const statics = Object.entries(STATIC).filter(([k]) => k.startsWith('lines_')).map(([, v]) => v);
  const hits = ray.intersectObjects([...dyn.filter(Boolean), ...statics, STATIC.W_struct, STATIC.W_ground, STATIC.W_pads, STATIC.W_roads].filter(Boolean), false);
  if (!hits.length) { select(null); return; }
  const h = hits[0], o = h.object;
  if (o.isInstancedMesh && o.userData.map) {
    const ref = o.userData.map[h.instanceId];
    if (ref) {
      const k = o.userData.kind;
      if (k === 'tractor' || k.startsWith('trailer')) return select({ type: 'truck', id: ref.id });
      if (k === 'forklift') return select({ type: 'lift', id: ref.id });
      if (k.startsWith('person')) return select({ type: 'person', id: ref.id });
      if (ref.kind === 'stock') return select({ type: 'stock', key: ref.key, pile: ref.pile });
      if (ref.kind === 'pile') return select({ type: 'pile', pile: ref.pile });
      if (ref.kind === 'rack') return select({ type: 'rack', site: ref.site });
      if (ref.kind === 'carried') return select({ type: 'lift', id: ref.lift });
    }
  }
  if (o.isInstancedMesh && o.userData.kind && o.userData.kind.startsWith('line_')) {
    const it = ST.lineInst[o.userData.kind][h.instanceId];
    for (const s of ST.layout.sites) for (const L of s.lines) if (Math.abs(L.from[0] - it[0]) < 0.01 && Math.abs(L.from[1] - it[2]) < 0.01) return select({ type: 'line', id: L.id });
  }
  return select(hitTest(h.point.x, h.point.z));
}
export function hitTest(x, z) {
  const lay = ST.layout;
  const inR = (r, m = 0) => x >= r[0] - m && x <= r[2] + m && z >= r[1] - m && z <= r[3] + m;
  for (const s of lay.sites) {
    if (!inR(s.campus)) continue;
    for (const p of s.piles) if (inR(p.rect, 0.4)) {
      const st = Object.entries(ST.logs[ST.scen].stocks).find(([, v]) => v.piles.includes(p.id));
      return st ? { type: 'stock', key: st[0], pile: p.id } : { type: 'pile', pile: p.id };
    }
    for (const L of s.lines) if (inR(L.rect, 0.6)) return { type: 'line', id: L.id };
    for (const zn of s.zones) if (inR(zn.rect)) return { type: 'zone', id: zn.id };
    return { type: 'site', id: s.id };
  }
  for (const ts of lay.roads.truckStops || []) if (ts.pad && inR(ts.pad)) return { type: 'truckstop', id: ts.id };
  return null;
}
function select(sel) {
  ST.sel = sel;
  ST.ui.select(sel);
  selRing.visible = false;
}
function followSel() {
  const s = ST.sel;
  const L = ST.logs[ST.scen];
  let pos = null, r = 2;
  if (s.type === 'truck') { const tr = L.trucks.find((x) => x.id === s.id); if (tr && tr._pos) { pos = tr._pos; r = 7.5; } }
  else if (s.type === 'lift') { const lf = L.lifts.find((x) => x.id === s.id); if (lf) { pos = lf._pos; r = 2.2; } }
  else if (s.type === 'person') { const p = ST.people.people.find((x) => x.id === s.id); const o = {}; if (p && personAt(p, ST.t, o)) { pos = [o.x, o.z]; r = 1.1; } }
  if (pos) {
    selRing.position.set(pos[0], (s.type === 'truck' ? ROADY : FLOOR) + 0.12, pos[1]);
    selRing.scale.setScalar(r / 2);
    selRing.visible = true;
  } else selRing.visible = false;
}

// ------------------------------------------------------------------ api for the UI (and for checks from the console)
const api = {
  seek(t) { ST.t = clamp(t, 0, WEEK); if (ST.ui) ST.ui.seeked(); },
  play(on) { ST.playing = on ?? !ST.playing; if (ST.playing && ST.t >= WEEK) ST.t = START_T; },
  speed(s) { ST.speed = s; },
  restart() { ST.t = START_T; ST.playing = true; },
  // moveId picks which Monday move the what-if replays; only the chosen one plays
  scenario(s, moveId) {
    if (moveId && ST.moveLogs && ST.moveLogs[moveId]) { ST.moveId = moveId; ST.logs.whatif = ST.moveLogs[moveId]; }
    if (ST.logs[s]) { ST.scen = s; ST.t = START_T; ST.playing = true; for (const tr of ST.logs[s].trucks) tr._yaw = null; if (ST.ui) ST.ui.scenarioChanged(); }
  },
  resetCamera,
  ao(on) { ST.ao = on; },
  project(v) { return v.clone().project(camera); },
  camDist() { return camera.position.distanceTo(controls.target); },
  focus(x, z, d = 160) {
    const dir = camera.position.clone().sub(controls.target).normalize();
    controls.target.set(x, 0, z);
    camera.position.copy(controls.target).addScaledVector(dir, d);
    controls.update();
  },
  lineStateAt, runAt, nightOf, kAt, hitTest, T,
  showLanes(on) { ST.showLanes = on; },
  layoutChanged() { applyViewOffset(); },
  siteCenter(id) { const s = ST.layout.sites.find((x) => x.id === id); return s ? [(s.campus[0] + s.campus[2]) / 2, (s.campus[1] + s.campus[3]) / 2] : null; },
  THREE,
};
window.SIM_API = api;
boot().catch((e) => {
  console.error(e);
  setLoading('Something went wrong while loading: ' + e.message);
  const el = $('loading'); if (el) el.classList.add('err');
});
