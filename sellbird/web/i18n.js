// Dashboard language. English is the source text; Spanish is looked up by the
// exact text on screen, so the page code stays untouched and anything that is
// not in the dictionary simply stays in English. The choice is kept in this
// browser; with none, the server's default (writer.language) is used.
(function () {
  const KEY = 'sellbird-lang';
  const ATTRS = ['placeholder', 'title', 'aria-label'];
  const SKIP = new Set(['SCRIPT', 'STYLE', 'CODE', 'PRE', 'TEXTAREA', 'INPUT', 'SELECT', 'OPTION']);
  const originals = new WeakMap();      // node -> its English text
  const attrOriginals = new WeakMap();  // element -> {attr: English}
  let lang = 'en';
  let busy = false;

  function norm(s) { return s.replace(/\s+/g, ' ').trim(); }

  function translate(text) {
    const key = norm(text);
    if (!key) return text;
    const dict = window.I18N_ES || {};
    let out = Object.prototype.hasOwnProperty.call(dict, key) ? dict[key] : null;
    if (out === null) {
      for (const [re, fn] of (window.I18N_ES_PATTERNS || [])) {
        const m = key.match(re);
        if (m) { out = fn(m); break; }
      }
    }
    if (out === null) return text;
    const lead = text.match(/^\s*/)[0], trail = text.match(/\s*$/)[0];
    return lead + out + trail;
  }

  function textNode(n) {
    if (!n.parentElement || SKIP.has(n.parentElement.tagName)) return;
    if (!originals.has(n)) originals.set(n, n.nodeValue);
    else if (lang === 'es' && translate(originals.get(n)) !== n.nodeValue &&
             norm(n.nodeValue) !== norm(translate(originals.get(n)))) {
      originals.set(n, n.nodeValue);   // the page changed it: this is new English
    }
    const en = originals.get(n);
    const want = lang === 'es' ? translate(en) : en;
    if (n.nodeValue !== want) n.nodeValue = want;
  }

  function attrs(el) {
    let saved = attrOriginals.get(el);
    for (const a of ATTRS) {
      if (!el.hasAttribute || !el.hasAttribute(a)) continue;
      saved = saved || {};
      if (!(a in saved)) saved[a] = el.getAttribute(a);
      const want = lang === 'es' ? translate(saved[a]) : saved[a];
      if (el.getAttribute(a) !== want) el.setAttribute(a, want);
    }
    if (saved) attrOriginals.set(el, saved);
  }

  function walk(root) {
    if (root.nodeType === 3) { textNode(root); return; }
    if (root.nodeType !== 1 || SKIP.has(root.tagName)) return;
    attrs(root);
    for (const c of root.childNodes) walk(c);
  }

  function apply() {
    busy = true;
    try { walk(document.body); } finally { busy = false; }
    document.documentElement.lang = lang;
  }

  const observer = new MutationObserver((muts) => {
    if (busy || lang !== 'es') return;
    busy = true;
    try {
      for (const m of muts) {
        if (m.type === 'characterData') textNode(m.target);
        else if (m.type === 'attributes') attrs(m.target);
        else m.addedNodes.forEach(walk);
      }
    } finally { busy = false; }
  });

  window.setLanguage = function (next) {
    lang = next === 'es' ? 'es' : 'en';
    try { localStorage.setItem(KEY, lang); } catch { /* private mode */ }
    apply();
    document.querySelectorAll('[data-lang-opt]').forEach((b) =>
      b.setAttribute('aria-pressed', String(b.dataset.langOpt === lang)));
  };
  window.uiLocale = function () { return lang === 'es' ? 'es-CO' : 'en-US'; };
  window.translateText = translate;

  async function start() {
    let saved = null;
    try { saved = localStorage.getItem(KEY); } catch { /* private mode */ }
    let first = saved;
    if (!first) {
      try {
        const r = await authFetch('/api/ui');
        if (r.ok) first = (await r.json()).language;
      } catch { /* the page still works in English */ }
    }
    observer.observe(document.body, {childList: true, subtree: true, characterData: true,
                                     attributes: true, attributeFilter: ATTRS});
    window.setLanguage(first === 'es' ? 'es' : 'en');
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
