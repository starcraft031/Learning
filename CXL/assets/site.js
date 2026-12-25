/* Spec Learning Site — shared runtime (no dependencies, works from file://)
 * Page contract:
 *   <body data-root="../" data-page="chapter|home|glossary" data-ch="00">
 *   window.COURSE   (assets/course.js)   — chapter list
 *   window.GLOSSARY (assets/glossary.js) — term dictionary
 * Bilingual content: wrap text in .zh / .en elements; CSS hides the other one.
 * Widgets can call Site.t({zh:'..', en:'..'}) and listen for the 'langchange' event.
 */
(function () {
  'use strict';
  const C = window.COURSE || { site: 'site', stages: [], title: { zh: '', en: '' } };
  const G = window.GLOSSARY || {};
  const body = document.body;
  const root = body.dataset.root || '';
  const page = body.dataset.page || '';
  const chId = body.dataset.ch || '';
  const KEY = (k) => C.site + ':' + k;

  const store = {
    get(k, d) { try { const v = localStorage.getItem(KEY(k)); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(KEY(k), v); } catch (e) { /* storage may be blocked; reading still works */ } }
  };

  // ---------- language & theme ----------
  const params = new URLSearchParams(location.search);
  let lang = params.get('lang') || store.get('lang', null) || 'zh';
  if (lang !== 'en') lang = 'zh';
  let theme = params.get('theme') || store.get('theme', null) ||
    (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');

  function applyLang(l, persist) {
    lang = l;
    document.documentElement.dataset.lang = l;
    document.documentElement.lang = l === 'zh' ? 'zh-Hant' : 'en';
    if (persist) store.set('lang', l);
    document.querySelectorAll('[data-setlang]').forEach(b => b.classList.toggle('active', b.dataset.setlang === l));
    updateTitle();
    document.dispatchEvent(new CustomEvent('langchange', { detail: l }));
  }
  function applyTheme(t, persist) {
    theme = t;
    document.documentElement.dataset.theme = t;
    if (persist) store.set('theme', t);
  }
  const t = (o) => (o == null ? '' : typeof o === 'string' ? o : (o[lang] ?? o.zh ?? o.en ?? ''));
  const both = (o) => `<span class="zh">${o.zh}</span><span class="en">${o.en}</span>`;

  // ---------- course helpers ----------
  const chapters = [];
  C.stages.forEach(s => s.chapters.forEach(c => { c.stage = s; chapters.push(c); }));
  const idx = chapters.findIndex(c => c.id === chId);
  const cur = chapters[idx];
  const isDone = (id) => store.get('done:' + id, '') === '1';

  function updateProgress() {
    const side = document.querySelector('.sidebar');
    if (!side) return;
    const done = chapters.filter(c => isDone(c.id)).length;
    side.querySelector('[data-progress-count]').textContent = done + '/' + chapters.length;
    side.querySelector('.bar > i').style.width = (chapters.length ? 100 * done / chapters.length : 0) + '%';
    side.querySelectorAll('[data-nav-ch]').forEach(mark => {
      mark.hidden = !isDone(mark.dataset.navCh);
    });
  }

  function updateTitle() {
    const site = t(C.title);
    if (page === 'chapter' && cur) document.title = `${cur.id} ${t(cur.title)} · ${site}`;
    else if (page === 'glossary') document.title = `${lang === 'zh' ? '名詞表' : 'Glossary'} · ${site}`;
    else document.title = site;
  }

  // ---------- chrome: top bar + sidebar + toc ----------
  function renderChrome() {
    const top = document.createElement('header');
    top.className = 'topbar';
    top.innerHTML = `
      <button class="btn menu-btn" id="menuBtn" aria-label="menu">☰</button>
      <a class="brand" href="${root}index.html">${both(C.title)}<span class="tag">${C.specRev || ''}</span></a>
      <span class="spacer"></span>
      <a class="btn" href="${root}glossary.html" title="Glossary">📖 <span class="zh">名詞表</span><span class="en">Glossary</span></a>
      <div class="seg" role="group" aria-label="language">
        <button data-setlang="zh">中文</button><button data-setlang="en">EN</button>
      </div>
      <button class="btn" id="themeBtn" aria-label="theme">◐</button>`;
    body.prepend(top);
    top.querySelectorAll('[data-setlang]').forEach(b => b.addEventListener('click', () => applyLang(b.dataset.setlang, true)));
    top.querySelector('#themeBtn').addEventListener('click', () => applyTheme(theme === 'dark' ? 'light' : 'dark', true));
    top.querySelector('#menuBtn').addEventListener('click', () => body.classList.toggle('nav-open'));

    const side = document.querySelector('.sidebar');
    if (side) {
      let h = `<div class="progress"><span class="zh">學習進度</span><span class="en">Progress</span> <span data-progress-count aria-live="polite"></span>
               <div class="bar"><i></i></div></div>
               <a class="nav" href="${root}../index.html"><span class="num">↗</span>${both({ zh: 'PCIe / CXL 學習首頁', en: 'PCIe / CXL learning home' })}</a>
               <a class="nav ${page === 'home' ? 'current' : ''}" href="${root}index.html"><span class="num">⌂</span>${both({ zh: '課程首頁', en: 'Course home' })}</a>`;
      C.stages.forEach(s => {
        h += `<div class="group">${both(s.title)}</div>`;
        s.chapters.forEach(c => {
          h += `<a class="nav ${c.id === chId ? 'current' : ''}" href="${root}chapters/${c.slug}.html">
                  <span class="num">${c.id}</span><span>${both(c.title)}</span><span class="done" data-nav-ch="${c.id}" hidden>✓</span></a>`;
        });
      });
      side.innerHTML = h;
      updateProgress();
    }

    const toc = document.querySelector('.toc');
    const main = document.querySelector('main.content');
    if (toc && main) {
      const hs = [...main.querySelectorAll('h2[id]')];
      toc.innerHTML = `<div class="title">${both({ zh: '本頁內容', en: 'On this page' })}</div>` +
        hs.map(hd => `<a href="#${hd.id}">${hd.innerHTML}</a>`).join('');
      const links = [...toc.querySelectorAll('a')];
      const obs = new IntersectionObserver(es => {
        es.forEach(e => {
          if (e.isIntersecting) links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id));
        });
      }, { rootMargin: '-10% 0px -80% 0px' });
      hs.forEach(hd => obs.observe(hd));
    }
  }

  // ---------- chapter footer: complete button + pager ----------
  function renderChapterFooter() {
    const main = document.querySelector('main.content');
    if (!main || page !== 'chapter' || !cur) return;
    const row = document.createElement('div');
    row.className = 'complete-row';
    const btn = document.createElement('button');
    btn.className = 'btn';
    const paint = () => {
      const d = isDone(cur.id);
      btn.classList.toggle('on', d);
      btn.innerHTML = d ? both({ zh: '✓ 已完成本章', en: '✓ Chapter completed' }) : both({ zh: '標記本章為已完成', en: 'Mark chapter as complete' });
    };
    btn.addEventListener('click', () => {
      store.set('done:' + cur.id, isDone(cur.id) ? '' : '1');
      paint();
      updateProgress();
    });
    paint();
    row.appendChild(btn);
    main.appendChild(row);

    const prev = chapters[idx - 1], next = chapters[idx + 1];
    const pager = document.createElement('nav');
    pager.className = 'pager';
    pager.innerHTML =
      (prev ? `<a class="prev" href="${prev.slug}.html"><small>← ${both({ zh: '上一章', en: 'Previous' })}</small>${prev.id} ${both(prev.title)}</a>` : '<span></span>') +
      (next ? `<a class="next" href="${next.slug}.html"><small>${both({ zh: '下一章', en: 'Next' })} →</small>${next.id} ${both(next.title)}</a>` : '');
    main.appendChild(pager);
  }

  // ---------- media (video + slides) ----------
  // Video versions: videos/<slug>.<id>.mp4/.vtt; voice = narration and subtitle language.
  const VIDEO_VERSIONS = [
    { id: 'zh', voice: 'zh', label: { zh: '中文', en: 'Chinese' } },
    { id: 'en', voice: 'en', label: { zh: '英文', en: 'English' } },
    { id: 'zh-dub', voice: 'zh', label: { zh: '英文畫面・中文配音', en: 'EN slides, ZH voice' } },
  ];
  function renderMedia() {
    document.querySelectorAll('.media[data-slug]').forEach(m => {
      const slug = m.dataset.slug;
      const picker = document.createElement('div');
      picker.className = 'video-pick';
      const pickId = 'video-pick-' + slug;
      picker.innerHTML = `<span id="${pickId}">${both({ zh: '影片版本', en: 'Video' })}</span>` +
        `<div class="seg" role="group" aria-labelledby="${pickId}">` +
        VIDEO_VERSIONS.map(v => `<button type="button" data-version="${v.id}" aria-pressed="false">${both(v.label)}</button>`).join('') + '</div>';
      const vid = document.createElement('video');
      vid.controls = true; vid.preload = 'metadata';
      const captions = document.createElement('a');
      captions.download = '';
      captions.innerHTML = both({ zh: '下載字幕', en: 'Download captions' });
      const captionHelp = document.createElement('p');
      if (location.protocol === 'file:') {
        captionHelp.innerHTML = both({
          zh: '以本機 HTTP 開啟課程即可在播放器使用字幕。',
          en: 'Open the course over local HTTP to use captions in the player.',
        }) + ' ';
      }
      captionHelp.append(captions);
      const missing = document.createElement('div');
      missing.className = 'box note';
      missing.style.display = 'none';
      missing.innerHTML = both({ zh: '目前無法載入這個版本的影片。你可以改選其他版本，或開啟投影片繼續學習。', en: 'This video could not be loaded. Choose another version or open the slides to continue.' });
      const links = document.createElement('div');
      links.className = 'links';
      links.innerHTML = `<a class="btn primary" target="_blank" rel="noopener">▶ ${both({ zh: '開啟投影片', en: 'Open slides' })}</a>
                         <a class="btn" target="_blank" rel="noopener">${both({ zh: '投影片＋講稿', en: 'Slides + script' })}</a>`;
      const [slideLink, notesLink] = links.querySelectorAll('a');
      // The chosen version is remembered per page language; by default it follows the page language.
      // Keep it in memory too, so the picker still works when localStorage is blocked.
      const picked = {};
      const chosen = () => VIDEO_VERSIONS.find(v => v.id === (picked[lang] || store.get('video:' + lang, lang))) || VIDEO_VERSIONS[0];
      let loaded, pendingResume;   // pendingResume = { at, play, fn } while a same-narration switch waits for metadata
      const cancelResume = () => {
        if (pendingResume) vid.removeEventListener('loadedmetadata', pendingResume.fn);
        pendingResume = null;
      };
      const setSrc = () => {
        const v = chosen();
        picker.querySelectorAll('[data-version]').forEach(b => {
          const on = b.dataset.version === v.id;
          b.classList.toggle('active', on);
          b.setAttribute('aria-pressed', String(on));
        });
        slideLink.href = `${root}slides/${slug}.html?lang=${lang}`;
        notesLink.href = slideLink.href + '&notes=1';
        if (loaded === v) return;
        // zh and zh-dub are built from the same narration audio, so keep the playback position between them,
        // including a position still waiting to be restored when the learner switches again quickly.
        let resume = null;
        if (loaded && loaded.voice === v.voice) {
          resume = pendingResume ? { at: pendingResume.at, play: pendingResume.play }
            : vid.currentTime > 0 ? { at: vid.currentTime, play: !vid.paused } : null;
        }
        const captionsOn = [...vid.textTracks].some(tt => tt.mode === 'showing');
        cancelResume();
        loaded = v;
        missing.style.display = 'none'; vid.style.display = '';
        captionHelp.hidden = false;
        vid.querySelectorAll('track').forEach(tr => tr.remove());
        captions.href = `${root}videos/${slug}.${v.id}.vtt`;
        if (location.protocol !== 'file:') {
          const tr = document.createElement('track');
          tr.kind = 'subtitles'; tr.srclang = v.voice; tr.label = v.voice === 'zh' ? '中文' : 'English';
          tr.src = captions.href;
          vid.appendChild(tr);
          if (captionsOn) tr.track.mode = 'showing';
        }
        vid.src = `${root}videos/${slug}.${v.id}.mp4`;
        if (resume) {
          const fn = () => {
            pendingResume = null;
            vid.currentTime = Math.min(resume.at, vid.duration || resume.at);
            if (resume.play) vid.play().catch(() => {});
          };
          pendingResume = { ...resume, fn };
          vid.addEventListener('loadedmetadata', fn, { once: true });
        }
      };
      picker.addEventListener('click', e => {
        const b = e.target.closest('[data-version]');
        if (!b) return;
        picked[lang] = b.dataset.version;
        store.set('video:' + lang, b.dataset.version);
        setSrc();
      });
      vid.addEventListener('error', () => {
        cancelResume();
        loaded = null;          // clicking the same version again retries the load
        vid.style.display = 'none';
        missing.style.display = '';
        captionHelp.hidden = true;
      });
      setSrc();
      document.addEventListener('langchange', setSrc);
      m.append(picker, vid, missing, captionHelp, links);
    });
  }

  function initLessonTools() {
    document.querySelectorAll('[data-lesson-trace]').forEach(trace => {
      const steps = [...trace.querySelectorAll('[data-trace-step]')];
      const nodes = [...trace.querySelectorAll('[data-node]')];
      const back = trace.querySelector('[data-trace-back]');
      const next = trace.querySelector('[data-trace-next]');
      const progress = trace.querySelector('[data-trace-progress]');
      let index = 0;
      const paint = () => {
        steps.forEach((step, i) => { step.hidden = i !== index; });
        nodes.forEach((node, i) => node.classList.toggle('current', i === index));
        back.disabled = index === 0;
        next.disabled = index === steps.length - 1;
        progress.textContent = (index + 1) + ' / ' + steps.length;
      };
      back.addEventListener('click', () => { index -= 1; paint(); });
      next.addEventListener('click', () => { index += 1; paint(); });
      paint();
    });
    document.querySelectorAll('[data-hdm-calculator]').forEach(calculator => {
      const offset = calculator.querySelector('input');
      const result = calculator.querySelector('output');
      const paint = () => {
        if (!offset.value || !offset.validity.valid) {
          result.textContent = t({ zh: '請輸入 0 到 4095 的整數。', en: 'Enter an integer from 0 to 4095.' });
          return;
        }
        const stripe = Math.floor(offset.valueAsNumber / 256);
        const target = stripe % 2;
        const displacement = Math.floor(stripe / 2) * 256 + offset.valueAsNumber % 256;
        result.textContent = t({
          zh: `條帶 ${stripe}，Target ${target}，裝置內偏移 ${displacement} bytes`,
          en: `Stripe ${stripe}, target ${target}, device-local offset ${displacement} bytes`,
        });
      };
      offset.addEventListener('input', paint);
      document.addEventListener('langchange', paint);
      paint();
    });
  }

  // ---------- glossary tooltips ----------
  function initGlossary() {
    const tip = document.createElement('div');
    tip.id = 'gloss-tip';
    tip.setAttribute('role', 'tooltip');
    body.appendChild(tip);
    let pinned = null;
    const show = (el) => {
      const key = el.dataset.term || el.textContent.trim();
      const e = G[key];
      if (!e) return;
      tip.innerHTML = `<b>${key}</b>${e.full ? `<span class="full">${e.full}</span>` : ''}${t(e)}`;
      tip.style.display = 'block';
      const r = el.getBoundingClientRect();
      const w = Math.min(340, window.innerWidth - 20);
      let x = r.left + window.scrollX;
      x = Math.max(10, Math.min(x, window.scrollX + window.innerWidth - w - 10));
      tip.style.left = x + 'px';
      tip.style.top = (r.bottom + window.scrollY + 6) + 'px';
    };
    const hide = () => { if (!pinned) tip.style.display = 'none'; };
    document.querySelectorAll('.g').forEach(el => {
      el.tabIndex = 0;
      el.addEventListener('mouseenter', () => show(el));
      el.addEventListener('mouseleave', hide);
      el.addEventListener('focus', () => show(el));
      el.addEventListener('blur', () => { pinned = null; hide(); });
      el.addEventListener('click', (ev) => { ev.stopPropagation(); pinned = pinned === el ? null : el; show(el); });
    });
    document.addEventListener('click', () => { pinned = null; tip.style.display = 'none'; });
  }

  // ---------- quizzes ----------
  // <div class="q" data-answer="b"> .stem, label>input[value], .explain </div>
  function initQuiz() {
    document.querySelectorAll('.q').forEach((q, qi) => {
      const ans = (q.dataset.answer || '').split(',');
      q.querySelectorAll('input').forEach(inp => {
        inp.name = inp.name || 'q' + qi;
        inp.addEventListener('change', () => {
          q.classList.add('answered');
          q.querySelectorAll('label').forEach(l => {
            const v = l.querySelector('input').value;
            l.classList.remove('right', 'wrong');
            if (ans.includes(v)) l.classList.add('right');
            else if (l.querySelector('input').checked) l.classList.add('wrong');
          });
        });
      });
    });
  }

  // ---------- home page cards ----------
  function renderHome() {
    const host = document.getElementById('course-map');
    if (!host) return;
    let h = '';
    C.stages.forEach(s => {
      h += `<section class="stage"><h2>${both(s.title)}</h2><p class="stage-desc">${both(s.desc || { zh: '', en: '' })}</p><div class="cards">`;
      s.chapters.forEach(c => {
        h += `<a class="card" href="chapters/${c.slug}.html">
          ${isDone(c.id) ? '<span class="done-badge">✓</span>' : ''}
          <span class="num">CH ${c.id}</span><h3>${both(c.title)}</h3><p>${both(c.summary)}</p>
          <div class="foot"><span class="pill">⏱ ${c.mins} min</span><span class="pill spec">${c.spec}</span></div></a>`;
      });
      h += `</div></section>`;
    });
    host.innerHTML = h;
  }

  // ---------- glossary page ----------
  function renderGlossaryPage() {
    const host = document.getElementById('gloss-list');
    if (!host) return;
    const input = document.getElementById('gloss-q');
    const keys = Object.keys(G).sort((a, b) => a.localeCompare(b));
    const draw = () => {
      const q = (input.value || '').toLowerCase();
      host.innerHTML = keys.filter(k => {
        const e = G[k];
        return !q || (k + ' ' + (e.full || '') + ' ' + e.zh + ' ' + e.en).toLowerCase().includes(q);
      }).map(k => {
        const e = G[k];
        return `<dt id="term-${k.replace(/[^A-Za-z0-9]/g, '_')}">${k}${e.full ? `<span class="full">${e.full}</span>` : ''}</dt><dd>${both(e)}</dd>`;
      }).join('');
    };
    input.addEventListener('input', draw);
    draw();
  }

  // ---------- boot ----------
  applyTheme(theme, false);
  applyLang(lang, false);
  renderChrome();
  renderHome();
  renderGlossaryPage();
  renderChapterFooter();
  renderMedia();
  initLessonTools();
  initGlossary();
  initQuiz();
  applyLang(lang, false); // repaint toggles inserted by renderChrome

  window.Site = {
    get lang() { return lang; }, t, both, store, course: C, chapters,
    onLang(fn) { document.addEventListener('langchange', () => fn(lang)); fn(lang); }
  };
})();
