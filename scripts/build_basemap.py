"""Build site/basemap.json: a small vector basemap of California for the page.

It draws under the map tiles, so the map still has land, water, counties and
highways when tile images cannot load.

Inputs (public domain, download once, not committed):
  --counties  plotly geojson-counties-fips.json (US Census county outlines)
  --lakes     Natural Earth ne_10m_lakes.geojson
  --rivers    Natural Earth ne_10m_rivers_lake_centerlines.geojson
  --roads     Natural Earth ne_10m_roads.geojson
  --countries Natural Earth ne_50m_admin_0_countries.geojson (for Mexico)
"""
import argparse
import json
import pathlib

BOX = (-125.5, 31.8, -113.2, 42.6)      # west, south, east, north
NEIGHBOR_STATES = ("32", "41", "04")     # NV, OR, AZ


def _perp(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return ((x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2) ** 0.5


def simplify_line(pts, tol):
    """Douglas-Peucker, iterative so long coastlines cannot overflow the stack."""
    pts = [tuple(p) for p in pts]
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        best, idx = 0.0, None
        for k in range(i + 1, j):
            d = _perp(pts[k], pts[i], pts[j])
            if d > best:
                best, idx = d, k
        if idx is not None and best > tol:
            keep[idx] = True
            stack.append((i, idx))
            stack.append((idx, j))
    return [p for p, k in zip(pts, keep) if k]


def tidy(pts, nd=3):
    out = []
    for x, y in pts:
        p = (round(x, nd), round(y, nd))
        if not out or out[-1] != p:
            out.append(p)
    return out


def _in_box(pts):
    return any(BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3] for x, y in pts)


def _lines(geom):
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    if geom["type"] == "MultiLineString":
        return geom["coordinates"]
    return []


def _polys(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def _poly_feature(geom, tol, props):
    polys = []
    for poly in _polys(geom):
        rings = []
        for ring in poly:
            r = tidy(simplify_line(ring, tol))
            if len(r) >= 4:
                rings.append([list(p) for p in r])
        if rings:
            polys.append(rings)
    if not polys:
        return None
    g = {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}
    return {"type": "Feature", "properties": props, "geometry": g}


def _line_feature(geom, tol, props):
    lines = []
    for ln in _lines(geom):
        pts = tidy(simplify_line(ln, tol))
        if len(pts) >= 2 and _in_box(pts):
            lines.append([list(p) for p in pts])
    if not lines:
        return None
    g = {"type": "LineString", "coordinates": lines[0]} if len(lines) == 1 else {"type": "MultiLineString", "coordinates": lines}
    return {"type": "Feature", "properties": props, "geometry": g}


def _geom_points(geom):
    out = []
    for poly in _polys(geom):
        out.extend(p for ring in poly for p in ring)
    for ln in _lines(geom):
        out.extend(ln)
    return out


def build(counties, lakes, rivers, roads, countries):
    ca, neighbors = [], []
    for f in counties["features"]:
        fips = str(f.get("id", ""))
        if fips.startswith("06"):
            feat = _poly_feature(f["geometry"], 0.004, {})
            if feat:
                ca.append(feat)
        elif fips[:2] in NEIGHBOR_STATES and _in_box(_geom_points(f["geometry"])):
            feat = _poly_feature(f["geometry"], 0.01, {"k": "state"})
            if feat:
                neighbors.append(feat)
    for f in countries["features"]:
        if f["properties"].get("ADMIN") == "Mexico" and _in_box(_geom_points(f["geometry"])):
            feat = _poly_feature(f["geometry"], 0.01, {"k": "mexico"})
            if feat:
                neighbors.append(feat)
    out_lakes = []
    for f in lakes["features"]:
        if f["geometry"] and _in_box(_geom_points(f["geometry"])):
            feat = _poly_feature(f["geometry"], 0.004, {})
            if feat:
                out_lakes.append(feat)
    out_rivers = []
    for f in rivers["features"]:
        if f["geometry"] and _in_box(_geom_points(f["geometry"])):
            feat = _line_feature(f["geometry"], 0.01, {})
            if feat:
                out_rivers.append(feat)
    out_roads = []
    for f in roads["features"]:
        p = f["properties"]
        kind = {"Major Highway": "major", "Secondary Highway": "secondary"}.get(p.get("type"))
        if kind and p.get("sov_a3") == "USA" and f["geometry"]:
            feat = _line_feature(f["geometry"], 0.01, {"t": kind})
            if feat:
                out_roads.append(feat)
    fc = lambda feats: {"type": "FeatureCollection", "features": feats}
    return {"counties": fc(ca), "neighbors": fc(neighbors), "lakes": fc(out_lakes),
            "rivers": fc(out_rivers), "roads": fc(out_roads)}


def main():
    ap = argparse.ArgumentParser()
    for name in ("counties", "lakes", "rivers", "roads", "countries"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent / "site" / "basemap.json"))
    a = ap.parse_args()
    load = lambda p: json.loads(pathlib.Path(p).read_text())
    out = build(load(a.counties), load(a.lakes), load(a.rivers), load(a.roads), load(a.countries))
    pathlib.Path(a.out).write_text(json.dumps(out, separators=(",", ":")))
    size = pathlib.Path(a.out).stat().st_size
    print({k: len(v["features"]) for k, v in out.items()}, f"{size // 1024} KB")


if __name__ == "__main__":
    main()
