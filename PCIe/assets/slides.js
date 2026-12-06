/* Slide deck runtime.
 * URL params: lang=zh|en, notes=1 (presenter script panel), capture=1 (no controls; used by tools/build_video.py)
 * Keys: ←/→/PgUp/PgDn/Space navigate, L toggles language, N toggles notes, F fullscreen.
 * window.Deck = { count, index, go(n), notes(n, lang) }  — consumed by the video builder.
 */
(function () {
  'use strict';
  const C = window.COURSE || { title: { zh: '', en: '' }, stages: [] };
  const p = new URLSearchParams(location.search);
  let lang = p.get('lang') || (function () { try { return localStorage.getItem((C.site || 'site') + ':lang'); } catch (e) { return null; } })() || 'zh';
  if (lang !== 'en') lang = 'zh';
  const capture = p.get('capture') === '1';
  const deck = document.querySelector('.deck');
  const slides = [...deck.querySelectorAll('.slide')];
  const chId = document.body.dataset.ch || '';
  let chapter = null;
  C.stages.forEach(s => s.chapters.forEach(c => { if (c.id === chId) chapter = c; }));
  let i = Math.max(0, Math.min(slides.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1));

  // wrap deck in a stage so it can be scaled
  const stage = document.createElement('div');
  stage.className = 'stage';
  deck.parentNode.insertBefore(stage, deck);
  stage.appendChild(deck);
  if (capture) document.body.classList.add('capture');
  if (p.get('notes') === '1') document.body.classList.add('with-notes');

  // footer on every slide (except title slides)
  slides.forEach((s, n) => {
    if (s.classList.contains('title-slide')) return;
    const f = document.createElement('div');
    f.className = 'foot';
    const ct = chapter ? `${chapter.id} · <span class="zh">${chapter.title.zh}</span><span class="en">${chapter.title.en}</span>` : '';
    f.innerHTML = `<span><span class="zh">${C.title.zh}</span><span class="en">${C.title.en}</span></span><span>${ct}</span><span>${n + 1} / ${slides.length}</span>`;
    s.appendChild(f);
  });

  const notesPanel = document.createElement('div');
  notesPanel.id = 'notesPanel';
  document.body.appendChild(notesPanel);

  const ctrl = document.createElement('div');
  ctrl.className = 'ctrl';
  ctrl.innerHTML = `<button data-a="prev">◀</button><span id="pg"></span><button data-a="next">▶</button>
    <button data-l="zh">中文</button><button data-l="en">EN</button>
    <button data-a="notes">📝</button><button data-a="fs">⛶</button>
    ${chapter ? `<a href="../chapters/${chapter.slug}.html">↩</a>` : ''}`;
  document.body.appendChild(ctrl);
  ctrl.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.l) setLang(b.dataset.l, true);
    if (b.dataset.a === 'prev') go(i - 1);
    if (b.dataset.a === 'next') go(i + 1);
    if (b.dataset.a === 'notes') { document.body.classList.toggle('with-notes'); fit(); }
    if (b.dataset.a === 'fs') toggleFs();
  });

  function notesText(n, l) {
    const a = slides[n] && slides[n].querySelector('.notes');
    if (!a) return '';
    const el = a.querySelector('.' + l);
    return el ? el.textContent.replace(/\s+/g, ' ').trim() : '';
  }
  function paintNotes() {
    notesPanel.innerHTML = `<h4>${lang === 'zh' ? '講稿' : 'Script'} — ${i + 1}/${slides.length}</h4><div>${notesText(i, lang) || '—'}</div>`;
  }
  function setLang(l, persist) {
    lang = l;
    document.documentElement.dataset.lang = l;
    document.documentElement.lang = l === 'zh' ? 'zh-Hant' : 'en';
    if (persist) { try { localStorage.setItem((C.site || 'site') + ':lang', l); } catch (e) { } }
    ctrl.querySelectorAll('[data-l]').forEach(b => b.classList.toggle('active', b.dataset.l === l));
    document.title = (chapter ? `${chapter.id} ${chapter.title[l]} — ` : '') + (l === 'zh' ? '投影片' : 'Slides');
    paintNotes();
  }
  function go(n) {
    i = Math.max(0, Math.min(slides.length - 1, n));
    slides.forEach((s, k) => s.classList.toggle('active', k === i));
    ctrl.querySelector('#pg').textContent = `${i + 1}/${slides.length}`;
    if (!capture) history.replaceState(null, '', location.pathname + location.search + '#' + (i + 1));
    paintNotes();
  }
  function fit() {
    const r = stage.getBoundingClientRect();
    const s = Math.min(r.width / 1920, r.height / 1080);
    deck.style.transform = `scale(${s})`;
  }
  function toggleFs() {
    if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen();
  }

  document.addEventListener('keydown', e => {
    if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(e.key)) { go(i + 1); e.preventDefault(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(e.key)) { go(i - 1); e.preventDefault(); }
    else if (e.key === 'Home') go(0);
    else if (e.key === 'End') go(slides.length - 1);
    else if (e.key === 'l' || e.key === 'L') setLang(lang === 'zh' ? 'en' : 'zh', true);
    else if (e.key === 'n' || e.key === 'N') { document.body.classList.toggle('with-notes'); fit(); }
    else if (e.key === 'f' || e.key === 'F') toggleFs();
  });
  let tx = null;
  document.addEventListener('touchstart', e => { tx = e.touches[0].clientX; }, { passive: true });
  document.addEventListener('touchend', e => {
    if (tx === null) return; const dx = e.changedTouches[0].clientX - tx;
    if (Math.abs(dx) > 50) go(i + (dx < 0 ? 1 : -1)); tx = null;
  });
  window.addEventListener('resize', fit);

  setLang(lang, false);
  go(i);
  fit();
  window.Deck = { get count() { return slides.length; }, get index() { return i; }, go, notes: notesText, setLang };
})();
