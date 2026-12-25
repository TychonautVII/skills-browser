// Search and tag filter for the skills catalog page.
// Plain JavaScript with no dependencies, shared by the Starlight and Zensical sites.
// The page provides the markup: [data-skill-catalog] holding an <input type="search">,
// tag buttons with data-tag, a [data-count] element, and items with data-tags and data-text.
(function () {
  function init() {
    var root = document.querySelector('[data-skill-catalog]');
    if (!root || root.dataset.ready) return;
    root.dataset.ready = 'true';

    var input = root.querySelector('input[type="search"]');
    var buttons = Array.prototype.slice.call(root.querySelectorAll('button[data-tag]'));
    var items = Array.prototype.slice.call(root.querySelectorAll('[data-tags]'));
    var count = root.querySelector('[data-count]');
    var clear = root.querySelector('[data-clear]');
    var selected = new Set();

    // Restore filters from the address, so a filtered view can be shared as a link.
    var params = new URLSearchParams(location.search);
    if (params.get('q')) input.value = params.get('q');
    params.getAll('tag').forEach(function (t) { selected.add(t); });

    function apply() {
      var words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
      var shown = 0;
      items.forEach(function (item) {
        var tags = item.dataset.tags.split(' ');
        var text = item.dataset.text;
        var ok = words.every(function (w) { return text.indexOf(w) !== -1; }) &&
          Array.from(selected).every(function (t) { return tags.indexOf(t) !== -1; });
        item.hidden = !ok;
        if (ok) shown++;
      });
      buttons.forEach(function (b) {
        b.setAttribute('aria-pressed', selected.has(b.dataset.tag) ? 'true' : 'false');
      });
      if (count) count.textContent = shown + ' of ' + items.length + ' skills';
      if (clear) clear.hidden = !input.value && selected.size === 0;

      var next = new URLSearchParams();
      if (input.value) next.set('q', input.value);
      selected.forEach(function (t) { next.append('tag', t); });
      var qs = next.toString();
      history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
    }

    input.addEventListener('input', apply);
    buttons.forEach(function (b) {
      b.addEventListener('click', function () {
        var t = b.dataset.tag;
        if (selected.has(t)) selected.delete(t); else selected.add(t);
        apply();
      });
    });
    if (clear) clear.addEventListener('click', function () {
      input.value = '';
      selected.clear();
      apply();
      input.focus();
    });
    apply();
  }

  // Zensical's instant navigation swaps pages without a reload and announces it on document$.
  if (window.document$ && typeof window.document$.subscribe === 'function') {
    window.document$.subscribe(init);
  } else if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
