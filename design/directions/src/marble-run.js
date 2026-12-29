// A real marble sorter. Rails spread apart, so each marble falls where the gap grows wider than it is.
// Nothing decides the result in advance: size and gravity do.
import * as THREE from 'three';

const still = matchMedia('(prefers-reduced-motion: reduce)').matches, canvas = document.querySelector('#run'), V = (x, y, z = 0) => new THREE.Vector3(x, y, z);
const ROD = .035, KIND = { good: { r: .2, color: 0xd4321c }, big: { r: .34, color: 0x24508c }, shiny: { r: .27, color: 0xffffff } };

/* Track: [x, y, gap] points. The gap is the distance between the two rails. */
const tracks = [
  [[-1.75, 3.35, .2], [-1.2, 3.18, .22], [.9, 2.64, .68], [1.45, 2.5, .7]],
  [[1.5, 1.5, .2], [.4, 1.26, .24], [-1, .94, .54], [-1.5, .82, .56]],
  [[-1.55, -.2, .2], [-.6, -.42, .24], [1.25, -.86, .24]]
];
const cups = [{ x: 2.1, y: .95, w: .55, h: .93, max: 2, tint: 0x24508c }, { x: -2.1, y: -.42, w: .5, h: .82, max: 2, tint: 0xdfe6ee }, { x: 1.86, y: -1.98, w: .62, h: .95, max: 5, tint: 0xd4321c }];
const segs = [];
for (const t of tracks) for (let i = 0; i < t.length - 1; i++) segs.push([...t[i], ...t[i + 1]]);
// Bump stops at the high ends keep a falling marble on its track.
segs.push([-1.95, 4, 0, -1.8, 3.2, 0], [-1.62, -.3, 0, -1.6, .1, 0]);
for (const c of cups) segs.push([c.x - c.w, c.y + c.h, 0, c.x - c.w * .8, c.y, 0], [c.x - c.w * .8, c.y, 0, c.x + c.w * .8, c.y, 0], [c.x + c.w * .8, c.y, 0, c.x + c.w, c.y + c.h, 0]);

const balls = [];
function step(dt) {
  for (const b of balls) {
    b.vy -= 9.8 * dt; b.vx *= 1 - .95 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.age += dt;
    for (const s of segs) {
      const dx = s[3] - s[0], dy = s[4] - s[1], u = Math.min(1, Math.max(0, ((b.x - s[0]) * dx + (b.y - s[1]) * dy) / (dx * dx + dy * dy))), gap = s[2] + (s[5] - s[2]) * u, R = b.r + ROD;
      if (gap / 2 >= R) continue; const e = Math.sqrt(R * R - gap * gap / 4), nx = b.x - s[0] - dx * u, ny = b.y - s[1] - dy * u, d = Math.hypot(nx, ny);
      if (d >= e || d < 1e-5) continue; const ax = nx / d, ay = ny / d, vn = b.vx * ax + b.vy * ay; b.x += ax * (e - d); b.y += ay * (e - d);
      if (vn < 0) { const k = vn < -.8 ? 1.32 : 1; b.vx -= k * vn * ax; b.vy -= k * vn * ay; } b.w = -(b.vx * ay - b.vy * ax) / e;
    }
    b.a += b.w * dt;
  }
  for (let i = 0; i < balls.length; i++) for (let j = i + 1; j < balls.length; j++) {
    const a = balls[i], b = balls[j], dx = b.x - a.x, dy = b.y - a.y, R = a.r + b.r, q = dx * dx + dy * dy; if (q >= R * R || !q) continue;
    const d = Math.sqrt(q), nx = dx / d, ny = dy / d, p = (R - d) / 2, v = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny; a.x -= nx * p; a.y -= ny * p; b.x += nx * p; b.y += ny * p; if (v < 0) { const h = v * .6; a.vx += nx * h; a.vy += ny * h; b.vx -= nx * h; b.vy -= ny * h; }
  }
}
const cupOf = b => cups.findIndex(c => Math.abs(b.x - c.x) < c.w && b.y > c.y && b.y < c.y + c.h + .5); // A marble resting on a full cup counts too, so the cup empties.

