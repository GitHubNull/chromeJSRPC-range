(function () {
  var RSA_N_HEX = 'b4ed05eb53a4ff917207d1a441a6eb1bf9ebe7fd6f737d0a33b6131a0b3eaf6939bba2928345b613219d4db6a1268737e8c2e5951b713b2c406288f1faf9c7dad5b8a8791c9d8001448a636c52f72d68183556c0809496215848fb1ee5c24ddb2c1993492b96bd08638d4ace9c78cd6344e1a490dfcbd33fc5c6abc81fe51689e81ac811403994a14c900dc4c8d2c26cc38f15b3db5e387821775f767df3909e7eeb35932f75dc59d8efe1036d94b1bfb9af2f608ecd6cb82f3218ad5e1bf3ac34025f0d10fadbd80291709155ec3f62907c38aa3d96df1209a4bd4e432fcfb197f926e984832ecae6ce099533f8d6bc1baee27f51da32b8140315a2a17e31c7';
  var RSA_E = 65537n;
  var RSA_N = BigInt('0x' + RSA_N_HEX);
  var KEY_BYTES = 256;

  function modPow(base, exp, mod) {
    var result = 1n;
    base %= mod;
    while (exp > 0n) {
      if (exp & 1n) result = (result * base) % mod;
      base = (base * base) % mod;
      exp >>= 1n;
    }
    return result;
  }

  function bytesToBigInt(bytes) {
    var hex = '';
    for (var i = 0; i < bytes.length; i += 1) {
      hex += bytes[i].toString(16).padStart(2, '0');
    }
    return BigInt('0x' + (hex || '0'));
  }

  function pkcs1Pad(messageBytes) {
    var psLength = KEY_BYTES - messageBytes.length - 3;
    if (psLength < 8) throw new Error('message too long for RSA');
    var block = new Uint8Array(KEY_BYTES);
    block[0] = 0x00;
    block[1] = 0x02;
    var filled = 0;
    while (filled < psLength) {
      var chunk = new Uint8Array(psLength - filled);
      crypto.getRandomValues(chunk);
      for (var i = 0; i < chunk.length && filled < psLength; i += 1) {
        if (chunk[i] !== 0) block[2 + filled++] = chunk[i];
      }
    }
    block[2 + psLength] = 0x00;
    block.set(messageBytes, 3 + psLength);
    return block;
  }

  function rsaPassword(plaintext) {
    var message = new TextEncoder().encode(String(plaintext));
    var cipher = modPow(bytesToBigInt(pkcs1Pad(message)), RSA_E, RSA_N);
    return cipher.toString(16).padStart(KEY_BYTES * 2, '0');
  }

  function createVaultComponent() {
    return {
      state: { keepLogin: true },
      usernameNode: document.getElementById('vault-username'),
      passwordNode: document.getElementById('vault-password'),
      rsaPassword: rsaPassword,
      getLoginId: function () {
        return this.usernameNode ? this.usernameNode.value : '';
      },
      getLoginData: function () {
        var e = this.rsaPassword(this.passwordNode ? this.passwordNode.value : '');
        var t = this.state.keepLogin;
        return {
          loginId: this.getLoginId(),
          password2: e,
          keepLogin: t
        };
      },
      postVault: async function (loginId, cipher) {
        var res = await fetch('/api/vault/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username: loginId, cipher: cipher })
        });
        var body = await res.json();
        return Object.assign({ status: res.status }, body);
      },
      submitLogin: async function () {
        var data = this.getLoginData();
        var outcome = await this.postVault(data.loginId, data.password2);
        var box = document.getElementById('vault-result');
        if (box) box.textContent = JSON.stringify(outcome, null, 2);
        return outcome;
      }
    };
  }

  var vaultApp = document.getElementById('vault-app');
  var component = createVaultComponent();
  if (vaultApp) vaultApp.__component = component;

  var form = document.getElementById('vault-login-form');
  if (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      component.submitLogin();
    });
  }
})();
