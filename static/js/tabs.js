(function () {
  var slot = new URLSearchParams(location.search).get('slot') || 'unknown';
  slot = slot.replace(/[^A-Za-z0-9_-]/g, '').slice(0, 32) || 'unknown';

  window.RangeTabs = {
    identify() {
      return 'tab:' + slot;
    }
  };

  var label = document.getElementById('tab-location');
  if (label) label.textContent = location.pathname + location.search + ' → ' + window.RangeTabs.identify();
})();
