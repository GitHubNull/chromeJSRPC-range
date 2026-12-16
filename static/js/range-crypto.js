(function () {
  function encode(data, key) {
    var text = encodeURIComponent(String(data)) + '|' + encodeURIComponent(String(key));
    var bytes = '';
    for (var i = 0; i < text.length; i += 1) {
      bytes += String.fromCharCode(text.charCodeAt(i) ^ 0x5a);
    }
    return btoa(bytes);
  }

  window.RangeCryptoCore = {
    encode: encode
  };
})();
