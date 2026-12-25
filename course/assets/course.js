/* AI Agents Course: shared page engine.
   Each day page sets window.DAY before loading this file:
   window.DAY = {
     id: 'day02',                       // storage prefix, unique per page
     parts: { key: {name, color, bg, what, bank, ch, pg} },   // optional: clickable diagram
     partsOrder: ['key', ...], partsDefault: 'key',
     cards: [['question', 'answer'], ...],                    // flashcards
     quiz: [{q, o: [..4 options..], a: indexOfRight, w: 'why'}]
   };
   Markup hooks (all optional): [data-reveal], .diagram-box svg .node[data-k] + #chips + #info,
   [data-copy], [data-save] checklists (#progress + #progCount), #timer/#tStart/#tReset,
   #checks + #ckMsg, #fcStats/#fcArea/#fcReset, #quiz.
   Written without optional chaining so older browsers parse it. */
(function () {
  var D = window.DAY || {};
  var ID = D.id || 'day';
  function $(s) { return document.querySelector(s); }
  function $$(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }
  function load(key, fallback) { try { var v = JSON.parse(localStorage.getItem(key)); return v || fallback; } catch (e) { return fallback; } }
  function save(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }

  /* reveal buttons: <button data-reveal="answerId"> */
  $$('[data-reveal]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var el = document.getElementById(btn.getAttribute('data-reveal'));
      if (el) el.hidden = false;
      btn.hidden = true;
    });
  });

  /* clickable diagram */
  if (D.parts && $('#info')) {
    var order = D.partsOrder || Object.keys(D.parts);
    var chips = $('#chips');
    function pick(k) {
      var p = D.parts[k]; if (!p) return;
      $$('svg .node').forEach(function (n) { n.classList.toggle('on', n.getAttribute('data-k') === k); });
      if (chips) $$('#chips .chip').forEach(function (c) { var on = c.getAttribute('data-k') === k; c.classList.toggle('on', on); c.setAttribute('aria-selected', on); });
      var info = $('#info');
      info.style.borderColor = p.color; info.style.background = p.bg;
      info.innerHTML = '<h3><span class="dot" style="background:' + p.color + '"></span>' + p.name + '</h3>' +
        '<p>' + p.what + '</p>' +
        (p.bank ? '<p><b>Bank misaal:</b> ' + p.bank + '</p>' : '') +
        ((p.ch || p.pg) ? '<p class="muted" style="font-size:.9rem">' + (p.ch ? 'Gehrai se: <b>' + p.ch + '</b>' : '') + (p.pg ? ' · <span class="pageref">' + p.pg + '</span>' : '') + '</p>' : '');
    }
    if (chips) order.forEach(function (k) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'chip'; b.textContent = D.parts[k].name; b.setAttribute('data-k', k); b.setAttribute('role', 'tab');
      b.addEventListener('click', function () { pick(k); });
      chips.appendChild(b);
    });
    $$('svg .node').forEach(function (n) {
      n.addEventListener('click', function () { pick(n.getAttribute('data-k')); });
      n.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(n.getAttribute('data-k')); } });
    });
    pick(D.partsDefault || order[0]);
  }

  /* copy buttons: <button data-copy="elementId"> */
  $$('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var el = document.getElementById(btn.getAttribute('data-copy'));
      if (!el) return;
      function sel() { var r = document.createRange(); r.selectNodeContents(el); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); btn.textContent = 'Ctrl+C dabao'; }
      function done() { btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = 'Copy'; }, 1500); }
      try { navigator.clipboard.writeText(el.innerText).then(done, sel); } catch (e) { sel(); }
    });
  });

  /* saved checklists: <div data-save="key"> with checkboxes that have ids */
  $$('[data-save]').forEach(function (group) {
    var key = group.getAttribute('data-save');
    var saved = load(key, {});
    var boxes = group.querySelectorAll('input[type=checkbox]');
    function count() { if (group.id === 'progress' && $('#progCount')) $('#progCount').textContent = group.querySelectorAll('input:checked').length + '/' + boxes.length; }
    Array.prototype.forEach.call(boxes, function (cb) {
      cb.checked = !!saved[cb.id];
      cb.addEventListener('change', function () { saved[cb.id] = cb.checked; save(key, saved); count(); });
    });
    count();
  });

  /* blurting timer + checklist */
  if ($('#timer')) {
    var left = 120, iv = null;
    function fmt(s) { return Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2); }
    $('#tStart').addEventListener('click', function () {
      if (iv) { clearInterval(iv); iv = null; $('#tStart').textContent = 'Start'; return; }
      $('#tStart').textContent = 'Pause';
      iv = setInterval(function () {
        left--; $('#timer').textContent = fmt(left);
        if (left <= 0) { clearInterval(iv); iv = null; $('#tStart').textContent = 'Start'; $('#timer').textContent = 'Khatam'; }
      }, 1000);
    });
    $('#tReset').addEventListener('click', function () { clearInterval(iv); iv = null; left = 120; $('#timer').textContent = '2:00'; $('#tStart').textContent = 'Start'; });
  }
  if ($('#checks') && $('#ckMsg')) {
    $('#checks').addEventListener('change', function () {
      var total = $$('#checks input').length, n = $$('#checks input:checked').length;
      $('#ckMsg').textContent = n === total ? 'Zabardast! ' + n + '/' + total + ' cover. Concept pakka ho gaya.' : n + '/' + total + ' cover hue. Jo miss hue, sirf woh hissa upar dobara dekh lo.';
    });
  }

  /* flashcards with spaced repetition (1, 3, 7, 21, 60 days) */
  if (D.cards && $('#fcArea')) {
    var CARDS = D.cards, KEY = 'aiagents-' + ID + '-srs-v1', GAPS = [1, 3, 7, 21, 60];
    function today() { var d = new Date(); d.setHours(0, 0, 0, 0); return d; }
    function iso(d) { return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
    function addDays(n) { var d = today(); d.setDate(d.getDate() + n); return iso(d); }
    var state = load(KEY, {}), queue = [], cur = null;
    function buildQueue() { var t = iso(today()); queue = CARDS.map(function (c, i) { return i; }).filter(function (i) { return !state[i] || state[i].due <= t; }); }
    function nextDue() { var ds = Object.keys(state).map(function (k) { return state[k].due; }).filter(Boolean).sort(); return ds[0]; }
    function drawStats() {
      var learned = Object.keys(state).filter(function (k) { return state[k].box >= 1; }).length;
      $('#fcStats').innerHTML = '<span>Aaj baqi: <b>' + queue.length + '</b></span><span>Yaad ho chuke: <b>' + learned + '/' + CARDS.length + '</b></span>';
    }
    function drawCard() {
      drawStats();
      var area = $('#fcArea');
      if (!queue.length) {
        var nd = nextDue();
        area.innerHTML = '<div class="done-box"><h3>Aaj ke cards mukammal</h3><p>Ab yeh cards apne waqt par wapas aayenge. ' + (nd ? 'Agla review: <b>' + nd + '</b>.' : '') + ' Isi page ko us din dobara kholna.</p></div>';
        return;
      }
      cur = queue[0];
      var c = CARDS[cur], box = state[cur] ? state[cur].box : 0, flipped = false;
      area.innerHTML = '<button type="button" class="card" id="card" aria-label="Card palatne ke liye click karo"><span class="side">Sawal · click kar ke palto</span><span class="front">' + c[0] + '</span></button>' +
        '<div class="grade" id="grade" hidden>' +
        '<button type="button" class="g0" data-g="0">Bhool gaya<small>abhi dobara</small></button>' +
        '<button type="button" class="g1" data-g="1">Mushkil se<small>kal dobara</small></button>' +
        '<button type="button" class="g2" data-g="2">Yaad tha<small>' + GAPS[Math.min(GAPS.length - 1, box)] + ' din baad</small></button></div>';
      $('#card').addEventListener('click', function () {
        flipped = !flipped;
        var el = $('#card');
        el.classList.toggle('flipped', flipped);
        el.innerHTML = flipped
          ? '<span class="side">Jawab</span><span class="front" style="font-size:1.05rem">' + c[0] + '</span><span class="back">' + c[1] + '</span>'
          : '<span class="side">Sawal · click kar ke palto</span><span class="front">' + c[0] + '</span>';
        $('#grade').hidden = !flipped;
      });
      $('#grade').addEventListener('click', function (e) {
        var b = e.target.closest('button[data-g]'); if (b) grade(+b.getAttribute('data-g'));
      });
    }
    function grade(g) {
      var s = state[cur] || { box: 0 };
      queue.shift();
      if (g === 0) { s.box = 0; s.due = iso(today()); queue.push(cur); }
      else if (g === 1) { s.due = addDays(1); }
      else { s.due = addDays(GAPS[Math.min(GAPS.length - 1, s.box)]); s.box = Math.min(GAPS.length, s.box + 1); }
      state[cur] = s; save(KEY, state); drawCard();
    }
    if ($('#fcReset')) $('#fcReset').addEventListener('click', function () { state = {}; save(KEY, state); buildQueue(); drawCard(); });
    buildQueue(); drawCard();
  }

  /* quiz */
  if (D.quiz && $('#quiz')) {
    var QUIZ = D.quiz, score = 0, answered = 0, qz = $('#quiz');
    QUIZ.forEach(function (item, qi) {
      var box = document.createElement('div'); box.className = 'qz';
      box.innerHTML = '<p class="qtext">' + (qi + 1) + '. ' + item.q + '</p><div class="opts"></div><div class="why" hidden></div>';
      var opts = box.querySelector('.opts');
      item.o.forEach(function (txt, oi) {
        var b = document.createElement('button'); b.type = 'button'; b.className = 'opt'; b.textContent = txt;
        b.addEventListener('click', function () {
          Array.prototype.forEach.call(opts.querySelectorAll('.opt'), function (x, xi) { x.disabled = true; if (xi === item.a) x.classList.add('right'); });
          if (oi !== item.a) b.classList.add('wrong'); else score++;
          answered++;
          var why = box.querySelector('.why'); why.hidden = false;
          why.innerHTML = (oi === item.a ? '<b>Sahi!</b> ' : '<b>Ghalat.</b> ') + item.w;
          if (answered === QUIZ.length) $('#score').textContent = 'Score: ' + score + '/' + QUIZ.length + (score >= QUIZ.length - 1 ? '. Pakka!' : '. Ghalat walon ka section dobara dekh lo.');
        });
        opts.appendChild(b);
      });
      qz.appendChild(box);
    });
    var sc = document.createElement('p'); sc.className = 'score'; sc.id = 'score'; sc.textContent = 'Score: sawal hal karo'; qz.appendChild(sc);
  }
})();
