(function () {
  var where = document.getElementById('child-where');
  var childOnly = document.getElementById('child-only');
  if (where) where.textContent = window.RangeFrame.where();
  if (childOnly) childOnly.textContent = window.RangeFrame.childOnly();
})();
