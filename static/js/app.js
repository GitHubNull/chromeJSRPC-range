(function () {
  window.AppCrypto = {
    prefix: 'enc:',
    encrypt(data, key) {
      return this.prefix + window.RangeCryptoCore.encode(data, key);
    },
    async encodeAsync(data) {
      await new Promise(function (resolve) {
        setTimeout(resolve, 5);
      });
      return 'async:' + btoa(unescape(encodeURIComponent(String(data))));
    },
    checkedDiv(x) {
      if (x === 0) throw new Error('zero not allowed');
      return 100 / x;
    },
    rejectAsync() {
      return Promise.reject(new Error('async-boom'));
    },
    delay(ms, value) {
      return new Promise(function (resolve) {
        setTimeout(
          function () {
            resolve(value === undefined ? 'slept' : value);
          },
          Number(ms) || 0
        );
      });
    }
  };

  window.RangeValues = {
    serialize(kind) {
      if (kind === 'undefined') return undefined;
      if (kind === 'func') return function () {};
      if (kind === 'symbol') return Symbol('range');
      if (kind === 'bigint') return 9007199254740993n;
      if (kind === 'mixed') {
        return {
          ok: true,
          big: 12345678901234567890n,
          date: new Date('2026-01-02T03:04:05.000Z'),
          nan: NaN,
          inf: Infinity
        };
      }
      if (kind === 'circular') {
        var node = { name: 'loop' };
        node.self = node;
        return node;
      }
      if (kind === 'unicode') return '中文-😀-range';
      return null;
    }
  };

  async function postJson(url, payload) {
    var res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    var body = await res.json();
    return Object.assign({ status: res.status }, body);
  }

  window.AppAuth = {
    async login(username, password) {
      var cipher = window.RangeCryptoCore.encode(password, username);
      return postJson('/api/login', { username: username, cipher: cipher });
    },
    async me() {
      var res = await fetch('/api/me');
      var body = await res.json();
      return Object.assign({ status: res.status }, body);
    },
    async logout() {
      return postJson('/api/logout', {});
    }
  };
})();