/* Picture */
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, .1, 100);
const studio = (sky, floor) => { // A small photo studio, only used for reflections.
  const room = new THREE.Scene(); room.background = new THREE.Color(sky); const lamp = (x, y, z, w, h, c, k) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); };
  lamp(-5, 6, 5, 5, 4, 0xffffff, 9); lamp(6, 2, 5, 1.4, 7, 0xffffff, 5); lamp(0, -6, 3, 12, 5, floor, 1.2); lamp(0, 2, 9, 12, 3, 0x1c2430, .6);
  return new THREE.PMREMGenerator(renderer).fromScene(room, .02).texture;
};
scene.environment = studio(0xb98512, 0xf6b91c); scene.environmentIntensity = .75;
const sun = new THREE.DirectionalLight(0xfff4e0, 2.5); sun.position.set(-4.5, 8.5, 8); sun.target.position.set(0, 1, 0); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 5; sun.shadow.bias = -.0004; sun.shadow.normalBias = .015; Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 5, bottom: -5, near: 1, far: 24 }); scene.add(sun, sun.target, new THREE.HemisphereLight(0xffffff, 0xf6b91c, .55));
const BACK = -1.05, wall = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ color: 0x5a3300, opacity: .42 })); wall.position.z = BACK; wall.receiveShadow = true; scene.add(wall);
const add = (g, m, cast = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = true; scene.add(o); return o; };
const steel = new THREE.MeshStandardMaterial({ color: 0x1c2430, roughness: .32, metalness: .35 }), cream = new THREE.MeshStandardMaterial({ color: 0xfff3d6, roughness: .5 });
const rod = (pts, m = steel, r = ROD) => add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .1), pts.length * 24, r, 12), m), knob = (p, r = .055) => { const o = add(new THREE.SphereGeometry(r, 20, 14), steel); o.position.copy(p); };
for (const t of tracks) {
  for (const s of [-1, 1]) { const pts = t.map(([x, y, g]) => V(x, y, s * g / 2)); rod(pts); knob(pts[0]); knob(pts.at(-1)); }
  // Brackets: wall, under the track, up to the front rail.
  const at = x => { for (let i = 0; i < t.length - 1; i++) { const a = t[i], b = t[i + 1], u = (x - a[0]) / (b[0] - a[0]); if (u >= 0 && u <= 1) return a.map((v, k) => v + (b[k] - v) * u); } };
  for (const f of [.08, .9]) { const x = t[0][0] + (t.at(-1)[0] - t[0][0]) * f, [, y, g] = at(x), dip = f > .5 ? .5 : .3; rod([V(x, y - .02, g / 2), V(x, y - dip * .8, g / 2 - .02), V(x, y - dip, 0), V(x, y - dip, BACK)], steel, .024); rod([V(x, y - .02, -g / 2), V(x, y - .06, -g / 2 - .1), V(x, y - .06, BACK)], steel, .024); const plate = add(new THREE.CylinderGeometry(.13, .13, .05, 32), cream); plate.rotation.x = Math.PI / 2; plate.position.set(x, y - dip, BACK + .03); }
}
for (const c of cups) {
  const p = []; for (const [x, y] of [[0, 0], [.72, 0], [.8, .05], [1, 1], [.95, 1], [.76, .09], [0, .05]]) p.push(new THREE.Vector2(x * c.w, y * c.h));
  const glass = add(new THREE.LatheGeometry(p, 56), new THREE.MeshPhysicalMaterial({ color: 0xffffff, transparent: true, opacity: .26, roughness: .05, metalness: 0, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false }), false); glass.position.set(c.x, c.y - .02, 0); glass.renderOrder = 2;
  const rim = add(new THREE.TorusGeometry(c.w * .975, .032, 14, 72), new THREE.MeshStandardMaterial({ color: c.tint, roughness: .35 })); rim.rotation.x = Math.PI / 2; rim.position.set(c.x, c.y + c.h, 0);
  const base = add(new THREE.CylinderGeometry(c.w * .82, c.w * .82, .07, 56), new THREE.MeshStandardMaterial({ color: c.tint, roughness: .4 })); base.position.set(c.x, c.y - .06, 0); rod([V(c.x, c.y - .06, 0), V(c.x, c.y - .06, BACK)], steel, .045);
}
{ const f = []; for (const [r, y] of [[.36, 0], [.36, .5], [.78, 1.02], [.74, 1.02], [.33, .52], [.33, 0]]) f.push(new THREE.Vector2(r, y)); const o = add(new THREE.LatheGeometry(f, 64), new THREE.MeshStandardMaterial({ color: 0xfff3d6, roughness: .42, side: THREE.DoubleSide })); o.position.set(-1.42, 4.02, 0); rod([V(-1.42, 4.3, -.3), V(-1.42, 4.3, BACK)], steel, .05); }
const mats = { good: new THREE.MeshPhysicalMaterial({ color: KIND.good.color, roughness: .2, clearcoat: 1, clearcoatRoughness: .05 }), big: new THREE.MeshPhysicalMaterial({ color: KIND.big.color, roughness: .25, clearcoat: 1 }), shiny: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .05, metalness: 1, envMap: studio(0xb9c6d6, 0xf6b91c), envMapIntensity: 1.25 }) };
const ballGeo = new THREE.SphereGeometry(1, 40, 28), dotGeo = new THREE.SphereGeometry(1.012, 20, 12, 0, 6.3, 0, .42), dotMat = new THREE.MeshStandardMaterial({ color: 0xfff3d6, roughness: .4 });

