// Bar charts (one series, values from data-series) with hover tooltips, and the nav highlight.
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const tip = document.querySelector('.tip');
  const el = (name, attrs, parent) => {
    const e = document.createElementNS(NS, name);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const fmt = (v, unit) => unit === '$' ? '$' + v.toFixed(2) : v.toFixed(1) + ' ' + unit;
  // a "nice" tick step (1, 2 or 5 times a power of ten) giving at most 5 intervals above the data
  const niceStep = v => { const r = v / 5, p = Math.pow(10, Math.floor(Math.log10(r))); for (const m of [1, 2, 5, 10]) if (m * p >= r) return m * p; };

  function draw(plot) {
    const data = JSON.parse(plot.dataset.series), unit = plot.dataset.unit, est = plot.dataset.estimate;
    plot.innerHTML = '';
    const W = plot.clientWidth, H = plot.clientHeight, L = 44, R = 8, T = 22, B = 26;
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': plot.closest('figure').querySelector('h3').textContent }, plot);
    const defs = el('defs', {}, svg);
    const pat = el('pattern', { id: 'hatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, defs);
    el('rect', { width: 6, height: 6, fill: 'rgba(235,98,99,0.18)' }, pat);
    el('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: '#eb6263', 'stroke-width': 2 }, pat);

    const top = Math.max(...data.map(d => d[1])), step = niceStep(top), ticks = Math.ceil(top / step), max = step * ticks;
    const y = v => T + (H - T - B) * (1 - v / max);
    const grid = el('g', { class: 'grid axis' }, svg);
    for (let i = 0; i <= ticks; i++) {
      const v = step * i, yy = y(v);
      el('line', { x1: L, x2: W - R, y1: yy, y2: yy }, grid);
      const t = el('text', { x: L - 8, y: yy + 4, 'text-anchor': 'end' }, grid);
      t.textContent = unit === '$' ? '$' + Math.round(v) : Math.round(v);
    }
    const n = data.length, slot = (W - L - R) / n, bw = Math.min(56, slot * 0.5);
    data.forEach((d, i) => {
      const [label, v, note] = d, cx = L + slot * (i + 0.5), x = cx - bw / 2, top = y(v), base = y(0), r = 4;
      const g = el('g', {}, svg);
      const hit = el('rect', { class: 'hit', x: L + slot * i, y: T, width: slot, height: base - T }, g);
      // bar with a 4px rounded data end, square at the baseline
      el('path', { class: 'bar' + (label === est ? ' est' : ''),
        d: `M${x},${base} V${top + r} Q${x},${top} ${x + r},${top} H${x + bw - r} Q${x + bw},${top} ${x + bw},${top + r} V${base} Z` }, g);
      const c = el('text', { class: 'cat', x: cx, y: H - 6, 'text-anchor': 'middle' }, g); c.textContent = label;
      if (i === 0 || i === n - 1) {     // direct labels on the endpoints only; the rest are in the tooltip and the table
        const t = el('text', { class: 'val', x: cx, y: top - 7, 'text-anchor': 'middle' }, g);
        t.textContent = (label === est ? '≈ ' : '') + fmt(v, unit);
      }
      const show = e => {
        g.classList.add('on');
        tip.innerHTML = `<b>${label}: ${label === est ? '≈ ' : ''}${fmt(v, unit)}</b><span>${note}</span>`;
        tip.hidden = false;
        const px = (e.touches ? e.touches[0].clientX : e.clientX), py = (e.touches ? e.touches[0].clientY : e.clientY);
        tip.style.left = Math.min(px + 14, innerWidth - tip.offsetWidth - 8) + 'px';
        tip.style.top = (py - tip.offsetHeight - 12) + 'px';
      };
      g.addEventListener('mousemove', show);     // on the group: the bar and its labels sit on top of the hit rect
      g.addEventListener('touchstart', show, { passive: true });
      g.addEventListener('mouseleave', () => { g.classList.remove('on'); tip.hidden = true; });
    });
    el('line', { x1: L, x2: W - R, y1: y(0), y2: y(0), stroke: '#555', 'stroke-width': 1 }, svg);
  }

  const plots = [...document.querySelectorAll('.plot')];
  const all = () => plots.forEach(draw);
  all();
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(all, 120); });
  addEventListener('scroll', () => { tip.hidden = true; }, { passive: true });

  // highlight the nav link of the section in view
  const links = [...document.querySelectorAll('nav a[href^="#"]')];
  const obs = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id));
  }), { rootMargin: '-45% 0px -50% 0px' });
  links.forEach(a => { const s = document.querySelector(a.getAttribute('href')); if (s) obs.observe(s); });
})();
