import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_basemap", ROOT / "scripts" / "build_basemap.py")
bb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bb)


def test_simplify_drops_collinear_points_and_keeps_corners():
    line = [(0, 0), (1, 0.0001), (2, 0), (3, 0), (3, 2)]
    out = bb.simplify_line(line, 0.01)
    assert out[0] == (0, 0) and out[-1] == (3, 2)
    assert (3, 0) in out
    assert (1, 0.0001) not in out


def test_round_and_dedupe():
    assert bb.tidy([(1.00041, 2.0), (1.00049, 2.0001), (1.5, 2.0)]) == [(1.0, 2.0), (1.5, 2.0)]


def feature(geom, **props):
    return {"type": "Feature", "properties": props, "geometry": geom}


def square(x, y, s=1.0):
    return {"type": "Polygon", "coordinates": [[[x, y], [x + s, y], [x + s, y + s], [x, y + s], [x, y]]]}


def test_build_splits_ca_from_neighbours_and_drops_far_features():
    counties = {"features": [
        feature(square(-121, 38), ) | {"id": "06067"},
        feature(square(-117, 39)) | {"id": "32031"},     # Nevada, in the map box
        feature(square(-100, 40)) | {"id": "48001"},     # Texas, far away
        feature(square(-120, 44)) | {"id": "41001"},     # Oregon but north of the box
    ]}
    roads = {"features": [
        feature({"type": "LineString", "coordinates": [[-121, 38], [-120, 38.5]]}, type="Major Highway", sov_a3="USA"),
        feature({"type": "LineString", "coordinates": [[-121, 38], [-120, 38.5]]}, type="Road", sov_a3="USA"),
        feature({"type": "LineString", "coordinates": [[-90, 38], [-89, 38.5]]}, type="Major Highway", sov_a3="USA"),
    ]}
    lakes = {"features": [feature(square(-120.2, 39.0, 0.3), name="Tahoe"), feature(square(-90, 30), name="Far")]}
    rivers = {"features": [feature({"type": "LineString", "coordinates": [[-121.5, 38], [-121.4, 38.5]]}, name="Sacramento")]}
    countries = {"features": [feature(square(-116, 31.5, 1.0), ADMIN="Mexico"), feature(square(-100, 40), ADMIN="United States of America")]}
    out = bb.build(counties, lakes, rivers, roads, countries)
    assert len(out["counties"]["features"]) == 1
    assert len(out["neighbors"]["features"]) == 2   # Nevada county and Mexico
    assert [f["properties"]["t"] for f in out["roads"]["features"]] == ["major"]
    assert len(out["lakes"]["features"]) == 1 and len(out["rivers"]["features"]) == 1


def test_committed_basemap_is_complete_and_small():
    p = ROOT / "site" / "basemap.json"
    assert p.exists()
    assert p.stat().st_size < 900_000
    d = json.loads(p.read_text())
    assert len(d["counties"]["features"]) == 58
    for layer in ("neighbors", "lakes", "rivers", "roads"):
        assert len(d[layer]["features"]) > 3, layer
