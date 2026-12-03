/* Grid and Glint — page behaviour shared by every page.

   Loaded by the static reference pages. Anything that exists on only one page
   (the manifesto, the process line, the WebGL hero) is guarded
   on its element, so a page without it simply skips that block instead of
   throwing and taking every later feature down with it.

   The Webflow build does NOT load this file: there, the menu is a native
   interaction and the rest is not built yet. If that changes, pin it like
   glint.css — never paste it into an embed. */
(function () {
  var root = document.documentElement;
  var reduce = false; try { reduce = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
  function pad(v, n) { v = Math.max(0, Math.round(v)); return ('0000' + v).slice(-(n || 4)); }
  function css(n, d) { var v = getComputedStyle(root).getPropertyValue(n).trim(); return v || d; }
  function hex(s, d) { var m = /^#([0-9a-f]{6})/i.exec(s || ''); if (!m) return d; var h = m[1]; return [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255]; }
  function isDark() { return dot3(hex(css('--bg', '#1a1a1a'), [0.1, 0.1, 0.1])) < 0.5; }
  function dot3(c) { return (c[0] + c[1] + c[2]) / 3; }

  /* ---- theme toggle, also on the A key ---- */
  var themeListeners = [];
  function flipTheme() { root.setAttribute('data-theme', isDark() ? 'light' : 'dark'); themeListeners.forEach(function (f) { f(); }); }
  document.querySelectorAll('.theme-btn').forEach(function (b) { b.addEventListener('click', flipTheme); });
  addEventListener('keydown', function (e) { if ((e.key === 'a' || e.key === 'A') && !/INPUT|TEXTAREA/.test(document.activeElement.tagName) && !e.metaKey && !e.ctrlKey) flipTheme(); });

  /* ---- in-page links: a short eased scroll ----
     The same curve webflow.js uses for its anchor links, at the 0.3 multiplier
     the Webflow pages set with data-scroll-time="0.3" on <body>, so a click on
     "Systems" moves the same way in both builds: about 0.4 s for a short hop, 0.7 s
     for the length of the homepage. CSS scroll-behavior: smooth stays off: in
     Webflow it stacks on webflow.js's own animation and doubled the wait. */
  var SCROLL_TIME = 0.3;
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey) return;
    if (a.host !== location.host || a.pathname !== location.pathname || !/^#[a-zA-Z][\w:.-]*$/.test(a.hash)) return;
    var el = document.getElementById(a.hash.slice(1));
    if (!el) return;
    e.preventDefault();
    if (location.hash !== a.hash) history.pushState(null, '', a.hash);
    var from = scrollY, to = Math.round(el.getBoundingClientRect().top + scrollY), d = to - from;
    var ms = reduce ? 0 : Math.max(0, (472.143 * Math.log(Math.abs(d) + 125) - 2000) * SCROLL_TIME), t0 = performance.now();
    function done() { el.setAttribute('tabindex', el.getAttribute('tabindex') || '-1'); el.focus({ preventScroll: true }); }
    if (!ms) { scrollTo(0, to); done(); return; }
    (function step(now) {
      var k = Math.min(1, (now - t0) / ms);
      scrollTo(0, from + d * (k < 0.5 ? 4 * k * k * k : (k - 1) * (2 * k - 2) * (2 * k - 2) + 1));
      if (k < 1) requestAnimationFrame(step); else done();
    })(t0);
  });

  /* ---- menu for mobile and tablet ----
     A button, not :target or a checkbox, because the close has to play the
     open in reverse; both of those snap shut. The page is held still while it
     is open so the view does not jump back to the top on close. */
  var burger = document.getElementById('burger'), menu = document.getElementById('menu'), held = 0;
  function setMenu(open, refocus) {
    if (open === (burger.getAttribute('aria-expanded') === 'true')) return;
    burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    menu.classList.toggle('open', open);
    burger.classList.toggle('open', open);
    root.classList.toggle('menu-open', open);
    if (open) { held = scrollY; document.body.style.cssText = 'position:fixed;top:' + -held + 'px;left:0;right:0'; }
    /* the read forces a reflow: until the document is tall again the browser
       clamps the restore to the collapsed height and lands short */
    else { document.body.style.cssText = ''; void document.body.offsetHeight; scrollTo({ top: held, behavior: 'instant' }); if (refocus) burger.focus(); }
  }
  burger.addEventListener('click', function () { setMenu(burger.getAttribute('aria-expanded') !== 'true', true); });
  menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
  addEventListener('keydown', function (e) { if (e.key === 'Escape') setMenu(false, true); });
  var wide = matchMedia('(min-width: 1025px)');
  function onWide(e) { if (e.matches) setMenu(false); }
  if (wide.addEventListener) wide.addEventListener('change', onWide); else wide.addListener(onWide);

  /* ---- clock and coordinates: measured, never typed in ---- */
  var clock = document.getElementById('clock'), xy = document.getElementById('xy');
  function tick() { var d = new Date(), off = -d.getTimezoneOffset() / 60; clock.textContent = 'GMT' + (off < 0 ? '-' : '+') + Math.abs(off).toString().replace('.5', ':30') + ' ' + pad(d.getHours(), 2) + ':' + pad(d.getMinutes(), 2) + ':' + pad(d.getSeconds(), 2); }
  tick(); setInterval(tick, 1000);

  /* ---- crosshair cursor ---- */
  var cur = document.getElementById('cur'), curxy = document.getElementById('cur-xy');
  var fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  addEventListener('pointermove', function (e) {
    xy.textContent = pad(e.clientX) + ' X ' + pad(e.clientY) + ' Y';
    if (!fine || !cur) return;
    cur.classList.add('live');
    cur.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)' + (e.target.closest && e.target.closest('a,button,input') ? ' scale(1.6)' : '');
    curxy.textContent = pad(e.clientX) + ' · ' + pad(e.clientY);
  }, { passive: true });
  document.addEventListener('pointerleave', function () { if (cur) cur.classList.remove('live'); });

  /* ---- text scramble on hover, mono-decoder style ---- */
  var GL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+×#';
  document.querySelectorAll('.scr').forEach(function (el) {
    var node = el.firstChild; if (!node || node.nodeType !== 3) return;
    var orig = node.textContent, busy = false;
    el.addEventListener('mouseenter', function () {
      if (reduce || busy) return; busy = true; var f = 0;
      (function step() {
        node.textContent = orig.split('').map(function (c, i) { return i < f / 2 ? c : GL[(Math.random() * GL.length) | 0]; }).join('');
        if (f++ < orig.length * 2) requestAnimationFrame(step); else { node.textContent = orig; busy = false; }
      })();
    });
  });

  /* ---- magnetic buttons ---- */
  if (fine && !reduce) document.querySelectorAll('.mag').forEach(function (b) {
    b.addEventListener('pointermove', function (e) { var r = b.getBoundingClientRect(); b.style.transform = 'translate(' + ((e.clientX - r.left - r.width / 2) * 0.18) + 'px,' + ((e.clientY - r.top - r.height / 2) * 0.28) + 'px)'; });
    b.addEventListener('pointerleave', function () { b.style.transform = ''; });
  });

  /* ---- reveal: visible at rest, a short settle when it enters ---- */
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }); }, { rootMargin: '0px 0px -10% 0px' });
    document.querySelectorAll('.rv').forEach(function (el, i) { el.style.animationDelay = (i % 4) * 80 + 'ms'; if (el.getBoundingClientRect().top > innerHeight) io.observe(el); });
  }

  /* ---- manifesto: words light as you read; process fills as you scroll ----
     Independent of each other: a service page has the process but no
     manifesto, and its steps must still light. */
  var man = document.getElementById('manifesto'), proc = document.getElementById('proc');
  var words = [], steps = [], bar = null;
  if (man) {
    (function split() {
      var out = [];
      man.childNodes.forEach(function (n) {
        if (n.nodeType === 3) n.textContent.split(/(\s+)/).forEach(function (w) { out.push(/^\s+$/.test(w) || !w ? document.createTextNode(w) : mk(w, false)); });
        else out.push(mk(n.textContent, true));
      });
      function mk(t, g) { var s = document.createElement('span'); s.className = 'w' + (g ? ' g' : ''); s.textContent = t; return s; }
      man.textContent = ''; out.forEach(function (n) { man.appendChild(n); });
    })();
    words = man.querySelectorAll('.w');
  }
  if (proc) { steps = proc.querySelectorAll('li'); bar = proc.querySelector('.line b'); }
  function onScroll() {
    if (man) {
      var r = man.getBoundingClientRect(), p = (innerHeight * 0.85 - r.top) / (r.height + innerHeight * 0.35);
      p = reduce ? 1 : Math.max(0, Math.min(1, p));
      var n = Math.round(p * words.length);
      words.forEach(function (w, i) { w.classList.toggle('on', i < n); });
    }
    if (proc) {
      var q = proc.getBoundingClientRect(), pp = reduce ? 1 : Math.max(0, Math.min(1, (innerHeight * 0.8 - q.top) / (q.height + innerHeight * 0.2)));
      if (bar) bar.style.setProperty('--p', pp.toFixed(3));
      steps.forEach(function (s, i) { s.classList.toggle('on', pp >= i / steps.length + 0.02); });
    }
  }
  if (man || proc) { addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll); onScroll(); }

  /* ---- project form ---- */
  /* ?service=<slug> from a "Start a project" link picks the matching option.
     The reference page has no backend, so a submit shows the fail message
     pointing at email; Webflow's native form is the one that sends. */
  var brief = document.getElementById('brief');
  if (brief) {
    var pick = { 'brand-experience': 'Brand experience', 'brand-identity': 'Brand experience', 'webflow-websites': 'Webflow website', 'systems': 'Custom Systems' }[new URLSearchParams(location.search).get('service')];
    var chip = pick && brief.querySelector('input[name="' + pick + '"]');
    if (chip) chip.checked = true;
    brief.addEventListener('submit', function (e) {
      e.preventDefault();
      var fail = brief.parentNode.querySelector('.w-form-fail');
      if (fail) fail.hidden = false;
    });
  }

  /* ---- Ask Glint: scripted demo ---- */
  var panel = document.getElementById('panel'), launch = document.getElementById('launch'), log = document.getElementById('log');
  var A = {
    'Can you build us a chatbot?': 'Yes. We build assistants like this one, connected to your content and your CRM, in your brand voice, with a person reviewing what matters. Each build is scoped before it starts, and your Product Spec sets the timeline.',
    'How long does a website take?': 'Most sites take 6 to 10 weeks: two for the system, the rest for design and build. Identity plus website runs about 12.',
    'Do you build in Webflow?': 'Yes. We set up your design tokens as Webflow variables and build a CMS your team can edit without us.',
    'What does it cost?': 'Brand identity starts at \u20b145,000, a Webflow website at \u20b165,000, and both together at \u20b195,000. Custom Systems start at \u20b1350,000 plus the server. Your exact price is in the written proposal we send within 48 hours of our first call.'
  };
  function setOpen(o) { panel.hidden = !o; launch.setAttribute('aria-expanded', String(o)); if (!o) launch.focus(); }
  launch.addEventListener('click', function () { setOpen(panel.hidden); });
  document.getElementById('close').addEventListener('click', function () { setOpen(false); });
  document.getElementById('sug').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var q = b.textContent, m = document.createElement('div'); m.className = 'msg me'; m.textContent = q; log.appendChild(m);
    setTimeout(function () { var r = document.createElement('div'); r.className = 'msg bot'; r.textContent = A[q]; log.appendChild(r); log.scrollTop = log.scrollHeight; }, reduce ? 0 : 450);
    log.scrollTop = log.scrollHeight;
  });

  /* ---- the hero: the logomark in mint glass, now in assets/glint-hero.js ---- */
  if (window.GlintHero && document.getElementById('stage')) GlintHero.mount({ stage: '#stage', fallback: '#stage-fallback', pointerTarget: '.hero' });


  /* ---- case studies: reveals, decode, count-up and the section rail ----
     Every block is visible without this. With motion allowed, .cs-motion
     hides the reveal states and .in plays them once, as each block enters.
     The rail works either way: it only says where the reader is. */
  var cs = document.querySelector('main.cs');
  if (cs) {
    var decode = function (el) {
      var node = el.firstChild; if (!node || node.nodeType !== 3) return;
      var orig = node.textContent, f = 0;
      (function step() {
        node.textContent = orig.split('').map(function (c, i) { return c === ' ' || i < f / 2 ? c : GL[(Math.random() * GL.length) | 0]; }).join('');
        if (f++ < orig.length * 2) requestAnimationFrame(step); else node.textContent = orig;
      })();
    };
    var count = function (el) {
      var to = +el.getAttribute('data-count'), t0 = 0;
      requestAnimationFrame(function step(t) {
        if (!t0) t0 = t;
        var k = Math.min(1, (t - t0) / 600);
        el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3)));
        if (k < 1) requestAnimationFrame(step);
      });
    };
    if (!reduce && 'IntersectionObserver' in window) {
      root.classList.add('cs-motion');
      var cio = new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          if (!e.isIntersecting) return;
          var t = e.target; t.classList.add('in'); t.setAttribute('data-in-at', Date.now()); cio.unobserve(t);
          if (t.classList.contains('cs-part')) t.querySelectorAll('.cs-k .scr').forEach(decode);
          if (t.classList.contains('cs-log')) t.querySelectorAll('.scr').forEach(function (s, i) { setTimeout(function () { decode(s); }, i * 60); });
          if (t.classList.contains('cs-stats')) t.querySelectorAll('[data-count]').forEach(count);
          if (t.hasAttribute('data-cs-layout') && t.csPlay) t.csPlay();
        });
      }, { rootMargin: '0px 0px -12% 0px' });
      cs.querySelectorAll('.cs-rise, .cs-glint, .cs-join, .cs-part, .cs-log, .cs-stats, .cs-svg').forEach(function (el) { cio.observe(el); });
    }
    /* The layout rule, live: the template is re-set for each format with the
       same maths as the guidelines. Margin = longest side / 25, three columns,
       and the headline fills the width in steps of 8. The buttons let the
       reader try it; the first time it is seen it runs through all three. */
    var lay = cs.querySelector('[data-cs-layout]');
    if (lay) {
      var FMT = { banner: [1500, 500, 'Banner'], post: [1080, 1080, 'Post'], story: [1080, 1920, 'Story'] };
      var sp = +lay.getAttribute('data-space'), cap = +lay.getAttribute('data-cap'), lead = +lay.getAttribute('data-lead');
      var bd = lay.querySelector('.u-bd'), board = lay.querySelector('.u-board'), mg = lay.querySelector('.u-mg'), cols = lay.querySelectorAll('.u-col');
      var fig = lay.closest('figure'), btns = fig.querySelectorAll('.u-fmt button'), ws = {};
      lay.querySelectorAll('.u-w').forEach(function (g) { ws[g.getAttribute('data-w')] = { g: g, em: +g.getAttribute('data-em') }; });
      var solve = function (f) {
        var W = FMT[f][0], H = FMT[f][1], L = f === 'banner' ? [['SMILE', 'MORE'], ['CONFIDENTLY']] : [['SMILE'], ['MORE'], ['CONFIDENTLY']];
        var m = Math.max(W, H) / 25, wid = 0, pos = {};
        L.forEach(function (l) { var e = sp * (l.length - 1); l.forEach(function (w) { e += ws[w].em; }); if (e > wid) wid = e; });
        var fs = Math.max(8, Math.floor(Math.min((W - 2 * m) / wid, (H - 2 * m) / (cap + lead * (L.length - 1))) / 8) * 8), y = m + cap * fs;
        L.forEach(function (l) { var x = m; l.forEach(function (w) { pos[w] = [x, y]; x += (ws[w].em + sp) * fs; }); y += lead * fs; });
        return { W: W, H: H, m: m, fs: fs, pos: pos };
      };
      var draw = function (s) {
        var S = 860 / Math.max(s.W, s.H), in2 = s.W - 2 * s.m;
        bd.setAttribute('transform', 'translate(' + (1000 - s.W * S) / 2 + ' ' + (1000 - s.H * S) / 2 + ') scale(' + S + ')');
        board.setAttribute('width', s.W); board.setAttribute('height', s.H);
        mg.setAttribute('x', s.m); mg.setAttribute('y', s.m); mg.setAttribute('width', in2); mg.setAttribute('height', s.H - 2 * s.m);
        cols.forEach(function (c, i) { var x = s.m + in2 * (i + 1) / 3; c.setAttribute('x1', x); c.setAttribute('x2', x); c.setAttribute('y1', s.m); c.setAttribute('y2', s.H - s.m); });
        for (var w in s.pos) ws[w].g.setAttribute('transform', 'translate(' + s.pos[w][0] + ' ' + s.pos[w][1] + ') scale(' + s.fs / 1000 + ')');
      };
      var read = function (f, s) {
        fig.querySelector('.u-fname').textContent = FMT[f][2];
        fig.querySelector('.u-dim').textContent = s.W + ' \u00d7 ' + s.H;
        fig.querySelector('.u-m').textContent = Math.round(s.m * 10) / 10;
        fig.querySelector('.u-fs').textContent = s.fs;
        btns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-fmt') === f ? 'true' : 'false'); });
      };
      var lstate = solve('post'), raf = 0, timers = [];
      var go = function (f) {
        var a = lstate, b = solve(f), t0 = 0;
        read(f, b); cancelAnimationFrame(raf);
        if (reduce) { draw(b); lstate = b; return; }
        var L = function (p, q, k) { return p + (q - p) * k; };
        raf = requestAnimationFrame(function step(t) {
          if (!t0) t0 = t;
          var k = Math.min(1, (t - t0) / 700), e = k < 0.5 ? 16 * Math.pow(k, 5) : 1 - Math.pow(-2 * k + 2, 5) / 2, s = { pos: {} };
          ['W', 'H', 'm', 'fs'].forEach(function (p) { s[p] = L(a[p], b[p], e); });
          for (var w in b.pos) s.pos[w] = [L(a.pos[w][0], b.pos[w][0], e), L(a.pos[w][1], b.pos[w][1], e)];
          draw(s); lstate = s;
          if (k < 1) raf = requestAnimationFrame(step); else lstate = b;
        });
      };
      btns.forEach(function (b) { b.addEventListener('click', function () { timers.forEach(clearTimeout); go(b.getAttribute('data-fmt')); }); });
      fig.querySelector('.u-fmt').hidden = false;
      lay.csPlay = function () { [['banner', 900], ['story', 2600], ['post', 4300]].forEach(function (p) { timers.push(setTimeout(function () { go(p[0]); }, p[1])); }); };
    }
    /* Scroll lens, after pivenilya.com's curved screen. Scroll speed drives
       it: a gentle scroll gives a hint, a flick a strong effect, and a little
       dispersion stays on visuals at the edges at rest.
       Every block bends and splits in WebGL (below); the edge bands blur, the
       film grain steps and the vignette deepens. Nothing on the page itself
       is moved. Off for reduced motion. */
    if (!reduce) {
      /* WebGL lens for the visuals: each finished SVG scene becomes a texture,
         and while the page moves a fixed canvas draws it on a fine mesh whose
         rows stretch outward near the top and bottom edges, so the corners
         overshoot toward their own side (the zone reaches deepest at the
         sides, like a curved screen), with red and blue pulled apart along the scroll. At
         rest the canvas clears and the real SVG shows again. Without WebGL
         the scenes stay as they are. */
      var gl = null, glc = null, glu = {}, nIdx = 0, tex = new Map(), defsHTML = '';
      var glEls = cs.querySelectorAll('svg.cs-svg');
      /* Every element is covered: each section (and the footer) is walked,
         and its content taken block by block. A block that holds an SVG
         scene is split, so the scene gets its own snapshot. */
      var items = [];
      var walk = function (el) {
        [].forEach.call(el.children, function (c) {
          if (c.matches('svg.cs-svg')) { items.push(c); return; }
          if (c.matches('script, style, link, meta, .u-defs, .cs-rail, [hidden]')) return;
          /* layout wrappers are split into their parts, so each part joins
             the lens as soon as it has settled */
          if (c.querySelector('svg.cs-svg') || c.matches('.inner, .cs-cols, .cs-pair, figure, .foot-cta, .foot-links')) { walk(c); return; }
          if (c.getBoundingClientRect().width || c.offsetHeight) items.push(c);
        });
      };
      [].forEach.call(cs.querySelectorAll(':scope > section'), walk);
      var foot = document.querySelector('.site-foot'); if (foot) walk(foot);
      (function () {
        try {
          glc = document.createElement('canvas'); glc.className = 'cs-gl'; glc.setAttribute('aria-hidden', 'true');
          gl = glc.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: true });
          if (!gl) { glc = null; return; }
          var sh = function (type, src) { var o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o); return o; };
          var vs = 'attribute vec2 aUv;uniform vec4 uRect;uniform vec2 uView;uniform float uK,uZone;varying vec2 vUv;varying float vT;' +
            'void main(){vUv=aUv;vec2 p=uRect.xy+aUv*uRect.zw;float nx=(p.x/uView.x)*2.-1.;float z=uZone*(.75+.75*nx*nx);' +
            'float tp=smoothstep(0.,1.,clamp((z-p.y)/z,0.,1.));float bt=smoothstep(0.,1.,clamp((p.y-(uView.y-z))/z,0.,1.));' +
            'float t=max(tp,bt);float s=t*t*uK;float sg=tp>bt?-1.:1.;float cx=uView.x*.5;p.x=cx+(p.x-cx)*(1.+.24*s);p.y+=sg*s*uZone*(.12+.5*nx*nx);vT=s;' +
            'gl_Position=vec4(p.x/uView.x*2.-1.,1.-p.y/uView.y*2.,0.,1.);}';
          var fs = 'precision mediump float;uniform sampler2D uTex;uniform float uSplit,uDir;varying vec2 vUv;varying float vT;' +
            'void main(){vec2 d=vec2(0.,vT*uSplit*uDir);vec4 c=texture2D(uTex,vUv),r=texture2D(uTex,vUv+d),b=texture2D(uTex,vUv-d);' +
            'gl_FragColor=vec4(r.r,c.g,b.b,max(c.a,max(r.a,b.a)));}';
          var pr = gl.createProgram();
          gl.attachShader(pr, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(pr);
          if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { gl = null; glc = null; return; }
          gl.useProgram(pr);
          ['uRect', 'uView', 'uK', 'uZone', 'uSplit', 'uDir', 'uTex'].forEach(function (n) { glu[n] = gl.getUniformLocation(pr, n); });
          var N = 40, v = [], ix = [];
          for (var j = 0; j <= N; j++) for (var i = 0; i <= N; i++) v.push(i / N, j / N);
          for (j = 0; j < N; j++) for (i = 0; i < N; i++) { var q = j * (N + 1) + i; ix.push(q, q + 1, q + N + 1, q + 1, q + N + 2, q + N + 1); }
          gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
          var al = gl.getAttribLocation(pr, 'aUv'); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0);
          gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
          nIdx = ix.length;
          gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
          var dd = document.querySelector('.u-defs defs'); defsHTML = dd ? dd.outerHTML : '';
          document.body.appendChild(glc);
        } catch (err) { gl = null; glc = null; }
      })();
      /* the labels are Anonymous Pro: embed it in the snapshots so text does
         not change font when the scene is swapped */
      var fontCSS = '', fontReady = (window.fetch ? fetch('https://fonts.googleapis.com/css2?family=Anonymous+Pro:wght@400;700&display=swap')
        .then(function (r) { return r.text(); })
        .then(function (css) {
          var blocks = css.split('@font-face').slice(1).filter(function (b) { return /U\+0000-00FF/.test(b); });
          return Promise.all(blocks.map(function (b) {
            var url = (b.match(/url\(([^)]+)\)/) || [])[1], wt = (b.match(/font-weight:\s*(\d+)/) || [])[1] || '400';
            return fetch(url).then(function (r) { return r.blob(); }).then(function (bl) {
              return new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res('@font-face{font-family:"Anonymous Pro";font-weight:' + wt + ';src:url(' + fr.result + ') format("woff2")}'); }; fr.readAsDataURL(bl); });
            });
          }));
        })
        .then(function (a) { fontCSS = a.join(''); })
        .catch(function () {}) : Promise.resolve());
      var played = function (svg) { var at = +svg.getAttribute('data-in-at') || 0; return svg.classList.contains('in') && Date.now() - at > 3400; };
      var layoutBusy = 0;
      /* only a scene at rest is swapped for its snapshot, so nothing jumps:
         it has played, and the layout template is not changing format */
      /* A block is handed to the lens only once its entrance has really
         finished: it has its .in, the scripted label decode and count-up
         have had their time, and the browser reports no running animation
         or transition inside it (the never-ending ribbon aside). Once
         settled it stays settled. */
      var settled = function (el, host) {
        if (el.__settled) return true;
        /* only blocks with a scripted decode or count-up need a moment more */
        var hold = (el.matches('.cs-k, .cs-log, .cs-stats') || el.querySelector('.scr, [data-count]')) ? 700 : 0;
        if (!host.classList.contains('in') || Date.now() - (+host.getAttribute('data-in-at') || 0) < hold) return false;
        /* everything inside with an entrance must have had it too */
        var REV = '.cs-rise, .cs-join, .cs-log, .cs-stats, .cs-glint, .cs-part, .cs-svg';
        if ((el.matches(REV) && !el.classList.contains('in')) || el.querySelector('.cs-rise:not(.in), .cs-join:not(.in), .cs-log:not(.in), .cs-stats:not(.in), .cs-glint:not(.in), .cs-svg:not(.in)')) return false;
        var inner = el.querySelectorAll('[data-in-at]');
        for (var q = 0; q < inner.length; q++) if (Date.now() - (+inner[q].getAttribute('data-in-at') || 0) < hold) return false;
        if (el.getAnimations) {
          var running = el.getAnimations({ subtree: true }).some(function (a) {
            var tm = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
            return a.playState === 'running' && !(tm && tm.iterations === Infinity);
          });
          if (running) return false;
        } else if (Date.now() - (+host.getAttribute('data-in-at') || 0) < 3400) return false;
        el.__settled = true;
        return true;
      };
      var ready = function (svg) {
        if (!(svg instanceof SVGElement)) {
          var host = svg.closest('[data-in-at]') || svg.querySelector('[data-in-at]');
          return host ? settled(svg, host) : document.readyState === 'complete';
        }
        if (!svg.hasAttribute('data-cs-layout') && !settled(svg, svg)) return false;
        if (svg.hasAttribute('data-cs-layout') && !played(svg)) return false;
        if (svg.hasAttribute('data-cs-layout')) return Date.now() > layoutBusy && Date.now() - (+svg.getAttribute('data-in-at') || 0) > 5600;
        return true;
      };
      var upload = function (srcImg) {
        var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, srcImg);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        return t;
      };
      /* Text blocks are snapshotted too (html-to-image, pinned), one at a
         time when the page is idle, so every element can bend. */
      var h2i = null, h2iFonts = null, queue = [], qbusy = false;
      var loadH2i = function () {
        if (!h2i) h2i = new Promise(function (res) {
          var sc = document.createElement('script');
          sc.src = 'https://cdn.jsdelivr.net/npm/html-to-image@1.11.11/dist/html-to-image.js';
          sc.onload = function () { res(window.htmlToImage || null); }; sc.onerror = function () { res(null); };
          document.head.appendChild(sc);
        });
        return h2i;
      };
      var pump = function () {
        if (qbusy || !queue.length) return;
        qbusy = true;
        var job = queue.shift(), el = job[0], entry = job[1];
        loadH2i().then(function (h) {
          if (!h) return null;
          var f = h2iFonts !== null ? Promise.resolve(h2iFonts) : h.getFontEmbedCSS(document.body).then(function (c) { h2iFonts = c; return c; }, function () { h2iFonts = ''; return ''; });
          var rr = el.getBoundingClientRect(), pr = Math.min(devicePixelRatio || 1, 2, 2048 / Math.max(1, rr.width, rr.height));
          return f.then(function (css) { return h.toCanvas(el, { pixelRatio: pr, fontEmbedCSS: css }); });
        }).then(function (cv) { if (cv && cv.width) { entry.t = upload(cv); entry.ready = true; } else entry.failed = true; }, function () { entry.failed = true; })
          .then(function () { qbusy = false; setTimeout(pump, 40); });
      };
      var rasterHtml = function (el) { var entry = { ready: false, t: null }; tex.set(el, entry); queue.push([el, entry]); pump(); };
      var raster = function (el) { if (el instanceof SVGElement) rasterSvg(el); else rasterHtml(el); };
      var rasterSvg = function (svg) { var entry0 = { ready: false, t: null }; tex.set(svg, entry0); fontReady.then(function () { rasterNow(svg, entry0); }); };
      var rasterNow = function (svg, entry) {
        var r = svg.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
        var w = Math.min(2048, Math.round(r.width * dpr)), h = Math.max(1, Math.round(w * r.height / r.width));
        var c = svg.cloneNode(true), src = svg.querySelectorAll('[class]'), dst = c.querySelectorAll('[class]');
        for (var i = 0; i < src.length; i++) {
          /* the texture has no stylesheet: carry over what the CSS sets */
          var cst = getComputedStyle(src[i]), st = '';
          ['fill', 'stroke', 'stroke-dasharray', 'stroke-opacity', 'fill-opacity', 'font-family', 'font-size', 'font-weight', 'letter-spacing'].forEach(function (k) { st += k + ':' + cst.getPropertyValue(k) + ';'; });
          dst[i].setAttribute('style', st);
        }
        /* the texture shows each scene's finished state, whether or not it has
           played yet: only the pager's two numbers need picking */
        var pd = played(svg);
        if (svg.querySelector('.u-ribbon')) svg.classList.add('u-hold');
        c.querySelectorAll('.u-p1').forEach(function (n) { n.setAttribute('opacity', pd ? '0' : '1'); });
        c.querySelectorAll('.u-p2').forEach(function (n) { n.setAttribute('opacity', pd ? '1' : '0'); });
        c.setAttribute('width', w); c.setAttribute('height', h); c.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        c.setAttribute('color', getComputedStyle(svg).color);
        c.insertAdjacentHTML('afterbegin', defsHTML + '<style>' + fontCSS + '</style>');
        var img = new Image();
        img.onload = function () { entry.t = upload(img); entry.ready = true; };
        img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(c));
      };
      var lay2 = cs.querySelector('[data-cs-layout]');
      if (lay2) lay2.closest('figure').addEventListener('click', function () { layoutBusy = Date.now() + 900; var e = tex.get(lay2); if (e && e.t) gl.deleteTexture(e.t); tex.delete(lay2); });
      /* snapshots are built while idle for blocks within a screen of view,
         as soon as each one has settled, and rebuilt after it changes */
      var near = new Set();
      var schedule = function (t) {
        if (t.__sched || tex.has(t) || (t.querySelector && t.querySelector('.u-ribbon'))) return;
        t.__sched = true;
        (function wait() {
          if (tex.has(t) || !near.has(t)) { t.__sched = false; return; }
          /* SVG snapshots show the finished scene, so they can be built before
             the scene has played; text is captured as it is, so it waits */
          var early = t instanceof SVGElement && !t.hasAttribute('data-cs-layout');
          if (!early && !ready(t)) { setTimeout(wait, 600); return; }
          var go = function () { t.__sched = false; if (!tex.has(t)) raster(t); };
          if (window.requestIdleCallback) requestIdleCallback(go, { timeout: 600 }); else setTimeout(go, 200);
        })();
      };
      if (gl && 'IntersectionObserver' in window) {
        var pre = new IntersectionObserver(function (es) {
          es.forEach(function (e) { if (e.isIntersecting) { near.add(e.target); schedule(e.target); } else near.delete(e.target); });
        }, { rootMargin: '100% 0px 100% 0px' });
        items.forEach(function (el) { pre.observe(el); });
      }
      var shown = new Set(), amt = new Map(), REST = 0.2, itemSet = new Set(items);
      if (location.hash === '#lensdebug') window.__lens = { items: items, tex: tex, shown: shown };
      var invalidate = function (it) {
        var e = tex.get(it); if (!e) return;
        if (e.t) gl.deleteTexture(e.t);
        tex.delete(it);
        if (shown.has(it)) { it.style.opacity = ''; shown.delete(it); amt.set(it, 0); }
        it.__settled = false;
        schedule(it);
      };
      if (gl && 'MutationObserver' in window) {
        var owner = function (n) { while (n && n !== document.body) { if (itemSet.has(n)) return n; n = n.parentNode; } return null; };
        new MutationObserver(function (ms) {
          ms.forEach(function (m) {
            var t = m.target.nodeType === 3 ? m.target.parentNode : m.target;
            if (t && t.closest && t.closest('#clock, #xy, #cur-xy')) return;   /* live readouts tick every second */
            if (m.type === 'attributes' && itemSet.has(t) && (m.attributeName === 'style' || m.attributeName === 'class')) return;
            var it = owner(t); if (it && tex.has(it) && tex.get(it).ready) invalidate(it);
          });
        }).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'transform', 'width', 'height', 'x', 'y', 'x1', 'x2', 'y1', 'y2', 'aria-pressed', 'hidden', 'href'] });
      }
      if (gl && 'MutationObserver' in window) new MutationObserver(function () {
        glRest(); tex.forEach(function (e) { if (e.t) gl.deleteTexture(e.t); }); tex.clear(); queue = [];
      }).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
      /* Each scene has its own strength, eased: it rises to REST while the
         scene sits at the top or bottom edge (a little dispersion is kept at
         rest), adds scroll speed on top, and falls back to zero before the
         live SVG is shown again, so nothing jumps at the hand-off. A scene
         with a moving ribbon keeps no resting effect, so the ribbon moves. */
      var glDraw = function (H, zone, dir) {
        if (!gl) return false;
        var W = innerWidth, dpr = Math.min(devicePixelRatio || 1, 2), busy = false;
        if (glc.width !== Math.round(W * dpr) || glc.height !== Math.round(H * dpr)) { glc.width = Math.round(W * dpr); glc.height = Math.round(H * dpr); }
        gl.viewport(0, 0, glc.width, glc.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        gl.uniform2f(glu.uView, W, H); gl.uniform1f(glu.uZone, zone); gl.uniform1f(glu.uDir, dir); gl.uniform1i(glu.uTex, 0);
        items.forEach(function (svg) {
          var r = svg.getBoundingClientRect(), vis = r.bottom > 0 && r.top < H, edge = r.top < zone * 1.5 || r.bottom > H - zone * 1.5;
          var live = !(svg instanceof SVGElement) || !!svg.querySelector('.u-ribbon'), ok = vis && edge && ready(svg), e = tex.get(svg);
          if (e && e.failed) return;
          if (ok && !e) { if (!(svg instanceof SVGElement) || !live || vel > 0.05) raster(svg); }
          /* last check before taking a block over: never mid-animation */
          if (ok && !shown.has(svg) && svg.getAnimations && svg.getAnimations({ subtree: true }).some(function (a) {
            var tm = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : null;
            return a.playState === 'running' && !(tm && tm.iterations === Infinity);
          })) ok = false;
          var target = ok && e && e.ready ? Math.min(1, (live ? 0 : REST) + vel * 1.1) : 0;
          var c = amt.get(svg) || 0;
          c += (target - c) * (target > c ? 0.22 : 0.12);
          if (Math.abs(target - c) < 0.002) c = target; else busy = true;
          amt.set(svg, c);
          if (c > 0.002 && vis && e && e.ready) {
            gl.bindTexture(gl.TEXTURE_2D, e.t);
            gl.uniform1f(glu.uK, c);
            gl.uniform4f(glu.uRect, r.left, r.top, r.width, r.height);
            gl.uniform1f(glu.uSplit, 14 / Math.max(1, r.height));          /* at most 14 screen pixels of split */
            gl.drawElements(gl.TRIANGLES, nIdx, gl.UNSIGNED_SHORT, 0);
            if (!shown.has(svg)) { svg.style.opacity = '0'; shown.add(svg); }
          } else if (shown.has(svg)) {
            svg.style.opacity = ''; shown.delete(svg); amt.set(svg, 0);
            if (live && svg instanceof SVGElement) { svg.classList.remove('u-hold'); if (e && e.t) gl.deleteTexture(e.t); tex.delete(svg); }
          }
        });
        return busy;
      };
      var glRest = function () {
        if (!gl) return;
        gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
        shown.forEach(function (svg) { svg.style.opacity = ''; amt.set(svg, 0); }); shown.clear();
      };
      var lens = document.createElement('div');
      lens.className = 'cs-lens'; lens.setAttribute('aria-hidden', 'true');
      lens.innerHTML = '<i class="cs-lens-t"></i><i class="cs-lens-b"></i><i class="cs-grain"></i><i class="cs-vig"></i>';
      document.body.appendChild(lens);
      var lastY = scrollY, lastT = 0, vel = 0, lraf = 0, gf = 0, sdir = 1;
      var lensFrame = function (t) {
        var dt = lastT ? Math.max(8, t - lastT) : 16, y = scrollY, jump = Math.abs(y - lastY), raw = Math.min(1, jump / dt / 4.5);
        if (y !== lastY) sdir = y > lastY ? 1 : -1;
        var dir = sdir;
        lastY = y; lastT = t;
        vel += (raw - vel) * (raw > vel ? 0.35 : 0.08);
        var H = innerHeight, zone = H * 0.32;
        root.style.setProperty('--lens', vel.toFixed(3));
        if (vel > 0.02 && (gf++ % 2 === 0)) lens.style.setProperty('--gx', ((Math.random() * 200) | 0) + 'px'), lens.style.setProperty('--gy', ((Math.random() * 200) | 0) + 'px');
        /* the canvas follows a frame behind the page: on a big single jump
           (a wheel tick without smooth scrolling) show the real scenes instead */
        var easing = jump > H * 0.12 ? (glRest(), true) : glDraw(H, zone, dir);
        if (vel > 0.003 || Math.abs(scrollY - lastY) > 0 || easing) lraf = requestAnimationFrame(lensFrame);
        else { lraf = 0; lastT = 0; vel = 0; root.style.setProperty('--lens', '0'); }
      };
      /* lastY is not reset here: a wheel tick has already moved the page when
         this fires, and that jump is exactly the movement to measure. */
      var kick = function () { if (!lraf) lraf = requestAnimationFrame(lensFrame); };
      addEventListener('scroll', kick, { passive: true });
      addEventListener('resize', kick);
      setInterval(function () { if (!lraf && gl) kick(); }, 1200);   /* picks up scenes that settle at rest */
    }
    var rail = cs.querySelector('.cs-rail');
    if (rail && 'IntersectionObserver' in window) {
      var links = {};
      rail.querySelectorAll('a').forEach(function (a) { links[a.getAttribute('href').slice(1)] = a; });
      var rio = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) for (var k in links) links[k].classList.toggle('on', k === e.target.id); });
      }, { rootMargin: '-45% 0px -50% 0px' });
      cs.querySelectorAll('.cs-part').forEach(function (p) { rio.observe(p); });
      var ends = { hero: true, next: false };
      var eio = new IntersectionObserver(function (es) {
        es.forEach(function (e) { ends[e.target.classList.contains('cs-hero') ? 'hero' : 'next'] = e.isIntersecting; });
        rail.classList.toggle('off', ends.hero || ends.next);
      });
      ['.cs-hero', '.cs-next'].forEach(function (q) { var el = cs.querySelector(q); if (el) eio.observe(el); });
      rail.classList.add('off');
    }
  }
})();
