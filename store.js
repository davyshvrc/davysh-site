/* The cart and the music. The cart lives in this browser; payment opens Payhip's checkout on shop.davysh.com. */
(() => {
  const CHECKOUT = 'https://shop.davysh.com/buy?', KEY = 'dv-cart';
  const row = document.querySelector('.mast-row'), burger = row.querySelector('.nav-toggle');
  const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
  const money = (n) => '$' + (Number.isInteger(n) ? n : n.toFixed(2));
  const count = (path) => window.goatcounter?.count?.({ path, event: true });
  const buy = document.querySelector('[data-buy]');
  const store = {
    get(k, area = localStorage) { try { return JSON.parse(area.getItem(k)); } catch { return null; } },
    set(k, v, area = localStorage) { try { area.setItem(k, JSON.stringify(v)); } catch { /* storage blocked: lasts until the page closes */ } },
  };

  /* ---- cart: { productId: { v: version id, w: chosen price } }, one version of each product (Payhip's limit) ---- */
  let cart = store.get(KEY) || {}, goods = null;
  const save = () => { store.set(KEY, cart); badge(); };
  const url = (lines) => CHECKOUT + Object.entries(lines).map(([id, l]) =>
    `link[]=${id}` + (l.v ? `&variant_combination[${id}]=${l.v}` : '') + (l.w != null ? `&pwyw[${id}]=${l.w}` : '')).join('&') + '&type=fallback_direct';

  const num = el('span', { className: 'cart-n' });
  const cartBtn = el('button', { className: 'btn btn-sm cart-btn', type: 'button' }, 'Cart', num);
  const badge = () => {
    const n = Object.keys(cart).length;
    num.textContent = n;
    num.hidden = !n;
    cartBtn.setAttribute('aria-label', n ? `Cart, ${n} item${n > 1 ? 's' : ''}` : 'Cart, empty');
  };

  const list = el('ul', { className: 'cart-list' }), total = el('b'), note = el('p', { className: 'cart-note' });
  const pay = el('a', { className: 'btn', textContent: 'Checkout' });
  const foot = el('div', { className: 'cart-foot' }, el('p', { className: 'cart-total' }, 'Total', total), pay,
    el('p', { className: 'cart-small', textContent: 'Card or PayPal. Payment opens on shop.davysh.com.' }));
  const close = el('button', { className: 'cart-x', type: 'button', ariaLabel: 'Close cart' });
  const box = el('dialog', { className: 'cart' }, el('div', { className: 'cart-in' },
    el('div', { className: 'cart-top' }, el('h2', { textContent: 'Your cart', id: 'cart-title' }), close), note, list, foot));
  box.setAttribute('aria-labelledby', 'cart-title');
  note.setAttribute('role', 'status');
  document.body.append(box);

  const draw = () => {
    for (const id in cart) { /* a product or version that is gone, or a price below today's minimum */
      const g = goods[id];
      if (!g || (g.v && !g.v[cart[id].v])) delete cart[id];
      else if (g.w) cart[id].w = Math.max(g.p, +cart[id].w || 0);
    }
    save();
    const ids = Object.keys(cart);
    let sum = 0;
    list.replaceChildren(...ids.map((id) => {
      const g = goods[id], l = cart[id], price = g.v ? g.v[l.v][1] : g.w ? l.w : g.p;
      sum += price;
      const rm = el('button', { type: 'button', className: 'cart-rm', textContent: 'Remove', ariaLabel: `Remove ${g.n}` });
      rm.addEventListener('click', () => { delete cart[id]; note.textContent = `${g.n} removed.`; draw(); close.focus(); });
      return el('li', {}, el('img', { src: g.i, alt: '', width: 84, height: 84 }),
        el('div', {}, el('a', { href: g.u, textContent: g.n }), el('span', { textContent: g.v ? g.v[l.v][0] : g.k }), rm), el('b', { textContent: price ? money(price) : 'Free' }));
    }));
    total.textContent = money(sum);
    foot.hidden = !ids.length;
    if (!ids.length) list.append(el('li', { className: 'cart-empty' }, el('p', { textContent: 'Nothing here yet.' }), el('a', { className: 'btn btn-ghost', href: '/shop/', textContent: 'Go to the shop' })));
    pay.href = url(cart);
  };
  const open = async (msg = '') => {
    note.textContent = msg;
    if (!box.open) box.showModal();
    try {
      goods = goods || await (await fetch('/shop/products.json')).json();
      for (const [id, s] of Object.entries((await sale)?.goods || {})) {
        goods[id].p = s.p;
        for (const v in s.v) goods[id].v[v][1] = s.v[v];
      }
      draw();
    } catch { note.textContent = 'The cart could not load. Check your connection and open it again.'; foot.hidden = true; }
  };
  close.addEventListener('click', () => box.close());
  box.addEventListener('click', (e) => e.target === box && box.close());
  pay.addEventListener('click', () => count('click-checkout'));
  cartBtn.addEventListener('click', () => open());

  /* ---- product page ---- */
  let sync = () => {};
  if (buy) {
    const id = buy.dataset.buy, pw = buy.querySelector('.pw input');
    const add = buy.querySelector('[data-add]');
    const pick = () => {
      const v = buy.querySelector('.vr input:checked');
      if (pw) { const min = +pw.min, n = Math.max(min, Math.round((+pw.value || 0) * 100) / 100); return { w: n }; }
      return v ? { v: v.value } : {};
    };
    sync = () => {
      const amount = buy.querySelector('.pd-amount'), was = buy.querySelector('.was');
      const l = pick(), v = buy.querySelector('.vr input:checked');
      if (v) {
        const [old, now] = [v.closest('.vr').querySelector('s'), v.closest('.vr').querySelector('b')];
        amount.textContent = now.lastChild.textContent.trim();
        if (was && old) was.lastChild.textContent = old.textContent;
      }
      if (pw) amount.textContent = l.w ? money(l.w) : 'Free';
      document.querySelectorAll('[data-now]').forEach((a) => { a.href = url({ [id]: l }); });
    };
    buy.addEventListener('input', () => sync());
    if (pw) pw.addEventListener('change', () => { pw.value = pick().w; });
    sync();
    if (add) add.addEventListener('click', () => {
      const had = cart[id];
      cart[id] = pick();
      save();
      count('add-to-cart');
      open(had && had.v !== cart[id].v ? 'Version changed.' : had ? 'Already in your cart.' : 'Added to your cart.');
    });
  }

  /* ---- the dated sale: shop/sale.json brings its prices ready made; they go on between its two dates ---- */
  const sale = fetch('/shop/sale.json').then((r) => r.json()).then((s) => {
    if (Date.now() < Date.parse(s.start) || Date.now() >= Date.parse(s.end)) return null;
    document.querySelectorAll('[data-price]').forEach((e) => { if (s.prices[e.dataset.price]) e.innerHTML = s.prices[e.dataset.price]; });
    const b = buy && s.buy[buy.dataset.buy];
    if (b) {
      buy.querySelector('.pd-price').innerHTML = b.line;
      buy.querySelectorAll('.vr').forEach((v) => { v.querySelector('b').innerHTML = b.v[v.querySelector('input').value]; });
      sync();
    }
    const at = document.querySelector('.hero-line, .shop-top .sec-lede');
    if (at) at.after(el('p', { className: at.className }, el('strong', { textContent: s.headline }), at.matches('.sec-lede') ? ` ${s.small}` : ''));
    return s;
  }).catch(() => null);

  /* ---- music: off until the visitor asks for it, then it follows them from page to page ---- */
  const LEVEL = .55;
  const song = el('audio', { src: '/media/obsidian-velvet.mp3', loop: true, preload: 'none' });
  const mus = el('button', { className: 'mus', type: 'button', ariaLabel: 'Music' }, el('span', { className: 'bars', ariaHidden: 'true' }, el('i'), el('i'), el('i'), el('i')), el('span', { className: 'mus-t', textContent: 'Music' }));
  mus.setAttribute('aria-pressed', 'false');
  let fading;
  const fade = (to, then) => {
    clearInterval(fading);
    fading = setInterval(() => {
      const d = to - song.volume;
      if (Math.abs(d) < .03) { song.volume = to; clearInterval(fading); then?.(); } else song.volume += Math.sign(d) * .03;
    }, 40);
  };
  const lit = (on) => { mus.setAttribute('aria-pressed', on); mus.classList.toggle('on', on); };
  const play = async () => {
    const at = store.get('dv-music-at', sessionStorage) || 0;
    if (song.paused) { song.volume = 0; if (at) song.currentTime = at; }
    await song.play();
    lit(true);
    fade(LEVEL);
  };
  mus.addEventListener('click', () => {
    const on = mus.getAttribute('aria-pressed') !== 'true';
    store.set('dv-music', on, sessionStorage);
    if (on) { count('music-on'); play().catch(() => lit(false)); } else { lit(false); fade(0, () => song.pause()); }
  });
  addEventListener('pagehide', () => { if (song.currentTime) store.set('dv-music-at', song.currentTime, sessionStorage); });
  if (store.get('dv-music', sessionStorage)) {
    play().catch(() => { /* the browser wants a touch first on this page */
      addEventListener('pointerdown', (e) => { if (!mus.contains(e.target) && store.get('dv-music', sessionStorage)) play().catch(() => {}); }, { once: true });
    });
  }

  burger.before(mus, cartBtn);
  badge();
  addEventListener('storage', (e) => { if (e.key === KEY) { cart = store.get(KEY) || {}; badge(); if (box.open && goods) draw(); } });
})();
