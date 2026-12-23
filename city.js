/* Draws Port Margin as a toy city on a canvas. City.show(game, year) changes what is standing. */
const City = (() => {
  const cv = document.getElementById('city'), cx = cv.getContext('2d');
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  let W = 0, H = 0, u = 20, ox = 0, oy = 0, want = [], live = new Map(), cars = [], pin = null, water = 0, waterTo = 0, roadW = 0.9, roadTo = 0.9, flags = {}, last = 0;
  const P = (x, y, z = 0) => [ox + (x - y) * u, oy + (x + y) * u / 2 - z * u];
  const poly = (pts, fill) => { cx.fillStyle = fill; cx.beginPath(); pts.forEach((p, i) => i ? cx.lineTo(...p) : cx.moveTo(...p)); cx.closePath(); cx.fill(); };
  const flat = (x, y, w, d, c, z = 0) => poly([P(x, y, z), P(x + w, y, z), P(x + w, y + d, z), P(x, y + d, z)], c);
  const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); return `rgb(${[n >> 16, n >> 8 & 255, n & 255].map(v => Math.round(k < 1 ? v * k : v + (255 - v) * (k - 1))).join()})`; };
  function box(x, y, w, d, h, c, o = {}) {
    if (h < 0.02) return; const z = o.z || 0;
    poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], shade(c, 0.86));
    poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], shade(c, 0.68));
    flat(x, y, w, d, o.roof || shade(c, 1.25), z + h);
    if (o.win) for (let f = 0.22; f + 0.2 < h; f += 0.42) {
      const n = Math.max(2, Math.round(w / 0.32)), m = Math.max(2, Math.round(d / 0.32));
      for (let i = 0; i < n; i++) { const a = x + w * (i + .25) / n, b = a + w * .5 / n; poly([P(a, y + d, f), P(b, y + d, f), P(b, y + d, f + .2), P(a, y + d, f + .2)], o.win); }
      for (let i = 0; i < m; i++) { const a = y + d * (i + .25) / m, b = a + d * .5 / m; poly([P(x + w, a, f), P(x + w, b, f), P(x + w, b, f + .2), P(x + w, a, f + .2)], shade(o.win, .8)); }
    }
  }
  function house(x, y, w, d, h, c, roof) {
    box(x, y, w, d, h, c); const t = h * .75, m = y + d / 2;
    poly([P(x + w, y, h), P(x + w, y + d, h), P(x + w, m, h + t)], shade(c, .68));
    poly([P(x, y, h), P(x + w, y, h), P(x + w, m, h + t), P(x, m, h + t)], shade(roof, 1.2));
    poly([P(x, y + d, h), P(x + w, y + d, h), P(x + w, m, h + t), P(x, m, h + t)], roof);
  }
  function tree(x, y, s) {
    const [a, b] = P(x, y); cx.fillStyle = '#7a4b3a'; cx.fillRect(a - u * .04, b - u * .3 * s, u * .08, u * .3 * s);
    for (const [dx, dy, r, c] of [[0, .5, .3, '#3f8f4f'], [-.07, .57, .2, '#62b364']]) { cx.fillStyle = c; cx.beginPath(); cx.arc(a + dx * u * s, b - dy * u * s, r * u * s, 0, 7); cx.fill(); }
  }
  function bowl(x, y, r, h) {
    const e = (z, k, c) => { const [a, b] = P(x, y, z); cx.fillStyle = c; cx.beginPath(); cx.ellipse(a, b, r * k * u * 1.35, r * k * u * .68, 0, 0, 7); cx.fill(); };
    const [a, b] = P(x, y), rx = r * u * 1.35; e(0, 1, '#c9442f'); cx.fillStyle = '#e25b3f'; cx.fillRect(a - rx, b - h * u, rx * 2, h * u);
    e(h, 1, '#fff4e2'); e(h, .88, '#5b4b8a'); e(h * .6, .7, '#58b35a'); 
    const q = P(x, y, h * .6); cx.strokeStyle = '#fff'; cx.lineWidth = Math.max(1, u * .05); cx.beginPath(); cx.ellipse(q[0], q[1], r * u * .3, r * u * .15, 0, 0, 7); cx.stroke();
  }
  const add = (key, x, y, w, d, h, draw) => want.push({ key, x, y, w, d, h, draw });
  function plan(g, y) {
    want = []; const on = id => has(g, id), age = id => on(id) ? y - CH[id].year : 0;
    const B = (k, x, yy, w, d, h, c, win = '#4b3b78', roof) => add(k, x, yy, w, d, h, (i, z) => box(x, yy, w, d, z, c, { win, roof }));
    const Hs = (k, x, yy, c, r, h = .42) => add(k, x, yy, .75, .62, h, (i, z) => house(x, yy, .75, .62, z, c, r));
    const T = (x, yy, s = 1) => add('t' + x + '-' + yy, x, yy, .1, .1, s, (i, z) => z > .05 && tree(x, yy, z));
    [[.5, .5, 2.6, '#f4f0ff'], [2.2, .5, 3.9, '#ff8a65'], [3.9, .5, 3, '#b8a6f2'], [.5, 2.3, 1.7, '#ffd0c2'], [2.2, 2.3, 2.4, '#fffaf0'], [3.9, 2.3, 1.9, '#5cc2bb']].forEach(([a, b, h, c], i) => B('d' + i, a, b, 1.3, 1.25, h, c));
    // station quarter: small houses until apartments are allowed
    const grow = on('zone') ? Math.min(1, .25 + age('zone') / 8) * (on('cap') ? .75 : 1) : 0;
    [[7.3, .5], [8.5, .5], [9.7, .5], [7.3, 1.8], [8.5, 1.8], [9.7, 1.8]].forEach(([a, b], i) => {
      const t = grow > .2 + i * .1; Hs('s' + i, a + .1, b + .15, '#fff1dc', '#e2674b', t ? 0 : .42);
      B('z' + i, a, b, .95, .95, t ? 1.4 + (i * 7 % 5) * .22 + grow * .5 : 0, ['#ffb09c', '#fffaf0', '#8fd4ce', '#c9baf7', '#ff9d7c', '#f4f0ff'][i]); });
    add('stn', 7.7, 3.15, 2.4, .6, .5, (i, z) => { box(7.7, 3.15, 2.4, .6, z, '#fffaf0', { roof: '#d9382e' }); });
    // west side: rentals, shops, city homes, nursery
    const lost = on('cap') ? (age('cap') > 6 ? 2 : age('cap') > 1 ? 1 : 0) : 0;
    [[.5, 6.3], [1.7, 6.3], [.5, 7.4]].forEach(([a, b], i) => B('r' + i, a, b, .9, .8, 1.1, 3 - i <= lost ? '#a59fb0' : '#ffc4b3', 3 - i <= lost ? '#7f798c' : '#4b3b78'));
    for (let i = 0; i < 4; i++) add('shop' + i, .5 + i * .72, 5.15, .6, .6, on('shops') || i < 2 ? .45 : 0, (it, z) => { const x = .5 + i * .72; box(x, 5.15, .6, .6, z, ['#fffaf0', '#5cc2bb', '#ff8a65', '#c9baf7'][i], { roof: '#fff' }); if (z > .2) flat(x, 5.75, .6, .22, i % 2 ? '#d9382e' : '#33a39c', z * .75); });
    [[3.8, 5.2], [4.8, 5.2], [3.8, 6.4], [4.8, 6.4]].forEach(([a, b], i) => { B('c' + i, a, b, .82, .85, on('build') ? 1.35 + i % 2 * .3 : on('land') && i === 3 ? .9 : 0, '#33a39c', '#eafffb'); if (!on('build')) T(a + .4, b + .5, .8); });
    add('kid', 3.2, 7.5, 1.6, .7, on('kids') ? .5 : 0, (i, z) => { if (z < .05) return; box(3.2, 7.5, 1.6, .7, z, '#ff8a65', { roof: '#fff' }); box(3.35, 7.65, .4, .4, .25, '#8f7be0', { z }); box(4.1, 7.65, .4, .4, .25, '#33a39c', { z }); });
    if (!on('kids')) { T(3.4, 7.8); T(4.4, 7.9, .8); }
    // ball ground
    const stay = on('pay') || on('lease') && g.lease !== false, gone = g.picks.length >= 3 && !stay;
    add('bowl', 7.4, 5.2, 3, 2.6, stay ? 1 : gone ? 0 : .3, (i, z) => { if (z > .04) bowl(8.95, 6.45, 1 + Math.min(1, z) * .25, z); });
    if (gone) { T(8, 6); T(9.6, 6.9); T(9, 5.8, .8); }
    // River District
    [.5, 1.5, 2.5, 3.5, 4.5, 7.3, 8.3, 9.3].forEach((a, i) => { const out = on('move') && i % 3 === 1; Hs('h' + i, a, 8.75, i % 2 ? '#fff1dc' : '#ffd9cc', i % 3 ? '#8f7be0' : '#e2674b', out ? 0 : .4); if (out) T(a + .4, 9.1, .9); });
    if (on('wall')) { if (y > 5) [[1.1, 8.1], [2.1, 8.1], [9.8, 8.1]].forEach(([a, b], i) => Hs('new' + i, a, b, '#fff', '#33a39c', on('price') ? 0 : .4)); }
    add('wallA', 0, 9.6, 6, .3, on('wall') ? .55 : .1, (i, z) => box(0, 9.6, 6, .3, z, '#cbbfae'));
    add('wallB', 7, 9.6, 6, .3, on('wall') ? .55 : .1, (i, z) => box(7, 9.6, 6, .3, z, '#cbbfae'));
    if (on('marsh')) [[.6, 11.5], [1.6, 11.75], [2.7, 11.5], [3.8, 11.7], [5, 11.5], [7.8, 11.6], [9, 11.5], [10.2, 11.7], [11.4, 11.5]].forEach(([a, b], i) => add('m' + i, a, b, .3, .1, 1, (it, z) => { const [q, r] = P(a, b); cx.strokeStyle = '#2f7d43'; cx.lineWidth = Math.max(1.2, u * .07); for (let k = -3; k < 4; k++) { cx.beginPath(); cx.moveTo(q + k * u * .09, r); cx.lineTo(q + k * u * .13, r - u * (.45 + (k & 1) * .15) * z); cx.stroke(); } if (i % 4 === 1) { cx.fillStyle = '#fff'; cx.fillRect(q + u * .5, r - u * .75 * z, u * .07, u * .75 * z); cx.beginPath(); cx.ellipse(q + u * .4, r - u * .5 * z, u * .24, u * .12, .3, 0, 7); cx.fill(); cx.fillStyle = '#e2674b'; cx.fillRect(q + u * .56, r - u * .76 * z, u * .22, u * .06); } }));
    if (on('price')) [[2.35, 9.45], [8.1, 9.45]].forEach(([a, b], i) => add('p' + i, a, b, .1, .2, .9, (it, z) => { const [q, r] = P(a, b); cx.fillStyle = '#231942'; cx.fillRect(q - u * .04, r - u * z, u * .08, u * z); cx.fillStyle = '#fff'; cx.fillRect(q - u * .3, r - u * 1.2 * z, u * .6, u * .42); cx.fillStyle = '#2496b8'; cx.fillRect(q - u * .3, r - u * .98 * z, u * .6, u * .16); }));
    if (on('toll')) [5.65, 7.15].forEach((a, i) => add('g' + i, a, 3.75, .15, 1.3, 1, (it, z) => { box(a, 3.85, .13, .13, z, '#d9382e'); box(a, 4.95, .13, .13, z, '#d9382e'); box(a, 3.85, .13, 1.23, .22, '#d9382e', { z: z }); }));
    [[6.05, .3], [10.8, 7.9], [12.5, 1.2], [12.6, 3.2], [12.5, 6], [12.6, 8.2]].forEach(([a, b]) => { if (!(on('cut') && b > 3 && b < 7)) T(a > 11 && on('road') ? 12.85 : a, b, .9); });
    const m = metrics(g, y), n = Math.round(Math.max(8, Math.min(44, 8 + (m.c - 30) * 3)));
    flags = { bus: on('bus') || on('free') ? (on('bus') ? 4 : 2) : 1, lane: on('bus'), ad: on('road') };
    roadTo = on('road') ? 1.7 : .9;
    while (cars.length < n) cars.push({ r: cars.length % 3, t: Math.random(), dir: cars.length % 2 ? 1 : -1, c: ['#ffffff', '#d9382e', '#8f7be0', '#33a39c', '#ff8a65'][cars.length % 5] });
    cars.length = n; cars.v = Math.max(.35, 1.9 - (m.c - 30) * .13);
    const keep = new Set(want.map(i => i.key));
    want.forEach(i => { const o = live.get(i.key); i.z = o ? o.z : first ? i.h : 0; live.set(i.key, i); });
    live.forEach((v, k) => { if (!keep.has(k)) v.h = 0; });
    first = false;
  }
  let first = true, ebb = 0;
  function draw(now) {
    const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; const snap = still.matches;
    if (!W) return; cx.clearRect(0, 0, W, H);
    roadW += (roadTo - roadW) * (snap ? 1 : Math.min(1, dt * 3)); water += (waterTo - water) * (snap ? 1 : Math.min(1, dt * 1.2));
    // the plate the city stands on
    poly([P(0, 12), P(13, 12), P(13, 12, -.7), P(0, 12, -.7)], '#4f8f49'); poly([P(13, 0), P(13, 12), P(13, 12, -.7), P(13, 0, -.7)], '#3c7440');
    flat(0, 0, 13, 12, '#97cf6a'); flat(0, 0, 6, 4, '#e9e2f5'); flat(7, 0, 4, 4, '#c8e2a0');
    poly([P(0, 11.3, 0), P(0, 11.3, -.7), P(0, 9.9, -.7), P(0, 9.9)], '#1c7f97');
    flat(0, 9.9, 13, 1.4, '#2aa3bd'); poly([P(13, 9.9), P(13, 11.3), P(13, 11.3, -.7), P(13, 9.9, -.7)], '#1b7d95');
    for (let i = 0; i < 9; i++) { const a = ((i * 1.5 + (snap ? 0 : now / 2600)) % 12.4); flat(a, 10.2 + (i * 5 % 4) * .27, .5, .05, '#8fdbe6'); }
    const road = '#54496b'; flat(0, 4, 13, .9, road); flat(6, 0, .9, 9.9, road); flat(11, 0, roadW, 9.9, road);
    box(6, 9.8, .9, 1.6, .06, '#8a7f9c', { roof: road }); box(11, 9.8, roadW, 1.6, .06, '#8a7f9c', { roof: road }); flat(6, 11.3, .9, .7, road); flat(11, 11.3, roadW, .7, road);
    if (flags.lane) flat(0, 4.55, 13, .33, '#d9382e');
    for (let i = .2; i < 13; i += .8) flat(i, 4.43, .35, .04, '#f7efff');
    for (let i = .2; i < 11.6; i += .8) { flat(6.43, i, .04, .35, '#f7efff', .06 * (i > 9.8)); flat(11 + roadW / 2, i, .04, .35, '#f7efff', .06 * (i > 9.8)); }
    const list = []; live.forEach((i, k) => { i.z += (i.h - i.z) * (snap ? 1 : Math.min(1, dt * 3.2)); if (i.z < .02 && i.h === 0) return live.delete(k); list.push([i.x + i.w / 2 + i.y + i.d / 2, () => i.draw(i, i.z)]); });
    cars.forEach((c, i) => { if (!snap) c.t = (c.t + dt * c.dir * cars.v * (.045 + i % 4 * .004) + 1) % 1; const L = c.r ? 11.4 : 12.4, p = c.t * L, s = c.dir > 0;
      if (!c.r) { const y = flags.lane ? 4.12 : s ? 4.56 : 4.1; list.push([p + .25 + y + .13, () => car(p, y, .5, .26, c.c)]); }
      else { const base = c.r === 1 ? 6 : 11, w = c.r === 1 ? .9 : roadW, x = base + (s ? .12 : w - .4) + (w > 1.2 && i % 2 ? (s ? .4 : -.4) : 0); list.push([x + .13 + p + .25, () => car(x, p, .26, .5, c.c)]); } });
    for (let i = 0; i < flags.bus; i++) { const p = ((snap ? 0 : now / 16000) + i / flags.bus) % 1 * 11.9; list.push([p + .5 + 4.75, () => { box(p, 4.58, 1, .3, .42, '#d9382e', { z: .05, roof: '#fff' }); poly([P(p + .1, 4.88, .24), P(p + .9, 4.88, .24), P(p + .9, 4.88, .4), P(p + .1, 4.88, .4)], '#ffe9e2'); }]); }
    list.sort((a, b) => a[0] - b[0]).forEach(i => i[1]());
    if (water > .02) { cx.globalAlpha = .78; poly([P(0, 11.9, water * .5), P(13, 11.9, water * .5), P(13, 11.9 - 4.2 * water, water * .5), P(0, 11.9 - 4.2 * water, water * .5)], '#2aa3bd'); cx.globalAlpha = 1; }
    if (pin) { const [a, b] = P(pin[0], pin[1], pin[2] + (snap ? 0 : Math.sin(now / 350) * .12)); cx.font = `700 ${Math.max(13, u * .62)}px Rubik, sans-serif`; const w = cx.measureText(pin[3]).width + 20, h = Math.max(24, u * 1.15), x = Math.max(4, Math.min(W - w - 4, a - w / 2)); cx.fillStyle = '#231942'; cx.beginPath(); cx.roundRect(x, b - h - 8, w, h, h / 2); cx.moveTo(a - 7, b - 9); cx.lineTo(a, b); cx.lineTo(a + 7, b - 9); cx.fill(); cx.fillStyle = '#fff'; cx.textBaseline = 'middle'; cx.fillText(pin[3], x + 10, b - h / 2 - 7); }
  }
  function car(x, y, w, d, c) { box(x, y, w, d, .16, c, { z: .05 }); box(x + w * .22, y + d * .22, w * .56, d * .56, .12, '#3d3160', { z: .21 }); }
  function loop(t) { draw(t); if (!still.matches) requestAnimationFrame(loop); }
  function size() { const r = cv.getBoundingClientRect(), k = Math.min(2, devicePixelRatio || 1); if (!r.width) return; W = r.width; H = r.height; cv.width = W * k; cv.height = H * k; cx.setTransform(k, 0, 0, k, 0, 0); u = Math.min(W / 25.4, H / 17.4); ox = W / 2 - u * .5; oy = H - u * 13.4; if (still.matches) draw(0); }
  const pins = [[8.9, 2, 2.6, 'Station quarter'], [6.4, 4.4, 1, 'Main Avenue'], [8.95, 6.4, 1.6, 'Otters ground'], [2.8, 1, 4.6, 'City hall'], [3, 9, 1.4, 'River District']];
  const ro = new ResizeObserver(size); ro.observe(cv); size(); requestAnimationFrame(loop);
  still.addEventListener('change', () => requestAnimationFrame(loop));
  return { show(g, y, p = null, flooded = false) { plan(g, y); pin = p === null ? null : pins[p]; waterTo = flooded ? 1 : 0; clearTimeout(ebb); if (flooded && !still.matches) ebb = setTimeout(() => waterTo = 0, 7000); if (still.matches) requestAnimationFrame(draw); } };
})();
