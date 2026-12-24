(function (root) {
  var PLUGS = { 20: '5-20', 30: 'TT-30', 50: '14-50' };
  function plugFor(amps) { return PLUGS[amps] || null; }
  function bestAmps(c) {
    var counts = Object.keys(c.amps_counts || {}).map(Number).filter(function (n) { return !isNaN(n); });
    if (counts.length) return Math.max.apply(null, counts);
    var known = (c.sites || []).filter(function (s) { return s.amps != null; }).map(function (s) { return s.amps; });
    return known.length ? Math.max.apply(null, known) : null;
  }
  function applyFilters(campgrounds, opts) {
    return campgrounds.filter(function (c) {
      if (opts.query && c.name.toLowerCase().indexOf(opts.query.toLowerCase()) === -1) return false;
      if (opts.electricOnly && !(c.electric_sites > 0)) return false;
      if (opts.minAmps > 0) {
        var b = bestAmps(c);
        if (b == null || b < opts.minAmps) return false;
      }
      return true;
    });
  }
  function nearestCharger(c) {
    var m = (c.chargers || []).filter(function (x) { return x.miles != null; });
    if (!m.length) return null;
    return m.reduce(function (a, b) { return b.miles < a.miles ? b : a; });
  }
  function sortCampgrounds(list, mode) {
    var out = list.slice();
    function byName(a, b) { return a.name.localeCompare(b.name); }
    out.sort(function (a, b) {
      if (mode === 'name') return byName(a, b);
      if (mode === 'charger') {
        var na = nearestCharger(a), nb = nearestCharger(b);
        if (na && nb && na.miles !== nb.miles) return na.miles - nb.miles;
        if (!na !== !nb) return na ? -1 : 1;
        return byName(a, b);
      }
      var aa = bestAmps(a), ab = bestAmps(b);
      if (aa !== ab) { if (aa == null) return 1; if (ab == null) return -1; return ab - aa; }
      if (a.electric_sites !== b.electric_sites) return b.electric_sites - a.electric_sites;
      return byName(a, b);
    });
    return out;
  }
  var api = { applyFilters: applyFilters, bestAmps: bestAmps, plugFor: plugFor,
              nearestCharger: nearestCharger, sortCampgrounds: sortCampgrounds };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.PlugFilter = api;
})(typeof window !== 'undefined' ? window : globalThis);
