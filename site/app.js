(function () {
  var params = new URLSearchParams(location.search);
  var dataUrl = params.get('data') || '../data/campgrounds.json';
  var map = L.map('map').setView([37.5, -119.5], 6);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18, attribution: '&copy; OpenStreetMap contributors' }).addTo(map);
  var markers = L.layerGroup().addTo(map);
  var all = [];

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function ampsText(c) {
    var best = PlugFilter.bestAmps(c);
    if (best == null) return c.electric_sites > 0 ? 'amps unknown' : '';
    var site = c.sites.filter(function (s) { return s.amps === best; })[0];
    var plug = site && site.plug ? ' / ' + esc(site.plug) + ' (' + esc(site.plug_status) + ')' : '';
    return best + ' A (known)' + plug;
  }

  function nearestCharger(c) {
    var m = (c.chargers || []).map(function (x) { return x.miles; }).filter(function (x) { return x != null; });
    return m.length ? Math.min.apply(null, m).toFixed(1) + ' mi to a public charger' : '';
  }

  function row(c) {
    var typeNote = c.types === 'unknown' ? 'site types unknown' : c.electric_sites + ' electric sites';
    var bits = [typeNote, ampsText(c), nearestCharger(c)].filter(Boolean).map(esc).join(' &middot; ');
    return '<li class="row" data-id="' + esc(c.id) + '"><span class="name">' + esc(c.name) + '</span>' +
      '<span class="meta">' + bits + '</span>' +
      '<a class="book" href="https://www.recreation.gov/camping/campgrounds/' + encodeURIComponent(c.id) +
      '" target="_blank" rel="noopener">View on Recreation.gov</a></li>';
  }

  function render() {
    var opts = { electricOnly: document.getElementById('electricOnly').checked,
                 minAmps: parseInt(document.getElementById('minAmps').value, 10) };
    var shown = PlugFilter.applyFilters(all, opts);
    document.getElementById('list').innerHTML = shown.map(row).join('');
    document.getElementById('empty').hidden = shown.length > 0;
    markers.clearLayers();
    var n = 0;
    shown.forEach(function (c) {
      if (c.lat != null && c.lng != null) {
        L.marker([c.lat, c.lng]).bindPopup(esc(c.name)).addTo(markers);
        n++;
      }
    });
    document.getElementById('map').setAttribute('data-markers', String(n));
  }

  document.getElementById('electricOnly').addEventListener('change', render);
  document.getElementById('minAmps').addEventListener('change', render);

  fetch(dataUrl).then(function (r) { return r.json(); }).then(function (d) {
    all = d.campgrounds || [];
    render();
    var s = document.getElementById('status');
    s.textContent = 'Data from ' + (d.generated || 'unknown date');
    s.setAttribute('data-ready', '1');
  }).catch(function () {
    var s = document.getElementById('status');
    s.textContent = 'Could not load campground data.';
    s.setAttribute('data-ready', '1');
  });
})();
