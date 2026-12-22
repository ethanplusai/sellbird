// The dashboard in another language, without touching the English it is written in.
//
// The language comes from, in order: a message from the page that embeds the
// dashboard ({type: "sellbird:lang", lang}), ?lang= in the address, the last
// choice kept in this browser, and the browser's own language. English is the
// source: a text with no translation simply stays in English.
//
// Every text the dashboard draws is translated as it appears: whole text nodes
// and the placeholder, title and aria-label attributes, matched exactly (after
// trimming) or by a pattern with numbers. Fields people type in, and anything
// under [data-no-i18n], are never touched, so names, subjects and email bodies
// stay as written.
(function () {
  'use strict';

  const DICTS = {es: (typeof SELLBIRD_ES !== 'undefined') ? SELLBIRD_ES : {exact: {}, patterns: []}};
  const KEY = 'sellbird-lang';
  const ATTRS = ['placeholder', 'title', 'aria-label'];
  const SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'CODE', 'PRE', 'KBD']);

  function pick() {
    try {
      const q = new URLSearchParams(location.search).get('lang');
      if (q === 'es' || q === 'en') { localStorage.setItem(KEY, q); return q; }
      const kept = localStorage.getItem(KEY);
      if (kept === 'es' || kept === 'en') return kept;
    } catch { /* storage off: fall through */ }
    return /^es\b/i.test(navigator.language || '') ? 'es' : 'en';
  }

  let lang = pick();

  function tr(text) {
    const d = DICTS[lang];
    if (!d || typeof text !== 'string') return text;
    const core = text.trim();
    if (!core) return text;
    // Text laid out over several lines in the HTML matches as one line.
    const key = core.replace(/\s+/g, ' ');
    let out = Object.prototype.hasOwnProperty.call(d.exact, key) ? d.exact[key] : undefined;
    if (out === undefined) {
      for (const [re, rep] of d.patterns) if (re.test(key)) { out = key.replace(re, rep); break; }
    }
    return out === undefined ? text : text.replace(core, () => out);
  }

  function skipped(el) {
    for (let e = el; e; e = e.parentElement) {
      if (SKIP.has(e.tagName) || e.isContentEditable || (e.hasAttribute && e.hasAttribute('data-no-i18n'))) return true;
    }
    return false;
  }

  function translateAttrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v) { const t = tr(v); if (t !== v) el.setAttribute(a, t); }
    }
  }

  function translate(root) {
    if (!DICTS[lang] || !root) return;
    if (root.nodeType === 3) {
      if (root.parentElement && !skipped(root.parentElement)) {
        const t = tr(root.data);
        if (t !== root.data) root.data = t;
      }
      return;
    }
    if (root.nodeType !== 1 || skipped(root)) return;
    translateAttrs(root);
    root.querySelectorAll('[placeholder],[title],[aria-label]').forEach(el => { if (!skipped(el)) translateAttrs(el); });
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    for (let n = walk.nextNode(); n; n = walk.nextNode()) nodes.push(n);
    for (const n of nodes) {
      if (!n.parentElement || skipped(n.parentElement)) continue;
      const t = tr(n.data);
      if (t !== n.data) n.data = t;
    }
  }

  function start() {
    document.documentElement.lang = lang;
    if (!DICTS[lang]) return;
    translate(document.body);
    new MutationObserver(muts => {
      for (const m of muts) {
        if (m.type === 'attributes') translateAttrs(m.target);
        else m.addedNodes.forEach(translate);
      }
    }).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ATTRS});
  }

  // TibiOS Desktop (or any page that embeds the dashboard) says which language it shows.
  window.addEventListener('message', e => {
    const d = e.data;
    if (e.source !== window.parent || !d || d.type !== 'sellbird:lang' || (d.lang !== 'es' && d.lang !== 'en')) return;
    try { localStorage.setItem(KEY, d.lang); } catch { /* ignore */ }
    if (d.lang !== lang) location.reload();
  });

  window.sellbirdI18n = {get lang() { return lang; }, tr};
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
