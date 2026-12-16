(function () {
  var form = document.getElementById('order-form');
  var result = document.getElementById('order-result');
  var list = document.getElementById('orders-list');
  var refresh = document.getElementById('orders-refresh');

  async function loadOrders() {
    if (!list) return;
    try {
      var res = await fetch('/api/orders');
      var body = await res.json();
      list.textContent = JSON.stringify(body, null, 2);
    } catch (err) {
      list.textContent = '读取订单失败: ' + err;
    }
  }

  if (form) {
    form.addEventListener('submit', async function (event) {
      event.preventDefault();
      var orderId = document.getElementById('order-id').value.trim();
      var amountText = document.getElementById('order-amount').value.trim();
      var amount = /^-?\d+$/.test(amountText) ? Number(amountText) : amountText;
      var outcome = await window.CheckoutCrypto.submitOrder(orderId, amount);
      result.textContent = JSON.stringify(outcome, null, 2);
      await loadOrders();
    });
  }
  if (refresh) refresh.addEventListener('click', loadOrders);
  loadOrders();
})();
