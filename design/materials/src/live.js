/* One artwork, three materials. The flow direction comes from the artwork itself (see fields.py). */
(() => {
  const C = window.LOOK, $ = s => document.querySelector(s), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cv = $('#art'), over = $('#line'), g2 = over.getContext('2d'), gl = cv.getContext('webgl', { alpha: false, antialias: false });
  const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
  const plain = e => { console.error(e); document.body.classList.add('plain'); };
  const MODE = { silk: 0, wind: 1, ink: 2 }[C.name];
  const FS = `precision highp float;
  uniform sampler2D A, F, N; uniform vec2 R, O, S; uniform float T, I; uniform vec4 P; uniform vec3 K, B;
  float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
  float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
  float lum(vec3 c){return dot(c,vec3(.3,.59,.11));}
  void main(){
    vec2 s=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y), u=O+s*S, a=vec2(1.5,1.); vec3 f=texture2D(F,u).rgb; vec2 v=(f.rg*2.-1.); float c=smoothstep(.25,.8,f.b); vec3 col; float key=0., shade=1.;
    #if MODE==0
      // Taut thread: a pluck runs out along the threads and dies away.
      float age=T-P.z, d=length((u-P.xy)*a), w=exp(-age*1.5)*exp(-d*5.5)*smoothstep(0.,.05,age)*sin(age*34.-d*46.);
      vec2 n=vec2(-v.y,v.x); col=texture2D(A,u+n*w*.0075/a).rgb;
      float th=max(max(col.r-col.g,col.b-col.g*.98),0.); key=smoothstep(.035,.11,th);
      shade=clamp(lum(col)/.29,.35,1.12);
      float day=noise(u*vec2(2.2,1.6)+vec2(T*.05,T*.03)); col*=mix(.86,1.16,smoothstep(.2,.8,day));
    #elif MODE==1
      // Gusts travel over the field. Blades lean along their own direction and catch the sun.
      vec2 q=u*a; float gust=smoothstep(.42,.8,noise(q*2.1-vec2(T*.26,-T*.1))*.7+noise(q*5.-vec2(T*.5,-T*.16))*.3);
      float sway=(gust*.9+.25)*(sin(T*2.1+q.x*19.+q.y*13.)*.6+sin(T*3.4+q.x*41.)*.4); float touch=exp(-pow(length((u-P.xy)*a)*7.,2.))*P.w;
      col=texture2D(A,u+v*(sway*.0021+touch*.006*sin(T*7.))/a).rgb; col*=1.+gust*.42*smoothstep(.08,.5,lum(col))+touch*.35;
      key=smoothstep(.25,.4,lum(texture2D(A,u+v*sway*.0021/a).rgb)); shade=clamp(.84+lum(col)*.9,.8,1.08);
    #else
      // Pigment drifts along the streamlines. Two offset samples trade places so it never jumps.
      float t0=T*.085+noise(u*7.)*.9, p0=fract(t0), p1=fract(t0+.5), w=abs(p0*2.-1.); vec2 k=v*c*.016/a;
      vec3 a0=texture2D(A,u-k*(p0-.5)).rgb, a1=texture2D(A,u-k*(p1-.5)).rgb; col=mix(a0,a1,smoothstep(.3,.7,w)); shade=1.;
    #endif
    // On a phone the art settles into calm ground behind the menu and the words.
    if(R.x<R.y){ float y=s.y/R.y; col=mix(col,B,max(smoothstep(.50,.70,y)*.97,(1.-smoothstep(.02,.15,y))*.8)); key*=1.-smoothstep(.5,.6,y); shade=1.; }
    float nm=texture2D(N,s/R).a*I; col=mix(col,K*shade,nm*(1.-key));
    gl_FragColor=vec4(col,1.);
  }`;
  Promise.all([load(C.art), load(C.field), document.fonts.load(C.font.replace('$', 100))]).then(([art, field]) => {
    if (!gl) return plain('No WebGL');
    const mk = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); return o; };
    const pr = gl.createProgram(); gl.attachShader(pr, mk(gl.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}')); gl.attachShader(pr, mk(gl.FRAGMENT_SHADER, `#define MODE ${MODE}\n` + FS)); gl.bindAttribLocation(pr, 0, 'p'); gl.linkProgram(pr); gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const U = Object.fromEntries('A F N R O S T I P K B'.split(' ').map(n => [n, gl.getUniformLocation(pr, n)]));
    const tex = (unit, src) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); };
    tex(0, art); tex(1, field); gl.uniform1i(U.A, 0); gl.uniform1i(U.F, 1); gl.uniform1i(U.N, 2); gl.uniform3f(U.K, ...C.ink); gl.uniform3f(U.B, ...C.ground);
    const FW = field.width, FH = field.height, fc = Object.assign(document.createElement('canvas'), { width: FW, height: FH }).getContext('2d', { willReadFrequently: true }); fc.drawImage(field, 0, 0); const fd = fc.getImageData(0, 0, FW, FH).data;
    const dir = (u, v) => { const x = Math.min(FW - 1.01, Math.max(0, u * FW - .5)), y = Math.min(FH - 1.01, Math.max(0, v * FH - .5)), i = x | 0, j = y | 0, a = x - i, b = y - j; let r = 0, s = 0; for (const [p, q, w] of [[i, j, (1 - a) * (1 - b)], [i + 1, j, a * (1 - b)], [i, j + 1, (1 - a) * b], [i + 1, j + 1, a * b]]) { const k = (q * FW + p) * 4; r += (fd[k] - 127.5) * w; s += (fd[k + 1] - 127.5) * w; } const l = Math.hypot(r, s) || 1; return [r / l, s / l]; };

    let W, H, dpr, view, name, lines = [], pluck = [0, 0, -99, 0], first = true;
    const toUV = (x, y) => [view.ox + x * view.k / 1536, view.oy + y * view.k / 1024], toXY = ([u, v]) => [(u - view.ox) * 1536 / view.k, (v - view.oy) * 1024 / view.k];
    function size() {
      W = innerWidth; H = cv.clientHeight; dpr = Math.min(2, devicePixelRatio || 1); const phone = W < 760;
      for (const c of [cv, over]) { c.width = W * dpr; c.height = H * dpr; } gl.viewport(0, 0, cv.width, cv.height);
      const [fx, fy, zoom] = phone ? C.phone : C.wide, k = Math.min(1536 / W, 1024 / H) / zoom, vw = W * k / 1536, vh = H * k / 1024; view = { k, ox: Math.min(1 - vw, Math.max(0, fx - vw / 2)), oy: Math.min(1 - vh, Math.max(0, fy - vh / 2)) };
      gl.uniform2f(U.R, cv.width, cv.height); gl.uniform2f(U.O, view.ox, view.oy); gl.uniform2f(U.S, k / 1536 / dpr, k / 1024 / dpr);
      const n = document.createElement('canvas'); n.width = cv.width; n.height = cv.height; const x = n.getContext('2d'), pad = Math.max(20, Math.min(64, W * .036)); x.scale(dpr, dpr); x.fillStyle = '#fff';
      const T = phone ? C.namePhone : C.name2; const set = s => { x.font = C.font.replace('$', s); if ('letterSpacing' in x) x.letterSpacing = C.track * s + 'px'; }; set(100); const s = Math.min(T.w * W - (T.w > .9 ? pad * 2 : 0), W - pad * 2) / x.measureText(T.lines.reduce((a, b) => x.measureText(a).width > x.measureText(b).width ? a : b)).width * 100; set(s);
      const y = T.bottom ? H - T.bottom : T.top + s * C.cap; T.lines.forEach((l, i) => x.fillText(l, pad - s * C.nudge, T.bottom ? y - (T.lines.length - 1 - i) * s * C.lead : y + i * s * C.lead));
      tex(2, n); name = n; const r = document.documentElement.style; r.setProperty('--under', (T.bottom ? y : y + (T.lines.length - 1) * s * C.lead) + 'px');
    }
    // Follow the strokes from any point, both ways, until they leave the sheet or wind into a centre.
    function trace(u, v) {
      const go = sgn => { const p = []; let x = u, y = v, [a, b] = dir(x, y); a *= sgn; b *= sgn; for (let i = 0; i < 1500; i++) { let [c, d] = dir(x, y); if (c * a + d * b < 0) { c = -c; d = -d; } if (i > 2 && c * a + d * b < .82) break; a = a * .72 + c * .28; b = b * .72 + d * .28; const l = Math.hypot(a, b) || 1; a /= l; b /= l; x += a * 2.4 / 1536; y += b * 2.4 / 1024; if (x < -.01 || x > 1.01 || y < -.01 || y > 1.01) break; p.push([x, y]); if (i > 90 && i % 9 === 0) { const q = p[p.length - 90]; if (Math.hypot((q[0] - x) * 1.5, q[1] - y) < C.tight) break; } } return p; };
      return [go(1), go(-1)];
    }
    function touch(px, py, now) { const [u, v] = toUV(px, py); if (C.name === 'silk') { pluck = [u, v, still ? -99 : now / 1000, 0]; return; } lines.push({ at: [u, v], p: trace(u, v), t: now }); if (lines.length > C.keep) lines.shift(); }
    function stroke(pts, n) { g2.beginPath(); for (let i = 0; i < n; i++) { const [x, y] = toXY(pts[i]); i ? g2.lineTo(x, y) : g2.moveTo(x, y); } }
    function drawLines(now) {
      g2.setTransform(dpr, 0, 0, dpr, 0, 0); g2.clearRect(0, 0, W, H); g2.lineCap = g2.lineJoin = 'round';
      for (const l of lines) { const q = still ? 1 : Math.min(1, (now - l.t) / C.ms), e = 1 - (1 - q) ** 2.4; for (const pts of l.p) { const n = Math.floor(pts.length * e); if (n < 2) continue; for (const [w, col, dx, dy] of C.pen) { g2.save(); g2.translate(dx, dy); stroke(pts, n); g2.lineWidth = w; g2.strokeStyle = col; g2.stroke(); g2.restore(); } } }
      // The name stays on top of every line.
      if (lines.length) { g2.setTransform(1, 0, 0, 1, 0, 0); g2.globalCompositeOperation = 'destination-out'; g2.drawImage(name, 0, 0); g2.globalCompositeOperation = 'source-over'; }
    }
    let ptr = [0, 0, 0], on = 0, t0 = performance.now();
    function draw(now) { const t = still ? 12 : now / 1000; on += (ptr[2] - on) * .06; gl.uniform1f(U.T, t); gl.uniform1f(U.I, still || document.hidden ? 1 : Math.min(1, Math.max(0, (now - t0 - 250) / 1100))); if (C.name === 'silk') gl.uniform4f(U.P, ...pluck); else gl.uniform4f(U.P, ptr[0], ptr[1], 0, on); gl.drawArrays(gl.TRIANGLES, 0, 3); drawLines(now); }
    function frame(now) { requestAnimationFrame(frame); if (document.hidden) return; if (first && now - t0 > 1300) { first = false; const [u, v] = innerWidth < 760 ? C.startPhone : C.start; touch(...toXY([u, v]), now); } if (scrollY < H) draw(now); }
    size(); if (still) touch(...toXY(innerWidth < 760 ? C.startPhone : C.start), 0); draw(performance.now()); if (!still) requestAnimationFrame(frame);
    $('.open').addEventListener('click', e => { if (e.target.closest('a')) return; first = false; touch(e.clientX, e.clientY + scrollY, performance.now()); if (still) draw(0); });
    addEventListener('pointermove', e => { ptr = [...toUV(e.clientX, e.clientY + scrollY), 1]; }); document.documentElement.addEventListener('pointerleave', () => { ptr[2] = 0; });
    let q; addEventListener('resize', () => { clearTimeout(q); q = setTimeout(() => { size(); draw(performance.now()); }, 120); });
    window.__ready = 1;
  }).catch(plain);
})();
