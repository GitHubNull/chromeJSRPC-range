(function () {
  var box = document.getElementById('server-status');
  if (!box) return;
  fetch('/api/health')
    .then(function (res) {
      return res.json();
    })
    .then(function (body) {
      box.textContent = JSON.stringify(body);
    })
    .catch(function (err) {
      box.textContent = '后端不可用: ' + err;
    });
})();