function drop(kind = 'good', x = -1.42, y = 5.3, vx = 0) {
  const m = add(ballGeo, mats[kind]), k = KIND[kind]; m.scale.setScalar(k.r);
  if (kind !== 'shiny') for (const t of [0, 2.1, 4.2]) { const d = new THREE.Mesh(dotGeo, dotMat); d.rotation.set(1.2, 0, t); m.add(d); } // So you can see it roll.
  balls.push({ x: x + (Math.random() - .5) * .04, y, vx, vy: 0, r: k.r, a: Math.random() * 6, w: 0, age: 0, kind, m }); need = 9;
}
function tidy(dt) {
  for (let c = 0; c < cups.length; c++) { const inside = balls.filter(b => cupOf(b) === c && !b.out); if (inside.length > cups[c].max) { const b = inside.sort((a, b) => b.age - a.age)[0]; b.out = 1; b.end = c; } }
  for (let i = balls.length - 1; i >= 0; i--) { const b = balls[i]; if (b.out) b.out -= dt * 3; if (b.y < -7 || b.out <= 0 && b.out !== undefined) { scene.remove(b.m); balls.splice(i, 1); } }
}

/* Camera: [centre x, centre y, height in view, place on screen x, place on screen y] */
const wideViews = [[0, 1.55, 7.6, .735, .5], [.35, 2.45, 4.1, .7, .5], [-.5, .8, 4.3, .72, .5], [1.1, -1.2, 3.8, .7, .45]];
const phoneViews = [[0, 1.6, 12.6, .5, .36], [.35, 2.6, 9.2, .5, .26], [-.45, .75, 9.2, .5, .26], [1.2, -1.15, 6.6, .5, .32]];
const sections = [...document.querySelectorAll('[data-view]')]; let W, H, look = null, need = 9;
function size() { W = innerWidth; H = innerHeight; renderer.setPixelRatio(Math.min(2, devicePixelRatio || 1)); renderer.setSize(W, H, false); cam.aspect = W / H; need = 2; }
function aim(k) {
  const set = W < 760 ? phoneViews : wideViews, mid = scrollY + H / 2; let p = 0;
  for (let i = 0; i < sections.length - 1; i++) { const a = sections[i].offsetTop + sections[i].offsetHeight / 2, b = sections[i + 1].offsetTop + sections[i + 1].offsetHeight / 2; if (mid > a) { const u = Math.min(1, (mid - a) / (b - a)); p = i + u * u * (3 - 2 * u); } }
  const i = Math.min(2, Math.floor(p)), u = p - i, to = set[i].map((v, n) => v + (set[i + 1][n] - v) * u); if (!look) look = to; let moved = 0; look = look.map((v, n) => { const d = (to[n] - v) * k; moved += Math.abs(d); return v + d; });
  const [x, y, h, sx, sy] = look, dist = h / 2 / Math.tan(cam.fov * Math.PI / 360), pitch = .36, yaw = -.2; cam.position.set(x + dist * Math.sin(yaw) * Math.cos(pitch), y + dist * Math.sin(pitch), dist * Math.cos(yaw) * Math.cos(pitch)); cam.lookAt(x, y, 0); cam.setViewOffset(W, H, (.5 - sx) * W, (.5 - sy) * H, W, H); cam.updateProjectionMatrix(); return moved > .0005;
}
function paint() { for (const b of balls) { b.m.position.set(b.x, b.y, 0); b.m.rotation.z = b.a; b.m.scale.setScalar(b.r * (b.out === undefined ? 1 : Math.max(.001, Math.min(1, b.out)))); } renderer.render(scene, cam); }
const settle = s => { for (let i = 0; i < s * 240; i++) { step(1 / 240); if (i % 24 === 0) tidy(.1); } };

