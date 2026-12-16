(function () {
  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      try {
        var area = document.createElement('textarea');
        area.value = text;
        area.setAttribute('readonly', '');
        area.style.position = 'fixed';
        area.style.opacity = '0';
        document.body.appendChild(area);
        area.select();
        var ok = document.execCommand('copy');
        document.body.removeChild(area);
        if (ok) resolve();
        else reject(new Error('copy failed'));
      } catch (err) {
        reject(err);
      }
    });
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(function () {
        return legacyCopy(text);
      });
    }
    return legacyCopy(text);
  }

  function enhancePre(pre) {
    if (pre.getAttribute('data-enhanced') === '1') return;
    pre.setAttribute('data-enhanced', '1');
    var raw = pre.textContent.replace(/\n+$/, '');
    if (!raw.trim()) return;

    var code = window.RangeCode;
    var lang = code.normalizeLang(pre.getAttribute('data-lang') || code.detectLang(raw));
    var label = pre.getAttribute('data-label') || code.label(lang);
    var lines = raw.split('\n');

    var block = document.createElement('div');
    block.className = 'code-block';
    block.setAttribute('data-lang', lang);

    var head = document.createElement('div');
    head.className = 'code-head';

    var langEl = document.createElement('span');
    langEl.className = 'code-lang';
    langEl.textContent = label;

    var countEl = document.createElement('span');
    countEl.className = 'code-count';
    countEl.textContent = lines.length + ' 行';

    var copyBtn = document.createElement('button');
    copyBtn.type = 'button';
    copyBtn.className = 'copy-btn';
    copyBtn.textContent = '复制代码';

    head.appendChild(langEl);
    head.appendChild(countEl);
    head.appendChild(copyBtn);

    var scroll = document.createElement('div');
    scroll.className = 'code-scroll';

    var inner = document.createElement('div');
    inner.className = 'code-inner';

    var gutter = document.createElement('div');
    gutter.className = 'code-gutter';
    gutter.setAttribute('aria-hidden', 'true');
    for (var i = 1; i <= lines.length; i += 1) {
      var no = document.createElement('span');
      no.className = 'line-no';
      no.textContent = String(i);
      gutter.appendChild(no);
    }

    var preEl = document.createElement('pre');
    preEl.className = 'code-pre';
    var codeEl = document.createElement('code');
    codeEl.className = 'hl hl-' + lang;
    codeEl.innerHTML = code.highlight(raw, lang);
    preEl.appendChild(codeEl);

    inner.appendChild(gutter);
    inner.appendChild(preEl);
    scroll.appendChild(inner);
    block.appendChild(head);
    block.appendChild(scroll);

    copyBtn.addEventListener('click', function () {
      copyText(raw).then(
        function () {
          copyBtn.textContent = '已复制 ✓';
          copyBtn.classList.add('is-copied');
          window.setTimeout(function () {
            copyBtn.textContent = '复制代码';
            copyBtn.classList.remove('is-copied');
          }, 1500);
        },
        function () {
          copyBtn.textContent = '复制失败';
          window.setTimeout(function () {
            copyBtn.textContent = '复制代码';
          }, 1500);
        }
      );
    });

    pre.parentNode.replaceChild(block, pre);
  }

  function enhanceAll() {
    document.querySelectorAll('.lab-content pre').forEach(enhancePre);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', enhanceAll);
  } else {
    enhanceAll();
  }
})();
