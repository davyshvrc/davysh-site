/* Runs before the first paint: turns motion on, and the opening cut once per visit on the home page. */
(() => {
  const c = document.documentElement.classList;
  c.add('js');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  c.add('motion');
  if (location.pathname !== '/' || location.hash) return;
  try {
    if (sessionStorage.getItem('dv-intro')) return;
    sessionStorage.setItem('dv-intro', '1');
    c.add('intro');
  } catch { /* storage blocked: skip the opening */ }
})();