const queue = []; const feed = (list, gap = .75) => { let t = queue.length ? queue.at(-1)[0] : clock; for (const l of list) queue.push([t += gap, l]); };
let clock = 0, last = 0, acc = 0, turn = 0;
const top = k => [k], low = k => [k, 1.55, 2.2, -.3];
document.querySelectorAll('button.drop').forEach(b => b.addEventListener('click', () => {
  const v = +b.closest('section').dataset.view, l = v === 1 ? top('big') : v === 2 ? low('shiny') : top(['good', 'shiny', 'good', 'big'][turn++ % 4]); drop(...l); if (still) { settle(9); aim(1); paint(); }
}));
let seen = 0; const enter = () => { const mid = scrollY + H / 2; let v = 0; sections.forEach((s, i) => { if (s.offsetTop < mid) v = i; }); if (v !== seen) { seen = v; if (!still && queue.length < 3) { if (v === 1) feed([top('good'), top('big'), top('good')]); if (v === 2) feed([low('good'), low('shiny'), low('good')], .9); if (v === 3) feed([['good', -1.3, .5], ['good', -1.3, .5], ['good', -1.3, .5]], .6); } } };
function frame(now) {
  requestAnimationFrame(frame); if (document.hidden) { last = now; return; } const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; clock += dt; if (queue.length) need = Math.max(need, 1);
  while (queue.length && queue[0][0] <= clock) drop(...queue.shift()[1]);
  if (need > 0) { acc += dt; while (acc > 1 / 240) { step(1 / 240); acc -= 1 / 240; } tidy(dt); need -= dt; }
  const moving = aim(1 - Math.exp(-dt * 6)); if (need > 0 || moving) paint();
}
size(); aim(1);
if (still) { ['good', 'big', 'good', 'shiny', 'good'].forEach(k => { drop(k); settle(1.2); }); settle(9); paint(); addEventListener('scroll', () => { aim(1); paint(); }, { passive: true }); }
else { for (const [k, x, y] of [['good', 1.7, -1.6], ['good', 2.05, -1.6], ['big', 2, 2.3], ['shiny', -2.1, .4]]) drop(k, x, y); settle(1.5); feed([top('good'), top('big'), top('good'), top('shiny'), top('good')], .95); paint(); requestAnimationFrame(frame); }
addEventListener('scroll', enter, { passive: true });
let rs; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(() => { size(); aim(1); paint(); }, 120); });
// Used by the design check: drop a mixed stream, let it settle, report where each marble ended.
window.__sort = (n, gap) => { const kinds = ['good', 'big', 'shiny'], want = { good: 2, big: 0, shiny: 1 }, r = { right: 0, wrong: [] }; for (let i = 0; i < n; i++) { while (balls.length) scene.remove(balls.pop().m); const set = [0, 1, 2, 3].map(() => kinds[Math.random() * 3 | 0]); const mine = set.map(k => { drop(k); const b = balls.at(-1); settle(gap); return b; }); settle(12); mine.forEach(b => (b.end ?? cupOf(b)) === want[b.kind] ? r.right++ : r.wrong.push([b.kind, +b.x.toFixed(2), +b.y.toFixed(2)])); } return r; };
// Also for the check: when the page became ready, and the live marbles.
window.__ready = Math.round(performance.now()); window.__balls = balls;
