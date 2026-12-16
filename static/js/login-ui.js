(function () {
  var form = document.getElementById('login-form');
  var result = document.getElementById('login-result');
  var meButton = document.getElementById('me-button');
  if (form) {
    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      var username = document.getElementById('login-username').value;
      var password = document.getElementById('login-password').value;
      var outcome = await window.AppAuth.login(username, password);
      result.textContent = JSON.stringify(outcome, null, 2);
    });
  }
  if (meButton) {
    meButton.addEventListener('click', async function () {
      var outcome = await window.AppAuth.me();
      result.textContent = JSON.stringify(outcome, null, 2);
    });
  }
})();
