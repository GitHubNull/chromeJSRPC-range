(function () {
  window.StrictCrypto = {
    evalBlocked: false,
    tag(data) {
      return 'strict:' + window.RangeCryptoCore.encode(data, 'tag');
    }
  };

  try {
    new Function('return 1')();
  } catch (err) {
    window.StrictCrypto.evalBlocked = true;
  }

  var blocked = document.getElementById('eval-blocked');
  if (blocked) blocked.textContent = String(window.StrictCrypto.evalBlocked);

  var button = document.getElementById('strict-tag-button');
  var result = document.getElementById('strict-result');
  if (button && result) {
    button.addEventListener('click', function () {
      result.textContent = window.StrictCrypto.tag('csp-ok');
    });
  }
})();
