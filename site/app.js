(function () {
  var params = new URLSearchParams(location.search);
  var candidates = params.get('data') ? [params.get('data')] : ['data/campgrounds.json', '../data/campgrounds.json'];
  var map = L.map('map', { zoomControl: true }).setView([37.5, -119.5], 6);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18, attribution: '&copy; OpenStreetMap contributors' }).addTo(map);
  window.__plugMap = map;
  map.createPane('basemap').style.zIndex = 150;
  map.createPane('labels').style.zIndex = 450;
  var markers = L.markerClusterGroup({
    maxClusterRadius: 48, showCoverageOnHover: false, spiderfyOnMaxZoom: true, removeOutsideVisibleBounds: true,
    iconCreateFunction: function (cl) {
      var n = cl.getChildCount();
      var size = n < 10 ? 38 : n < 30 ? 46 : 54;
      return L.divIcon({ className: 'cluster', html: '<span>' + n + '</span>', iconSize: [size, size] });
    }
  }).addTo(map);

  var PLACES = [
    ['state', 'NEVADA', 39.3, -116.9], ['state', 'OREGON', 41.95, -121.2], ['state', 'ARIZONA', 34.4, -113.7],
    ['state', 'MEXICO', 31.95, -115.6], ['state', 'PACIFIC OCEAN', 36.2, -124.6],
    ['city', 'San Francisco', 37.77, -122.42], ['city', 'Los Angeles', 34.05, -118.24], ['city', 'San Diego', 32.72, -117.16],
    ['city', 'Sacramento', 38.58, -121.49], ['city', 'Fresno', 36.74, -119.79], ['city', 'Redding', 40.59, -122.39],
    ['city', 'Bakersfield', 35.37, -119.02], ['city', 'Eureka', 40.8, -124.16], ['city', 'Mammoth Lakes', 37.65, -118.97],
    ['city', 'Palm Springs', 33.83, -116.55], ['city', 'Santa Barbara', 34.42, -119.7], ['city', 'Lake Tahoe', 39.1, -120.03],
    ['city', 'Reno', 39.53, -119.81], ['city', 'Las Vegas', 36.17, -115.14]
  ];
  PLACES.forEach(function (p) {
    L.marker([p[2], p[3]], { pane: 'labels', interactive: false, keyboard: false,
      icon: L.divIcon({ className: 'geo-label ' + p[0], html: p[1], iconSize: null }) }).addTo(map);
  });
  function zoomClass() { document.getElementById('map').classList.toggle('zoom-far', map.getZoom() < 7); }
  map.on('zoomend', zoomClass);
  zoomClass();

  fetch('basemap.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
    if (!d) return;
    var base = { pane: 'basemap', interactive: false };
    function add(fc, style) { L.geoJSON(fc, Object.assign({}, base, { style: style })).addTo(map); }
    add(d.neighbors, function () { return { color: '#cfc7a8', weight: 0.7, fillColor: '#e2dcc6', fillOpacity: 1 }; });
    add(d.counties, function () { return { color: '#cdbf95', weight: 0.8, fillColor: '#f0e8cc', fillOpacity: 1 }; });
    add(d.lakes, function () { return { color: '#9cbccb', weight: 0.8, fillColor: '#cfe0e6', fillOpacity: 1 }; });
    add(d.rivers, function () { return { color: '#a9c5d1', weight: 1.1, fill: false }; });
    add(d.roads, function (f) {
      return f.properties.t === 'major' ? { color: '#d9a441', weight: 2, fill: false } : { color: '#e5cf98', weight: 0.9, opacity: 0.8, fill: false };
    });
  }).catch(function () {});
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
    if (m) markers.zoomToShowLayer(m, function () { m.openPopup(); });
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
