(function () {
  var params = new URLSearchParams(location.search);
  var candidates = params.get('data') ? [params.get('data')] : ['data/campgrounds.json', '../data/campgrounds.json'];
  var map = L.map('map', { zoomControl: true }).setView([37.5, -119.5], 6);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18, attribution: '&copy; OpenStreetMap contributors' }).addTo(map);
  var markers = L.layerGroup().addTo(map);
  var markerById = {};
  var all = [];

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function tier(amps) { return amps >= 50 ? 'b50' : amps >= 30 ? 'b30' : 'b0'; }

  function chips(c) {
    var out = [];
    out.push(c.types === 'unknown' ? '<span class="chip muted">site types unknown</span>'
      : '<span class="chip">' + c.electric_sites + (c.electric_sites === 1 ? ' electric site' : ' electric sites') + '</span>');
    var amps = PlugFilter.bestAmps(c);
    if (amps == null) {
      if (c.electric_sites > 0) out.push('<span class="chip muted">amps unknown</span>');
    } else {
      out.push('<span class="chip amps ' + tier(amps) + '">' + amps + ' A</span>');
      var p = PlugFilter.plugFor(amps);
      if (p) out.push('<span class="chip plug" title="Inferred from amperage">' + esc(p) + ' (inferred)</span>');
    }
    var n = PlugFilter.nearestCharger(c);
    if (n) {
      out.push('<span class="chip charger">' + n.miles.toFixed(1) + ' mi to a public charger</span>');
      if (n.dc_fast_ports > 0) out.push('<span class="chip dc">DC fast</span>');
    }
    return out.join('');
  }

  function actions(c) {
    var maps = (c.lat == null || c.lng == null) ? '' :
      '<a class="btn maps" href="https://www.google.com/maps/search/?api=1&query=' +
      encodeURIComponent(c.lat + ',' + c.lng) + '" target="_blank" rel="noopener">Open in maps</a>';
    return '<span class="actions"><a class="btn book" href="https://www.recreation.gov/camping/campgrounds/' +
      encodeURIComponent(c.id) + '" target="_blank" rel="noopener">View on Recreation.gov</a>' + maps + '</span>';
  }

  function row(c) {
    var amps = PlugFilter.bestAmps(c);
    var badge = '<span class="badge ' + tier(amps) + '" aria-hidden="true">' + (amps ? amps + '<small>AMP</small>' : '?') + '</span>';
    return '<li class="row" data-id="' + esc(c.id) + '">' + badge +
      '<span class="name">' + esc(c.name) + '</span>' +
      '<span class="chips">' + chips(c) + '</span>' + actions(c) + '</li>';
  }

  function pin(c) {
    var amps = PlugFilter.bestAmps(c);
    var icon = L.divIcon({ className: 'pin ' + tier(amps), html: '<span>' + (amps ? amps : '?') + '</span>', iconSize: [30, 30], iconAnchor: [15, 15], popupAnchor: [0, -14] });
    var m = L.marker([c.lat, c.lng], { icon: icon, title: c.name, keyboard: true });
    m.bindPopup('<strong>' + esc(c.name) + '</strong><br>' + (amps ? amps + ' A' : 'amps unknown') +
      '<br><a href="https://www.recreation.gov/camping/campgrounds/' + encodeURIComponent(c.id) + '" target="_blank" rel="noopener">Recreation.gov</a>');
    m.on('click', function () { activate(c.id, true); });
    return m;
  }

  function activate(id, scroll) {
    var prev = document.querySelector('.row.active');
    if (prev) prev.classList.remove('active');
    var el = document.querySelector('.row[data-id="' + id + '"]');
    if (!el) return;
    el.classList.add('active');
    if (scroll) el.scrollIntoView({ block: 'nearest', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }

  function render() {
    var opts = { electricOnly: document.getElementById('electricOnly').checked,
                 minAmps: parseInt(document.getElementById('minAmps').value, 10),
                 query: document.getElementById('q').value.trim() };
    var shown = PlugFilter.sortCampgrounds(PlugFilter.applyFilters(all, opts), document.getElementById('sort').value);
    document.getElementById('list').innerHTML = shown.map(row).join('');
    document.getElementById('empty').hidden = shown.length > 0;
    document.getElementById('count').textContent = shown.length + (shown.length === 1 ? ' campground' : ' campgrounds');
    markers.clearLayers();
    markerById = {};
    var n = 0, pts = [];
    shown.forEach(function (c) {
      if (c.lat != null && c.lng != null) {
        var m = pin(c).addTo(markers);
        markerById[c.id] = m;
        pts.push([c.lat, c.lng]);
        n++;
      }
    });
    document.getElementById('map').setAttribute('data-markers', String(n));
    if (pts.length > 1) map.fitBounds(pts, { padding: [24, 24], maxZoom: 9 });
  }

  document.getElementById('list').addEventListener('click', function (e) {
    if (e.target.closest('a')) return;
    var li = e.target.closest('.row');
    if (!li) return;
    activate(li.getAttribute('data-id'), false);
    var m = markerById[li.getAttribute('data-id')];
    if (m) { map.setView(m.getLatLng(), Math.max(map.getZoom(), 9)); m.openPopup(); }
  });

  ['electricOnly', 'minAmps', 'sort'].forEach(function (id) { document.getElementById(id).addEventListener('change', render); });
  document.getElementById('q').addEventListener('input', render);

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
    s.textContent = d.generated ? 'Data from ' + d.generated : 'Snapshot data';
    s.setAttribute('data-ready', '1');
  }).catch(function () {
    document.getElementById('count').textContent = 'No data';
    var s = document.getElementById('status');
    s.textContent = 'Could not load campground data.';
    s.setAttribute('data-ready', '1');
  });
})();
