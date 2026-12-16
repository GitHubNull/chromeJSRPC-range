(function () {
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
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

  document.querySelectorAll('.lab-content pre').forEach(function (pre) {
    if (pre.parentElement && pre.parentElement.classList.contains('code-wrap')) return;
    var wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy-btn';
    btn.textContent = '复制';
    btn.addEventListener('click', function () {
      copyText(pre.textContent).then(
        function () {
          btn.textContent = '已复制';
          window.setTimeout(function () {
            btn.textContent = '复制';
          }, 1200);
        },
        function () {
          btn.textContent = '复制失败';
          window.setTimeout(function () {
            btn.textContent = '复制';
          }, 1200);
        }
      );
    });
    wrap.appendChild(btn);
  });
})();
