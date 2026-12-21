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
      if (opts.electricOnly && !(c.electric_sites > 0)) return false;
      if (opts.minAmps > 0) {
        var b = bestAmps(c);
        if (b == null || b < opts.minAmps) return false;
      }
      return true;
    });
  }
  var api = { applyFilters: applyFilters, bestAmps: bestAmps, plugFor: plugFor };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.PlugFilter = api;
})(typeof window !== 'undefined' ? window : globalThis);
