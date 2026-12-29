// Plays the room as the page scrolls. The page itself always scrolls normally.
//
// The pictures are a camera move, one every few centimetres. For each pair, motion.bin says
// where every point travels, so any view in between can be drawn exactly instead of
// jumping from one picture to the next.
//
// Each block of words holds still on the screen while one thing happens in the room, then the
// camera moves on. data-at says when the words are up, in screens scrolled, and data-picture
// says what plays meanwhile.
{
  const COUNT = 167, KEEP = 12;
  const FINE = 104;  // from this step on there are two pictures per step, as in scene.py
  const root = document.documentElement;
  const track = document.querySelector('.track'), stage = document.querySelector('.stage'), canvas = document.querySelector('.stage canvas');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const touch = matchMedia('(pointer: coarse)');
  const tallView = matchMedia('(max-width: 760px) and (max-aspect-ratio: 1), (max-aspect-ratio: 4/5)');
  const gl = canvas.getContext('webgl2', { antialias: false, powerPreference: 'high-performance' });
  const words = [...document.querySelectorAll('.words')];
  const steps = words.filter(w => w.dataset.at).map(w => [w, ...w.dataset.at.split(' ').map(Number)]);
  const stops = [[0, 0]];
  for (const [w, from, to] of steps) w.dataset.picture.split(' ').forEach((n, i) => stops.push([i ? to : from, +n]));
  const hello = document.querySelector('.hello'), more = document.querySelector('.more');
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const fade = (x, a, b) => { const k = clamp((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };

  // One smooth curve from screens scrolled to steps of the story, with no flat stretches.
  const slope = stops.slice(1).map(([x, y], i) => (y - stops[i][1]) / (x - stops[i][0]));
  const speed = stops.map((_, i) => i === 0 ? slope[0] : i === slope.length ? slope[i - 1] : 2 * slope[i - 1] * slope[i] / (slope[i - 1] + slope[i]));
  const picture = at => {
    const end = stops.at(-1);
    if (at <= 0) return 0;
    if (at >= end[0]) return end[1];
    const i = stops.findIndex(s => s[0] > at) - 1, [a, y0] = stops[i], [b, y1] = stops[i + 1], h = b - a, u = (at - a) / h;
    return (1 + 2 * u) * (1 - u) ** 2 * y0 + u * (1 - u) ** 2 * h * speed[i] + u * u * (3 - 2 * u) * y1 + u * u * (u - 1) * h * speed[i + 1];
  };

  const fine = step => step + Math.max(0, step - FINE);  // step to picture

  // Each set (wide or tall) downloads once. Stops first, then a rough pass, then the gaps.
  const sets = {};
  const open = name => {
    if (sets[name]) return sets[name];
    const set = sets[name] = { name, files: Array(COUNT), motion: null };
    const order = stops.map(s => fine(s[1])).filter((n, i, all) => all.indexOf(n) === i);
    for (const gap of [8, 4, 2, 1]) for (let i = 0; i < COUNT; i += gap) if (!order.includes(i)) order.push(i);
    let retries = 24;
    const next = async () => {
      while (order.length) {
        const i = order.shift();
        try {
          const reply = await fetch(`frames/${name}/${String(i).padStart(3, '0')}.avif`);
          if (!reply.ok) continue;
          set.files[i] = await reply.blob();
          run();
        } catch {
          // The connection dropped. Try again a few times, after the others.
          if (retries-- > 0) { await new Promise(r => setTimeout(r, 400)); order.push(i); }
        }
      }
    };
    (async () => {
      try {
        const reply = await fetch(`frames/${name}/motion.bin`);
        if (!reply.ok) return;
        const data = await new Response(reply.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
        const [w, h, pairs, unit] = new Uint16Array(data, 0, 4);
        set.motion = { w, h, pairs, unit, bytes: new Uint8Array(data, 8) };
        run();
      } catch { /* without it the scene still plays, one picture at a time */ }
    })();
    for (let k = 0; k < 6; k++) next();
    return set;
  };

  // When the picture is taller than the screen, most of the cut comes off the bottom (85%), so the
  // signs stay clear of the bar. style.css does the same. lift is the part of the canvas above the
  // picture, behind an iPhone's clock, where the picture carries on as a mirror image.
  const VERTEX = `#version 300 es
  in vec2 corner; out vec2 spot; uniform vec2 crop; uniform float lift;
  void main() { float down = ((1. - corner.y) * .5 - lift) / (1. - lift); spot = vec2(corner.x * .5 * crop.x + .5, down * crop.y + .15 * (1. - crop.y)); gl_Position = vec4(corner, 0, 1); }`;
  const FRAGMENT = `#version 300 es
  precision highp float;
  in vec2 spot; out vec4 colour;
  uniform sampler2D from, to, motion;
  uniform float part, ratio;  // how far between the two pictures, and width over height
  uniform vec3 shade;  // how dark, and where it starts and is full, in dots from the bottom
  vec4 dim(vec4 c) { return vec4(mix(c.rgb, vec3(20, 10, 6) / 255., shade.x * clamp((shade.y - gl_FragCoord.y) / (shade.y - shade.z), 0., 1.)), 1); }
  float inside(vec2 p) { vec2 e = step(vec2(0), p) * step(p, vec2(1)); return e.x * e.y; }
  void main() {
    vec2 uv = vec2(spot.x, abs(spot.y));
    if (part <= 0.) { colour = dim(texture(from, uv)); return; }
    vec2 size = vec2(1, ratio), p = uv, q = uv;
    for (int i = 0; i < 4; i++) {
      p = uv - part * texture(motion, p).xy * size;
      q = uv - (1. - part) * texture(motion, q).zw * size;
    }
    // A point that does not lead back here was hidden in that picture, so trust the other.
    vec2 missP = (p + part * texture(motion, p).xy * size - uv) / size;
    vec2 missQ = (q + (1. - part) * texture(motion, q).zw * size - uv) / size;
    float a = (1. - part) * (exp(-1600. * length(missP)) + .001) * (inside(p) + .001);
    float b = part * (exp(-1600. * length(missQ)) + .001) * (inside(q) + .001);
    colour = dim((texture(from, p) * a + texture(to, q) * b) / (a + b));
  }`;

  let place, textures, maps, busy, shown, ready = [];
  const texture = () => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    for (const k of ['WRAP_S', 'WRAP_T']) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${k}`], gl.CLAMP_TO_EDGE);
    for (const k of ['MIN', 'MAG']) gl.texParameteri(gl.TEXTURE_2D, gl[`TEXTURE_${k}_FILTER`], gl.LINEAR);
    return t;
  };
  const prepare = () => {
    textures = new Map(); maps = new Map(); busy = new Set(); shown = '';
    const program = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, text); gl.compileShader(shader); gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return gl.isContextLost();
    gl.useProgram(program);
    place = Object.fromEntries(['crop', 'lift', 'part', 'ratio', 'shade', 'from', 'to', 'motion'].map(k => [k, gl.getUniformLocation(program, k)]));
    gl.uniform1i(place.from, 0); gl.uniform1i(place.to, 1); gl.uniform1i(place.motion, 2);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const corner = gl.getAttribLocation(program, 'corner');
    gl.enableVertexAttribArray(corner); gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
    return true;
  };
  const drop = (cache, max, centre, get) => {
    while (cache.size > max) {
      const far = [...cache.keys()].reduce((a, b) => Math.abs(b - centre) > Math.abs(a - centre) ? b : a);
      gl.deleteTexture(get(cache.get(far))); cache.delete(far);
    }
  };

  // Unpack the pictures around the current view, most useful first.
  let heading = 1, current = null, spot = 0;
  const stock = (set, view) => {
    const i = Math.floor(view), near = heading > 0 ? [0, 1, 2, 3, 4, 5, -1, -2] : [1, 0, -1, -2, -3, -4, 2, 3];
    for (const n of near.map(d => i + d)) {
      if (busy.size >= 4) return;
      if (!set.files[n] || textures.has(n) || busy.has(n)) continue;
      const mine = busy;
      mine.add(n);
      createImageBitmap(set.files[n]).then(image => {
        if (current === set && mine === busy) ready.push({ n, image });
        else image.close();
        run();
      }, () => { mine.delete(n); set.files[n] = undefined; });
    }
  };
  // Hand the graphics chip one picture per frame, so a fast swipe never waits on several.
  const upload = () => {
    if (!ready.length) return false;
    ready.sort((a, b) => Math.abs(a.n - spot) - Math.abs(b.n - spot));
    const { n, image } = ready.shift(), t = texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    textures.set(n, { t, w: image.width, h: image.height });
    image.close();
    busy.delete(n);
    drop(textures, KEEP, spot, x => x.t);
    return true;
  };
  const chart = (set, i) => {
    if (maps.has(i)) return maps.get(i);
    const { w, h, pairs, unit, bytes } = set.motion, size = w * h, start = i * size * 4, half = pairs * size * 4;
    const out = new Float32Array(size * 4);
    // room/motion.py guesses each point from its neighbours and stores the miss. This undoes that.
    for (let c = 0; c < 4; c++) {
      let row = new Int32Array(w + 1), above = new Int32Array(w + 1);
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const k = start + (c * h + y) * w + x, code = bytes[k] | bytes[half + k] << 8;
          const a = row[x], b = above[x + 1], d = above[x], low = Math.min(a, b), high = Math.max(a, b);
          row[x + 1] = (d >= high ? low : d <= low ? high : a + b - d) + (code >> 1 ^ -(code & 1));
          out[(y * w + x) * 4 + c] = row[x + 1] / unit;
        }
        [row, above] = [above, row];
      }
    }
    const t = texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.FLOAT, out);
    maps.set(i, t);
    drop(maps, KEEP, spot, x => x);
    return t;
  };

  // On an iPhone, the strips behind Safari's bars carry on the same picture. The top one stays put
  // while the room scrolls away at the end, so it follows the picture down.
  const edges = [];
  const copy = (strip, i) => {
    if (!above) return;
    const w = canvas.width, h = Math.round(strip.clientHeight * canvas.height / canvas.clientHeight);
    if (strip.width !== w || strip.height !== h) { strip.width = w; strip.height = h; }
    const pen = strip.getContext('2d');
    pen.clearRect(0, 0, w, h);
    pen.drawImage(canvas, 0, i ? h - canvas.height : -Math.round(left * canvas.height / canvas.clientHeight));
  };

  const draw = () => {
    if (gl.isContextLost()) return;
    const set = open(tallView.matches ? 'tall' : 'wide');
    if (set !== current) {
      if (current) { for (const { t } of textures.values()) gl.deleteTexture(t); for (const t of maps.values()) gl.deleteTexture(t); }
      for (const { image } of ready) image.close();
      current = set; textures = new Map(); maps = new Map(); busy = new Set(); ready = []; shown = '';
    }
    spot = fine(picture(now));
    const worked = upload();
    stock(set, spot);
    if (ready.length) run();
    if (!textures.size) return;
    let i = Math.min(Math.floor(spot), COUNT - 2), part = spot - i;
    if (!textures.has(i) || !textures.has(i + 1) || !set.motion) {
      i = [...textures.keys()].reduce((a, b) => Math.abs(b - spot) < Math.abs(a - spot) ? b : a); part = 0;
    } else if (part > .9995) { i++; part = 0; }
    const a = textures.get(i), b = part ? textures.get(i + 1) : a;
    // Drawing more dots than the picture holds only costs battery.
    const cw = canvas.clientWidth, ch = canvas.clientHeight - above, dots = Math.min(devicePixelRatio || 1, 1 / Math.max(cw / a.w, ch / a.h));
    const w = Math.round(cw * dots), h = Math.round((ch + above) * dots), 
      dark = above ? [.95 * tint, ...[.24 * screen, 0].map(more => (canvas.clientHeight - above - screen + tallest + 2.6 * rem + more) * dots)] : [0, 1, 0],
      id = [i, part.toFixed(4), w, h, ...dark.map(x => x.toFixed(2)), above && left].join();
    if (id === shown) return;
    shown = id;
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    const cover = Math.max(cw / a.w, ch / a.h);
    gl.uniform2f(place.crop, cw / a.w / cover, ch / a.h / cover);
    gl.uniform3f(place.shade, ...dark); gl.uniform1f(place.lift, above / (ch + above)); gl.uniform1f(place.part, part); gl.uniform1f(place.ratio, a.w / a.h);
    const map = part && chart(set, i);
    [a.t, b.t, map || null].forEach((t, k) => { gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, t); });
    gl.activeTexture(gl.TEXTURE0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    edges.forEach(copy);
    // On a quiet frame, get the next pair's movement ready.
    const ahead = i + heading;
    if (!worked && set.motion && ahead >= 0 && ahead < set.motion.pairs) chart(set, ahead);
  };

  // Everything follows the scroll on a soft spring, so a notched mouse wheel still glides.
  let now = null, speedNow = 0, last = 0, ticking = false, pace = 1, before = 0, above = 0, screen = 1, rem = 16, tint = 0, tallest = 0, left = 0;
  const step = time => {
    ticking = false;
    screen = track.querySelector('.opening').offsetHeight;
    const end = stops.at(-1)[0];
    const goal = clamp(scrollY / screen / pace, 0, end), gone = scrollY > track.offsetHeight;
    left = Math.max(0, scrollY - end * pace * screen);  // how far the room has scrolled away
    const jumped = Math.abs(goal - before) > 1.5;  // a menu link, so cut there instead of racing past everything
    const gap = last ? Math.min(.1, (time - last) / 1000) : 1 / 60;
    before = goal;
    if (now === null || gone || jumped) { now = goal; speedNow = 0; } else {
      const spring = touch.matches ? 10 : 8;  // a finger already glides, a wheel needs more help
      const off = now - goal, pull = (speedNow + spring * off) * gap, ease = Math.exp(-spring * gap);
      now = goal + (off + pull) * ease;
      speedNow = (speedNow - spring * pull) * ease;
      if (Math.abs(goal - now) < .0002 && Math.abs(speedNow) < .002) { now = goal; speedNow = 0; }
    }
    if (goal !== now) heading = goal > now ? 1 : -1;
    hello.style.opacity = 1 - fade(now, .03, .18);
    more.style.opacity = 1 - fade(now, .03, .14);
    let shade = 0, sum = 0, high = 0;
    for (const [w, from, to] of steps) {
      const come = fade(now, from - .2, from), leave = to === end ? 0 : fade(now, to, to + .2);
      w.style.opacity = come * (1 - leave);
      w.style.translate = `0 ${((1 - come - leave) * 1.75).toFixed(3)}rem`;
      // On a phone the shade comes and goes with the words, so the room shows in between.
      const dark = fade(now, from - .5, from - .1) * (to === end ? 1 : 1 - fade(now, to + .1, to + .5));
      shade = Math.max(shade, dark); sum += dark;
      if (dark) high += dark * w.offsetHeight / screen;
    }
    root.style.setProperty('--shade', tallView.matches ? shade : fade(now, 2.2, 2.8));
    if (sum) root.style.setProperty('--high', `${(high / sum * 100).toFixed(1)}svh`);  // only as tall as the words
    // Behind an iPhone's bars the shade is part of the picture. As a layer, Safari would take its colour.
    tint = shade; if (sum) tallest = high / sum * screen;
    if (!gone) draw();
    last = now === goal ? 0 : time;
    if (now !== goal) run();
  };
  const run = () => { if (!ticking && root.classList.contains('live')) { ticking = true; requestAnimationFrame(step); } };
  // Only Safari 27 and later on iPhone. That is where this was tested, and style.css says why.
  const bleeds = +(navigator.userAgent.match(/iPhone.* Version\/(\d+)/) || [])[1] >= 27 && CSS.supports('animation-timeline', 'scroll()');
  const measure = () => {
    above = parseFloat(getComputedStyle(stage).getPropertyValue('--above')) || 0;
    rem = parseFloat(getComputedStyle(root).fontSize);
    run();
  };
  const setup = () => {
    root.classList.toggle('live', !calm.matches);
    root.classList.toggle('bleed', bleeds && !calm.matches);
    if (bleeds && !edges.length) {
      for (let i = 0; i < 2; i++) edges.push(Object.assign(document.createElement('canvas'), { className: 'edge', ariaHidden: 'true' }));
      track.prepend(...edges);
    }
    if (calm.matches) for (const w of words) w.style.opacity = w.style.translate = '';
    pace = +getComputedStyle(track).getPropertyValue('--pace') || 1;
    shown = ''; now = null; measure();
  };

  if (gl && prepare()) {
    canvas.addEventListener('webglcontextlost', e => e.preventDefault());
    canvas.addEventListener('webglcontextrestored', () => { prepare(); run(); });
    addEventListener('scroll', run, { passive: true });
    addEventListener('resize', measure);
    calm.addEventListener('change', setup);
    touch.addEventListener('change', setup);
    setup();
  }
}

// The bar marks where you are, and shows the name once the sign is out of view.
{
  const links = [...document.querySelectorAll('.bar nav a')], places = links.map(a => document.querySelector(a.hash));
  const mark = () => {
    const here = places.findLastIndex(place => place.getBoundingClientRect().top < innerHeight * .5);
    links.forEach((a, i) => i === here ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    document.documentElement.classList.toggle('past', scrollY > innerHeight * .5);
  };
  addEventListener('scroll', mark, { passive: true });
  addEventListener('resize', mark);
  mark();
}
