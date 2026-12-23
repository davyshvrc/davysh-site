/* davysh.com motion. The pages read and work without it; html.motion is only set when the visitor allows motion. */
(() => {
  const root = document.documentElement;
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const motion = root.classList.contains('motion');
  const clamp = (n, a = 0, b = 1) => Math.min(b, Math.max(a, n));

  /* menu */
  const toggle = document.querySelector('.nav-toggle'), nav = document.getElementById('nav');
  const mast = document.querySelector('.mast');
  const menu = (open) => { toggle.setAttribute('aria-expanded', open); nav.classList.toggle('open', open); };
  toggle.addEventListener('click', () => menu(toggle.getAttribute('aria-expanded') !== 'true'));
  nav.addEventListener('click', (e) => e.target.closest('a') && menu(false));
  addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && nav.classList.contains('open')) { menu(false); toggle.focus(); }
  });

  /* rights switch (commissions): both prices are in the page, the switch decides which one leads */
  const roll = (el, to) => {
    if (!motion) { el.textContent = '$' + to.toLocaleString('en-US'); return; }
    const from = +el.textContent.replace(/\D/g, '') || 0, t0 = performance.now();
    el.roll = t0;
    (function step(t) {
      if (el.roll !== t0) return;
      const p = clamp((t - t0) / 650), k = 1 - (1 - p) ** 4;
      el.textContent = '$' + Math.round(from + (to - from) * k).toLocaleString('en-US');
      if (p < 1) requestAnimationFrame(step);
    })(t0);
  };
  const setRights = (shared) => {
    $$('.switch').forEach((s) => {
      s.classList.toggle('sh', shared);
      $$('button', s).forEach((b, i) => b.setAttribute('aria-pressed', String(!!i === shared)));
    });
    $$('.price').forEach((p) => {
      const ex = +p.dataset.ex, sh = +p.dataset.sh, main = p.querySelector('b'), alt = p.querySelector('.alt');
      main.classList.toggle('na', shared && !sh);
      if (shared && !sh) { main.roll = 0; main.textContent = 'Exclusive only'; alt.textContent = 'Exclusive from $' + ex.toLocaleString('en-US'); return; }
      roll(main, shared ? sh : ex);
      alt.textContent = shared ? 'Exclusive from $' + ex.toLocaleString('en-US')
        : sh ? 'Shared rights from $' + sh.toLocaleString('en-US') : 'Exclusive only';
    });
  };
  $$('.switch').forEach((s) => $$('button', s).forEach((b, i) => b.addEventListener('click', () => setRights(!!i))));

  if (!motion || !('IntersectionObserver' in window)) { root.classList.remove('motion', 'intro'); return; }

  /* clips: loaded and played only while on screen */
  const saver = navigator.connection && navigator.connection.saveData;
  const clips = new IntersectionObserver((es) => es.forEach(({ target: v, isIntersecting }) => {
    if (!isIntersecting) { v.pause(); return; }
    if (!v.src) { v.src = v.dataset.src; v.addEventListener('playing', () => v.classList.add('on'), { once: true }); }
    v.play().catch(() => {}); /* autoplay refused: the still stays */
  }), { rootMargin: '15% 0px' });
  if (!saver) $$('video[data-src]').forEach((v) => clips.observe(v));

  /* titles split into words */
  const words = (el, wrap) => {
    [...el.childNodes].forEach((n) => {
      if (n.nodeType !== 3) { if (n.nodeType === 1) words(n, wrap); return; }
      const out = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach((t) => {
        if (!t.trim()) { out.append(t); return; }
        const w = document.createElement('span');
        w.className = 'w';
        if (wrap) { const s = document.createElement('span'); s.textContent = t; w.append(s); } else w.textContent = t;
        out.append(w);
      });
      n.replaceWith(out);
    });
  };
  $$('.split').forEach((el) => {
    words(el, true);
    $$('.w', el).forEach((w, i) => w.style.setProperty('--d', i * 70 + 'ms'));
  });
  $$('.lit').forEach((el) => words(el, false));

  /* reveals */
  $$('.drop, .gallery > .card, .line, .rows li').forEach((el) => {
    el.classList.add('rv');
    const i = [...el.parentNode.children].indexOf(el);
    el.style.setProperty('--d', (i % 4) * 80 + 'ms');
  });
  const seen = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    seen.unobserve(e.target);
    setTimeout(() => e.target.classList.add('seen'), 1500);
  }), { rootMargin: '0px 0px -8% 0px' });
  $$('.rv, .sec-head, .split').forEach((el) => seen.observe(el));
  root.classList.add('ready');

  /* everything tied to the scroll position, one frame at a time */
  const worlds = document.querySelector('.worlds-list'), rooms = $$('.wv');
  const index = $$('.wv-index button');
  const drifts = $$('[data-drift]'), slides = $$('.slide-type p'), lit = $$('.lit'), steps = document.querySelector('.steps');
  let last = scrollY, queued = false;
  const progress = (r, from, to) => clamp((from - r.top) / (from - to || 1));
  const frame = () => {
    queued = false;
    const y = scrollY, vh = innerHeight;
    mast.style.setProperty('--page', y / Math.max(1, root.scrollHeight - vh));
    if (Math.abs(y - last) > 6) { mast.classList.toggle('away', y > last && y > 320); last = y; }
    drifts.forEach((el) => {
      const r = (el.dataset.drift === 'self' ? el : el.parentNode).getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200) return;
      el.style.setProperty('--drift', ((r.top + r.height / 2 - vh / 2) / vh * +el.dataset.by).toFixed(1) + 'px');
    });
    slides.forEach((el, i) => {
      const r = el.parentNode.getBoundingClientRect();
      if (r.bottom < 0 || r.top > vh) return;
      const p = (vh - r.top) / (vh + r.height), room = el.scrollWidth - innerWidth;
      el.style.setProperty('--sx', (-(i ? 1 - p : p) * room).toFixed(1) + 'px');
    });
    lit.forEach((el) => {
      const r = el.getBoundingClientRect(), ws = $$('.w', el), p = progress(r, vh * .86, vh * .3);
      ws.forEach((w, i) => w.classList.toggle('lit-on', i < p * ws.length + .001 && p > 0));
    });
    if (steps) {
      const r = steps.getBoundingClientRect(), p = clamp((vh * .62 - r.top) / r.height);
      steps.style.setProperty('--fill', p);
      [...steps.children].forEach((s) => s.classList.toggle('done', s.offsetTop < p * r.height && p > 0));
    }
    if (worlds) {
      const r = worlds.getBoundingClientRect();
      if (r.top < vh && r.bottom > 0) {
        const at = clamp(-r.top / (r.height - vh)) * (rooms.length - 1);
        rooms.forEach((el, i) => {
          const t = clamp(at - i + 1), next = clamp(at - i);
          el.style.setProperty('--l', 100 - 130 * t + '%');
          el.style.setProperty('--r', 130 - 130 * t + '%');
          el.style.setProperty('--z', 1.12 - .12 * t + next * .08);
          el.style.setProperty('--b', 1 - next * .75);
          el.style.setProperty('--x', ((1 - t) * 16 - next * 10).toFixed(2) + '%');
        });
        const now = Math.round(at);
        rooms.forEach((el, i) => el.classList.toggle('now', i === now));
        index.forEach((b, i) => (i === now ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current')));
      }
    }
  };
  const ask = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', ask, { passive: true });
  addEventListener('resize', ask);
  frame();

  /* jump to a room from the index, and keep keyboard focus on the room it points at */
  const goTo = (i, behavior) => {
    const top = worlds.getBoundingClientRect().top + scrollY;
    scrollTo({ top: top + (worlds.offsetHeight - innerHeight) * i / (rooms.length - 1), behavior });
  };
  index.forEach((b, i) => b.addEventListener('click', () => goTo(i, 'smooth')));
  rooms.forEach((el, i) => el.addEventListener('focus', () => el.matches(':focus-visible') && goTo(i, 'instant')));

  /* emblem leans toward the pointer */
  const em = document.querySelector('.emblem');
  if (em && matchMedia('(hover:hover)').matches) {
    em.parentNode.addEventListener('pointermove', (e) => {
      const r = em.getBoundingClientRect();
      em.style.setProperty('--ry', clamp((e.clientX - r.left - r.width / 2) / r.width, -1) * 18 + 'deg');
      em.style.setProperty('--rx', clamp((r.top + r.height / 2 - e.clientY) / r.height, -1) * 14 + 'deg');
    });
  }

  const pre = document.querySelector('.pre');
  if (pre) pre.addEventListener('click', () => root.classList.remove('intro'));
})();
