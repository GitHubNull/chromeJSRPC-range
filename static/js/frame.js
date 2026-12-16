(function () {
  window.RangeFrame = {
    where() {
      return 'top';
    }
  };

  var label = document.getElementById('frame-where');
  if (label) label.textContent = window.RangeFrame.where();
})();
