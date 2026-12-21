(function (root) {
  function bestAmps(c) {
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
  var api = { applyFilters: applyFilters, bestAmps: bestAmps };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.PlugFilter = api;
})(typeof window !== 'undefined' ? window : globalThis);
