import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def build(tmp_path):
    out = tmp_path / "bundle"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_bundle.py"), str(out),
                    "--data", str(ROOT / "tests" / "fixtures" / "campgrounds_small.json")], check=True)
    return out


def test_bundle_has_page_files_and_leaflet(tmp_path):
    out = build(tmp_path)
    for p in ("index.html", "app.js", "filter.js", "style.css", "vendor/leaflet/leaflet.js",
              "vendor/leaflet/leaflet.css", "vendor/markercluster/leaflet.markercluster.js", "data/campgrounds.json"):
        assert (out / p).exists(), p


def test_bundle_data_is_array_with_one_record_per_line(tmp_path):
    lines = (build(tmp_path) / "data" / "campgrounds.json").read_text().splitlines()
    assert lines[0] == "[" and lines[-1] == "]"
    records = [json.loads(l.rstrip(",")) for l in lines[1:-1]]
    assert [r["name"] for r in records][:2] == ["Alpha RV", "Beta Resort"]
    assert len(records) == 6


def test_bundle_index_has_search_meta_and_title(tmp_path):
    html = (build(tmp_path) / "index.html").read_text()
    assert html.startswith("<!DOCTYPE html>") and "<title>Plug Scout</title>" in html
    assert '<meta name="claude:search" content="' in html


def test_bundle_includes_basemap(tmp_path):
    assert (build(tmp_path) / "basemap.json").exists()
