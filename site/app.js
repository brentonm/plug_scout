(function () {
  var params = new URLSearchParams(location.search);
  var candidates = params.get('data') ? [params.get('data')] : ['data/campgrounds.json', '../data/campgrounds.json'];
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
    var p = PlugFilter.plugFor(best);
    var plug = p ? ' / ' + esc(p) + ' (inferred)' : '';
    return best + ' A (known)' + plug;
  }

  function nearestCharger(c) {
    var m = (c.chargers || []).map(function (x) { return x.miles; }).filter(function (x) { return x != null; });
    return m.length ? Math.min.apply(null, m).toFixed(1) + ' mi to a public charger' : '';
  }

  function mapsLink(c) {
    if (c.lat == null || c.lng == null) return '';
    return ' <a class="maps" href="https://www.google.com/maps/search/?api=1&query=' +
      encodeURIComponent(c.lat + ',' + c.lng) + '" target="_blank" rel="noopener">Open in maps</a>';
  }

  function row(c) {
    var typeNote = c.types === 'unknown' ? 'site types unknown' : c.electric_sites + ' electric sites';
    var bits = [typeNote, ampsText(c), nearestCharger(c)].filter(Boolean).map(esc).join(' &middot; ');
    var amps = PlugFilter.bestAmps(c);
    var badge = '<span class="badge ' + (amps >= 50 ? 'b50' : amps >= 30 ? 'b30' : 'b0') + '" aria-hidden="true">' +
      (amps ? amps + 'A' : '?') + '</span>';
    return '<li class="row" data-id="' + esc(c.id) + '">' + badge + '<span class="name">' + esc(c.name) + '</span>' +
      '<span class="meta">' + bits + '</span>' +
      '<a class="book" href="https://www.recreation.gov/camping/campgrounds/' + encodeURIComponent(c.id) +
      '" target="_blank" rel="noopener">View on Recreation.gov</a>' + mapsLink(c) + '</li>';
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

  function load(i) {
    return fetch(candidates[i]).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).catch(function (e) {
      if (i + 1 < candidates.length) return load(i + 1);
      throw e;
    });
  }

  load(0).then(function (d) {
    all = Array.isArray(d) ? d : (d.campgrounds || []);
    render();
    var s = document.getElementById('status');
    s.textContent = d.generated ? 'Data from ' + d.generated : 'Campground data snapshot';
    s.setAttribute('data-ready', '1');
  }).catch(function () {
    var s = document.getElementById('status');
    s.textContent = 'Could not load campground data.';
    s.setAttribute('data-ready', '1');
  });
})();
