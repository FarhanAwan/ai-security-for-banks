/* Security track (same script as the guides): flow stepper, progress on the index page, theme filter on the decisions page.
   Copy buttons and the saved checklist come from course/assets/course.js.
   Without JavaScript every flow step and every decision is simply visible. No optional chaining (old browsers). */
(function () {
  function all(root, s) { return Array.prototype.slice.call(root.querySelectorAll(s)); }

  all(document, '.flowbox').forEach(function (box) {
    var steps = all(box, '.fsteps li'), msgs = all(box, '.msg'), n = steps.length, at = 1, showAll = false;
    var bar = box.querySelector('.stepper'), where = box.querySelector('.where'), scroll = box.querySelector('.svg-scroll');
    var back = box.querySelector('[data-go="-1"]'), next = box.querySelector('[data-go="1"]'), allBtn = box.querySelector('[data-all]');
    if (!n) return;
    box.classList.add('live');
    bar.hidden = false;
    function draw(move) {
      steps.forEach(function (li, i) { li.hidden = !showAll && i + 1 !== at; });
      msgs.forEach(function (g) { g.classList.toggle('on', !showAll && +g.getAttribute('data-i') === at); });
      where.textContent = showAll ? 'All ' + n : at + ' of ' + n;
      back.disabled = showAll || at === 1;
      next.disabled = showAll || at === n;
      allBtn.textContent = showAll ? 'One by one' : 'Show all';
      if (!move || showAll || !msgs[at - 1]) return;
      /* on a phone, bring the active arrow into view inside its own scroll box */
      var m = msgs[at - 1].getBoundingClientRect(), s = scroll.getBoundingClientRect();
      if (m.left < s.left || m.right > s.right) scroll.scrollLeft += (m.left + m.right) / 2 - (s.left + s.right) / 2;
    }
    back.addEventListener('click', function () { if (at > 1) { at--; draw(true); } });
    next.addEventListener('click', function () { if (at < n) { at++; draw(true); } });
    allBtn.addEventListener('click', function () { showAll = !showAll; draw(false); });
    msgs.forEach(function (g) { g.addEventListener('click', function () { showAll = false; at = +g.getAttribute('data-i'); draw(true); }); });
    draw(false);
  });

  all(document, '.pr[data-key]').forEach(function (el) {
    if (!el.textContent) return;
    var p = {};
    try { p = JSON.parse(localStorage.getItem(el.getAttribute('data-key'))) || {}; } catch (e) {}
    var k = Object.keys(p).filter(function (x) { return p[x]; }).length;
    el.textContent = k + '/4';
    if (k >= 4) el.classList.add('full');
  });

  var themes = document.getElementById('themes');
  if (themes) themes.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    var f = b.getAttribute('data-f');
    all(themes, 'button').forEach(function (x) { x.classList.toggle('on', x === b); });
    all(document, '#all .dec').forEach(function (d) { d.hidden = !!f && d.getAttribute('data-theme') !== f; });
  });
})();
