(function () {
  window.CheckoutCrypto = {
    sign(orderId, amount) {
      return 'sig:' + window.RangeCryptoCore.encode(String(orderId) + ':' + String(amount), 'order');
    },
    async submitOrder(orderId, amount) {
      var payload = {
        orderId: orderId,
        amount: amount,
        signature: this.sign(orderId, amount)
      };
      var res = await fetch('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var body = await res.json();
      return Object.assign({ status: res.status }, body);
    }
  };
})();
