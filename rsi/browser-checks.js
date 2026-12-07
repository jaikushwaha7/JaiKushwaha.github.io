// RSI rendered-page checks. Run in the page (browser tool or DevTools console) at desktop and phone widths.
// Evaluates to { score, width, findings: [{check, weight, items}] }. Static checks live in audit.py.
(() => {
  const vis = (el) => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.classList[0] ? '.' + el.classList[0] : '') + ' "' + (el.textContent || '').trim().slice(0, 28) + '"';
  const rgba = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] === undefined ? 1 : m[3] }; };
  const lum = ({ r, g, b }) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };

  // Paint a translucent colour onto an opaque one.
  const over = (fg, bg) => ({ r: bg.r + (fg.r - bg.r) * fg.a, g: bg.g + (fg.g - bg.g) * fg.a, b: bg.b + (fg.b - bg.b) * fg.a, a: 1 });

  // Effective background behind an element, or null when it sits on a gradient, image or video.
  // Translucent background layers are composited down onto the first opaque ancestor rather than
  // giving up: a panel at rgba(255,255,255,.14) over navy has a real, measurable colour, and the
  // text on it has a real contrast ratio. Bailing there hid four genuine AA failures.
  function solidBg(el) {
    const stack = [];
    for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none' || s.mixBlendMode !== 'normal') return null;
      const c = rgba(s.backgroundColor);
      c.a *= parseFloat(s.opacity); // a faded layer paints less of its own colour
      if (c.a >= 0.99) {
        if (n.querySelector(':scope > video, :scope > .blob, :scope > .bgfx, :scope > .holo')) return null;
        return stack.reduceRight((base, layer) => over(layer, base), c);
      }
      if (c.a > 0) stack.push(c);
    }
    return stack.reduceRight((base, layer) => over(layer, base), { r: 255, g: 255, b: 255, a: 1 });
  }

  // Cumulative opacity from ancestors, which multiplies down the tree.
  const stackOpacity = (el) => {
    let o = 1;
    for (let n = el; n && n !== document.body; n = n.parentElement) o *= parseFloat(getComputedStyle(n).opacity);
    return o;
  };

  const out = [];
  const add = (check, weight, items) => { if (items.length) out.push({ check, weight, count: items.length, items: items.slice(0, 12) }); };

  add('no-horizontal-scroll', 6, document.documentElement.scrollWidth > innerWidth + 1 ? ['page is ' + document.documentElement.scrollWidth + 'px wide in a ' + innerWidth + 'px viewport'] : []);
  add('images-load', 6, [...document.images].filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.getAttribute('src')));

  const contrast = [], unverifiable = [];
  document.querySelectorAll('body *').forEach((el) => {
    if (!vis(el) || el.closest('[aria-hidden="true"], .track')) return;
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) return;
    const s = getComputedStyle(el), fg = rgba(s.color), bg = solidBg(el);
    fg.a *= stackOpacity(el); // opacity multiplies down the tree, so nested dim text dims twice
    if (!bg || fg.a <= 0.02) { unverifiable.push(el); return; }
    const ink = fg.a >= 0.99 ? fg : over(fg, bg);
    const a = lum(ink), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(s.fontSize), large = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5)) contrast.push(ratio.toFixed(2) + ':1 ' + name(el));
  });
  add('text-contrast', 8, contrast);

  // An element inside a 3D-rotated card is measured as its flat projection, which is not its
  // tap target: a 38px button on a card turned edge-on reports ~12px. Skip those.
  const rotated3d = (el) => {
    for (let n = el; n; n = n.parentElement) {
      const t = getComputedStyle(n).transform;
      if (t && t.startsWith('matrix3d(')) {
        const m = t.slice(9, -1).split(',').map(Number);
        if (Math.abs(m[0] - 1) > 0.01 || Math.abs(m[2]) > 0.01 || Math.abs(m[8]) > 0.01) return true;
      }
    }
    return false;
  };

  add('tap-target-size', 4, [...document.querySelectorAll('a, button, input, [role="button"]')].filter((el) => {
    if (!vis(el)) return false;
    if (el.tagName === 'A' && getComputedStyle(el).display === 'inline' && el.closest('p, span, footer')) return false;
    if (rotated3d(el)) return false;
    const r = el.getBoundingClientRect();
    return r.width < 24 || r.height < 24;
  }).map((el) => { const r = el.getBoundingClientRect(); return Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + name(el); }));

  add('min-font-size', 3, [...document.querySelectorAll('body *')].filter((el) => vis(el) && !el.closest('[aria-hidden="true"]') && [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(el).fontSize) < 11)
    .map((el) => parseFloat(getComputedStyle(el).fontSize).toFixed(1) + 'px ' + name(el)));

  return { score: Math.max(0, 100 - out.reduce((t, f) => t + f.weight, 0)), width: innerWidth, contrastUnverifiable: unverifiable.length, findings: out };
})();
