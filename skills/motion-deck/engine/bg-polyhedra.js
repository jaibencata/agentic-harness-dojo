/* motion-deck background: wireframe polyhedra in three.js.
   Edges take --ink (two shapes take --accent) and vertices take --accent, from the current slide's world.
   On every slide the shapes drift to a new seeded arrangement that keeps clear of the slide's content and
   of the chrome. In capture and print modes each still is drawn once at a fixed time and copied into a 2D
   canvas, because headless Chrome and print don't show WebGL canvases. With no WebGL, the deck falls back
   to the dots background. DECK.background exposes layout(i), blockers(i) and shapes() for checks. */
import * as THREE from 'three';

const DECK = window.DECK;
const g = window.gsap;
const html = document.documentElement;
const layer = document.querySelector('.bg-layer');
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

// small seeded random, so a slide always gets the same arrangement
const rng = seed => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

let renderer = null;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
} catch (e) {
  console.warn('motion-deck: no WebGL, using the dots background', e);
  html.dataset.bgReady = 'no-webgl';
  if (DECK) { DECK.bg = 'dots'; html.dataset.bg = 'dots'; }
}

if (renderer && DECK && layer) {
  const W = 1920;
  const H = 1080;
  renderer.setSize(W, H, false);
  layer.append(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, W / H, 10, 9000);
  const DIST = H / 2 / Math.tan(THREE.MathUtils.degToRad(15)); // 1 unit = 1 px on the z = 0 plane
  camera.position.z = DIST;

  const dot = (() => {
    const c = document.createElement('canvas');
    c.width = c.height = 64;
    const x = c.getContext('2d');
    x.fillStyle = '#fff';
    x.beginPath();
    x.arc(32, 32, 27, 0, Math.PI * 2);
    x.fill();
    return new THREE.CanvasTexture(c);
  })();

  const makers = [
    r => new THREE.IcosahedronGeometry(r, 0),
    r => new THREE.DodecahedronGeometry(r, 0),
    r => new THREE.OctahedronGeometry(r, 0),
    r => new THREE.TetrahedronGeometry(r, 0),
    r => new THREE.BoxGeometry(r * 1.25, r * 1.25, r * 1.25),
    r => new THREE.IcosahedronGeometry(r, 1),
  ];

  const R0 = rng(7);
  const shapes = Array.from({ length: 15 }, (_, j) => {
    const geo = makers[j % makers.length](1);
    const lineMat = new THREE.LineBasicMaterial({ transparent: true, opacity: 0.4, depthWrite: false });
    const lines = new THREE.LineSegments(new THREE.EdgesGeometry(geo), lineMat);
    const pos = geo.attributes.position;
    const seen = new Map();
    for (let v = 0; v < pos.count; v++) {
      const k = `${pos.getX(v).toFixed(3)},${pos.getY(v).toFixed(3)},${pos.getZ(v).toFixed(3)}`;
      if (!seen.has(k)) seen.set(k, [pos.getX(v), pos.getY(v), pos.getZ(v)]);
    }
    const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.Float32BufferAttribute([...seen.values()].flat(), 3));
    const pointMat = new THREE.PointsMaterial({ size: 9, sizeAttenuation: false, map: dot, transparent: true, alphaTest: 0.4, depthWrite: false });
    const group = new THREE.Group();
    group.add(lines, new THREE.Points(pg, pointMat));
    scene.add(group);
    return {
      group, lineMat, pointMat,
      accentEdges: j === 0 || j === 7,
      spin: new THREE.Vector3((R0() - 0.5) * 0.16, (R0() - 0.5) * 0.22, (R0() - 0.5) * 0.1),
      base: new THREE.Euler(R0() * 6, R0() * 6, R0() * 6),
    };
  });

  // The slide's content boxes and the chrome, in scene units (origin at the centre, y up). Each slide is measured
  // as it looks with every step done (DECK.atFinished) and its transition transform switched off, so the shapes
  // avoid the same boxes live, in stills and in print, whenever the measuring happens. Text is also measured line
  // by line, because display type with a tight line-height draws outside its element's box.
  const AVOID = 'h1,h2,h3,h4,p,li,.mono,.src,.kicker,.cite,.tag,.card,.window,.chip,.bubble,.sticker,.big-num,.quote,.definition,'
    + '.bars,.timeline,.ask,svg,img,figure,table,pre,blockquote,[data-swap],[data-widget],[data-avoid]';
  const cache = new Map();
  const blockers = i => {
    if (cache.has(i)) return cache.get(i);
    const s = DECK.slides[i];
    if (!s) return [];
    const saved = s.el.style.transform;
    s.el.style.transform = 'none';
    const box = s.el.getBoundingClientRect();
    const k = box.width / W;
    if (!k) { s.el.style.transform = saved; return []; } // a hidden pane has no size to measure
    const out = [];
    const add = r => {
      if (r.width < 2 || r.height < 2) return;
      out.push({
        x0: (r.left - box.left) / k - W / 2 - 36, x1: (r.right - box.left) / k - W / 2 + 36,
        y0: H / 2 - (r.bottom - box.top) / k - 36, y1: H / 2 - (r.top - box.top) / k + 36,
      });
    };
    DECK.atFinished(i, () => {
      s.el.querySelectorAll(AVOID).forEach(e => { if (!e.closest('.notes, .burst')) add(e.getBoundingClientRect()); });
      const walk = document.createTreeWalker(s.el, NodeFilter.SHOW_TEXT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        if (!n.textContent.trim() || n.parentElement.closest('.notes, .burst')) continue;
        const range = document.createRange();
        range.selectNodeContents(n);
        [...range.getClientRects()].forEach(add);
      }
    });
    if (!DECK.printing) document.querySelectorAll('.chrome-top > span, .chrome-bottom .count, .chrome-bottom .keys').forEach(e => add(e.getBoundingClientRect()));
    s.el.style.transform = saved;
    if (html.dataset.ready) cache.set(i, out); // before then, fonts or the first slide may still change
    return out;
  };
  const hits = (x, y, rad, boxes) => boxes.some(b => x + rad > b.x0 && x - rad < b.x1 && y + rad > b.y0 && y - rad < b.y1);

  // Where each shape sits on slide i: seeded and clear of the content. The two big shapes sit partly off the
  // left or right edge; a shape with no clear spot shrinks into the distance, and if that fails it leaves.
  const layout = i => {
    const boxes = blockers(i);
    const clear = c => {
      const f = DIST / (DIST - c.z); // perspective: how much the shape shrinks at depth z
      return !hits(c.x * f, c.y * f, c.size * f, boxes);
    };
    return shapes.map((s, j) => {
      const R = rng(1009 + i * 7919 + j * 104729); // each shape draws its own numbers, so one shape's spot never moves another
      const big = j < 2;
      for (let tries = 0; tries < 80; tries++) {
        const c = big
          ? { x: (R() < 0.5 ? -1 : 1) * (880 + R() * 420), y: (R() - 0.5) * 1200, z: -600 + R() * 500, size: 170 + R() * 150 }
          : { x: (R() - 0.5) * 2300, y: (R() - 0.5) * 1250, z: -650 + R() * 900, size: 34 + R() * 100 };
        if (clear(c)) return c;
      }
      for (let tries = 0; tries < 40; tries++) {
        const c = { x: (R() - 0.5) * 2600, y: (R() - 0.5) * 1400, z: -1400, size: 26 + R() * 20 };
        if (clear(c)) return c;
      }
      return { x: 5000, y: 0, z: 0, size: 1 };
    });
  };

  scene.visible = false; // until the first slide is placed, so no shapes sit at the centre while fonts load
  const place = (i, tween) => {
    scene.visible = true;
    layout(i).forEach(({ x, y, z, size }, j) => {
      const { group } = shapes[j];
      if (tween && g) {
        g.to(group.position, { x, y, z, duration: 1.8, ease: 'power3.inOut', overwrite: true });
        g.to(group.scale, { x: size, y: size, z: size, duration: 1.8, ease: 'power3.inOut', overwrite: true });
      } else {
        group.position.set(x, y, z);
        group.scale.setScalar(size);
      }
    });
  };

  const colors = (el = html) => {
    const cs = getComputedStyle(el);
    const ink = new THREE.Color().setStyle(cs.getPropertyValue('--ink').trim() || '#16130e');
    const accent = new THREE.Color().setStyle(cs.getPropertyValue('--accent').trim() || '#2a3ad6');
    shapes.forEach(s => {
      s.lineMat.color.copy(s.accentEdges ? accent : ink);
      s.pointMat.color.copy(accent);
    });
  };

  const frame = t => {
    shapes.forEach(s => {
      s.group.rotation.set(s.base.x + t * s.spin.x, s.base.y + t * s.spin.y, s.base.z + t * s.spin.z);
      const depth = THREE.MathUtils.clamp((s.group.position.z + 650) / 900, 0, 1);
      s.lineMat.opacity = s.accentEdges ? 0.6 : 0.16 + depth * 0.34;
      s.pointMat.opacity = 0.45 + depth * 0.55;
    });
    renderer.render(scene, camera);
  };

  const pixelRatio = () => {
    renderer.setPixelRatio(Math.max(0.5, Math.min(2, (window.devicePixelRatio || 1) * (DECK.scale || 1))));
    renderer.setSize(W, H, false);
  };

  // count the pixels a frame drew, so a check can tell a blank background from a drawn one
  const drawnPixels = () => {
    const gl = renderer.getContext();
    const w = gl.drawingBufferWidth;
    const h = gl.drawingBufferHeight;
    const px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    let n = 0;
    for (let i = 3; i < px.length; i += 16) if (px[i] > 0) n++;
    return n * 4;
  };

  const copyInto = (parent, cls, before) => {
    const src = renderer.domElement;
    let copy = parent.querySelector(`:scope > canvas.${cls}`);
    if (!copy) {
      copy = document.createElement('canvas');
      copy.className = cls;
      if (before) parent.prepend(copy);
      else parent.append(copy);
    }
    copy.width = src.width;
    copy.height = src.height;
    copy.getContext('2d').drawImage(src, 0, 0);
    return copy;
  };

  let clock = 0;
  let last = performance.now();
  let looping = false;
  const loop = now => {
    if (!looping || DECK.captured || DECK.printing) {
      looping = false;
      return;
    }
    clock += reduced ? 0 : Math.min(0.05, (now - last) / 1000);
    last = now;
    frame(clock);
    requestAnimationFrame(loop);
  };
  const run = on => {
    const want = on && html.dataset.bg === 'polyhedra' && !DECK.captured && !DECK.printing;
    if (want && !looping) {
      looping = true;
      last = performance.now();
      requestAnimationFrame(loop);
    } else if (!want) {
      looping = false;
    }
  };

  const still = info => {
    looping = false;
    place(info.i, false);
    colors();
    frame(12 + info.i * 3.3 + (info.t || 0));
    html.dataset.bgPixels = String(drawnPixels());
    copyInto(layer, 'bg-still', false);
    renderer.domElement.style.visibility = 'hidden';
    html.dataset.bgReady = '1';
  };

  const printAll = () => {
    looping = false;
    DECK.slides.forEach((s, i) => {
      const bg = s.el.dataset.bg || DECK.bg;
      if (bg !== 'polyhedra') return;
      place(i, false);
      colors(s.el);
      frame(12 + i * 3.3);
      copyInto(s.el, 'print-bg', true);
    });
    html.dataset.bgReady = '1';
  };

  DECK.background = { layout, blockers, shapes: () => shapes.map(s => ({ ...s.group.position, size: s.group.scale.x })) };

  pixelRatio();
  colors();
  // The deck builds its first slide only once the fonts are in; this module may run before that, so the
  // first placement waits for the deck's first 'slide' event unless a slide is already showing.
  let placed = false;
  if (DECK.printing) {
    printAll();
  } else if (DECK.captured) {
    still(DECK.captured);
  } else {
    if (DECK.i >= 0) { place(DECK.i, false); placed = true; }
    frame(0);
    html.dataset.bgReady = '1';
    run(true);
  }

  DECK.on('slide', ({ i }) => { place(i, placed && !reduced); placed = true; });
  DECK.on('theme', () => colors());
  DECK.on('resize', pixelRatio);
  DECK.on('bg', () => run(true));
  DECK.on('capture', still);
  DECK.on('print', printAll);
  document.addEventListener('visibilitychange', () => run(!document.hidden));
}
