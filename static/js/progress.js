(function () {
  var STORAGE_KEY = 'jsrpc-range-progress-v1';
  var totalLevels = parseInt(document.body.getAttribute('data-total-levels') || '0', 10) || 15;

  function load() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      var parsed = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(parsed)) return new Set();
      return new Set(
        parsed.filter(function (n) {
          return typeof n === 'number';
        })
      );
    } catch (err) {
      return new Set();
    }
  }

  function save(done) {
    try {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(
          Array.from(done).sort(function (a, b) {
            return a - b;
          })
        )
      );
    } catch (err) {
      /* localStorage 不可用时仅保留本次页面会话内的进度 */
    }
  }

  var done = load();

  function render() {
    var count = done.size;
    document.querySelectorAll('[data-progress-summary]').forEach(function (el) {
      el.textContent = '已完成 ' + count + ' / ' + totalLevels;
    });
    var pct = totalLevels > 0 ? Math.round((count / totalLevels) * 100) : 0;
    document.querySelectorAll('[data-progress-bar]').forEach(function (el) {
      el.style.width = pct + '%';
    });
    document.querySelectorAll('.level-card[data-level]').forEach(function (card) {
      var number = parseInt(card.getAttribute('data-level'), 10);
      card.classList.toggle('is-done', done.has(number));
    });
    document.querySelectorAll('[data-chapter]').forEach(function (chapter) {
      var cards = chapter.querySelectorAll('.level-card[data-level]');
      var chapterDone = 0;
      cards.forEach(function (card) {
        if (done.has(parseInt(card.getAttribute('data-level'), 10))) chapterDone += 1;
      });
      var badge = chapter.querySelector('[data-chapter-progress]');
      if (badge) badge.textContent = chapterDone + ' / ' + cards.length;
      chapter.classList.toggle('is-done', cards.length > 0 && chapterDone === cards.length);
    });
    document.querySelectorAll('[data-lab-toggle]').forEach(function (btn) {
      var number = parseInt(btn.getAttribute('data-lab-toggle'), 10);
      var isDone = done.has(number);
      btn.classList.toggle('is-done', isDone);
      btn.textContent = isDone ? '已通关 · 点击取消' : '标记本关已完成';
    });
  }

  document.addEventListener('click', function (event) {
    var toggle = event.target.closest('[data-lab-toggle]');
    if (toggle) {
      var number = parseInt(toggle.getAttribute('data-lab-toggle'), 10);
      if (done.has(number)) done.delete(number);
      else done.add(number);
      save(done);
      render();
      return;
    }
    var reset = event.target.closest('[data-progress-reset]');
    if (reset) {
      done.clear();
      save(done);
      render();
      reset.textContent = '已重置';
      window.setTimeout(function () {
        reset.textContent = '重置进度';
      }, 1200);
    }
  });

  window.addEventListener('storage', function (event) {
    if (event.key === STORAGE_KEY) {
      done = load();
      render();
    }
  });

  render();
})();
