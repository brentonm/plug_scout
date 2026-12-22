import json
from datetime import date
from plugcamper.client import Blocked
from plugcamper.limiter import DailyCapReached
from plugcamper.pipeline import run, parse_args

TODAY = date(2026, 12, 21)
POINTS = [(38.9, -120.0)]


def fac(i, lat=38.0):
    return {"FacilityID": str(i), "FacilityName": f"C{i}", "FacilityLatitude": lat,
            "FacilityLongitude": -120.0, "Reservable": True, "Enabled": True}


def camp(i, typ, loop="A", hookup=None):
    attrs = [{"AttributeName": "Electricity Hookup", "AttributeValue": hookup}] if hookup else []
    return {"CampsiteID": str(i), "CampsiteType": typ, "Loop": loop, "CampsiteLatitude": 38.1,
            "CampsiteLongitude": -120.1, "ATTRIBUTES": attrs}


def loc_fac(i, lat=38.9, lng=-120.05, typ="Campground"):
    return {"FacilityID": str(i), "FacilityName": f"C{i}", "FacilityTypeDescription": typ,
            "FacilityLatitude": lat, "FacilityLongitude": lng, "Reservable": True, "Enabled": True}


CAMPS = {
    "7": [camp(70, "RV ELECTRIC", "A", "50")],
    "9": [camp(90, "RV ELECTRIC", "A", "30")],
    "1": [camp(10, "RV ELECTRIC", "A", "30"), camp(11, "STANDARD NONELECTRIC", "A")],
    "2": [camp(20, "TENT ONLY NONELECTRIC", "B")],
}


class FakeClient:
    def __init__(self, fail_at=None, exc=None):
        self.urls, self.fail_at, self.exc = [], fail_at, exc

    def get_json(self, url, headers=None):
        self.urls.append(url)
        if self.fail_at is not None and len(self.urls) == self.fail_at:
            raise self.exc
        if "/facilities?query=" in url:
            items = [loc_fac(9)] if "offset=0" in url else []
            return {"METADATA": {"RESULTS": {"TOTAL_COUNT": 1}}, "RECDATA": items}
        if "/facilities?latitude=" in url:
            items = [loc_fac(1), loc_fac(7), loc_fac(8, typ="Facility")] if "offset=0" in url else []
            return {"METADATA": {"RESULTS": {"TOTAL_COUNT": 3}}, "RECDATA": items}
        if "/facilities?state=CA" in url:
            items = [fac(1), fac(2), fac(3)] if "offset=0" in url else []
            return {"METADATA": {"RESULTS": {"TOTAL_COUNT": 3}}, "RECDATA": items}
        if "/campsites?" in url:
            cid = url.split("/facilities/")[1].split("/")[0]
            if cid == "3":
                raise RuntimeError("HTTP 500")
            items = CAMPS[cid]
            return {"METADATA": {"RESULTS": {"TOTAL_COUNT": len(items)}}, "RECDATA": items}
        if "nearest.json" in url:
            return {"fuel_stations": [{"station_name": "S", "latitude": 38.0, "longitude": -120.0,
                                       "distance": 2.0, "access_code": "public", "ev_network": "N",
                                       "ev_connector_types": ["J1772"], "ev_dc_fast_num": None,
                                       "ev_level2_evse_num": 2}]}
        raise AssertionError(url)


def load(tmp_path):
    return json.loads((tmp_path / "campgrounds.json").read_text())


def by_id(data):
    return {c["id"]: c for c in data["campgrounds"]}


def test_full_run_writes_expected_record(tmp_path):
    res = run(str(tmp_path), FakeClient(), TODAY, grid_points=POINTS, queries=[])
    assert res["stopped"] is None
    c = by_id(load(tmp_path))["1"]
    assert c["electric_sites"] == 1 and c["types"] == {"RV ELECTRIC": 1, "STANDARD NONELECTRIC": 1}
    assert c["amps_counts"] == {"30": 1}
    assert c["sites"][0]["amps"] == 30 and c["sites"][0]["plug"] == "TT-30"
    assert c["chargers"][0]["name"] == "S"
    assert set(c["stages_done"]) == {"campsites", "chargers"}


def test_no_unofficial_endpoint_is_called(tmp_path):
    c = FakeClient()
    run(str(tmp_path), c, TODAY, grid_points=POINTS, queries=[])
    assert all("www.recreation.gov" not in u for u in c.urls)


def test_rerun_makes_no_new_requests(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY, grid_points=POINTS, queries=[])
    c2 = FakeClient()
    run(str(tmp_path), c2, TODAY, grid_points=POINTS, queries=[])
    assert c2.urls == []


def test_chargers_only_for_electric_campgrounds(tmp_path):
    c = FakeClient()
    run(str(tmp_path), c, TODAY, grid_points=POINTS, queries=[])
    assert sum("nearest.json" in u for u in c.urls) == 2
    d = by_id(load(tmp_path))
    assert d["2"]["chargers"] == [] and d["2"]["sites"] == []


def test_unknown_types_campground_kept_with_unknown(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY, grid_points=POINTS, queries=[])
    c = by_id(load(tmp_path))["3"]
    assert c["types"] == "unknown" and c["electric_sites"] == 0


def test_blocked_midrun_saves_progress_and_stops(tmp_path):
    c = FakeClient(fail_at=4, exc=Blocked("403"))
    res = run(str(tmp_path), c, TODAY, grid_points=POINTS, queries=[])
    assert res["stopped"] == "blocked"
    d = by_id(load(tmp_path))
    assert "campsites" in d["1"]["stages_done"] and "campsites" not in d["2"]["stages_done"]
    assert len(c.urls) == 4


def test_daily_cap_stops_and_resumes_next_run(tmp_path):
    res = run(str(tmp_path), FakeClient(fail_at=4, exc=DailyCapReached("cap")), TODAY, grid_points=POINTS, queries=[])
    assert res["stopped"] == "daily_cap"
    c2 = FakeClient()
    res2 = run(str(tmp_path), c2, date(2026, 12, 22), grid_points=POINTS, queries=[])
    assert res2["stopped"] is None
    assert not any("/facilities?state=CA" in u for u in c2.urls)
    assert not any("/facilities/1/campsites" in u for u in c2.urls)


def test_cli_flags_override_limits():
    a = parse_args(["--min-interval", "2", "--daily-cap", "2000"])
    assert a.min_interval == 2.0 and a.daily_cap == 2000
    d = parse_args([])
    assert d.min_interval == 5.0 and d.daily_cap == 300 and d.data == "data"


def test_grid_adds_missing_campground_without_duplicates(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY, grid_points=POINTS, queries=[])
    d = load(tmp_path)
    ids = [c["id"] for c in d["campgrounds"]]
    assert sorted(ids) == ["1", "2", "3", "7"] and len(ids) == len(set(ids))
    c7 = by_id(d)["7"]
    assert c7["electric_sites"] == 1 and c7["sites"][0]["amps"] == 50
    assert set(c7["stages_done"]) == {"campsites", "chargers"}


def test_grid_stage_on_existing_dataset_fetches_only_new_campgrounds(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY, stages=("enumerate", "campsites", "chargers"), queries=[])
    c2 = FakeClient()
    run(str(tmp_path), c2, TODAY, grid_points=POINTS, queries=[])
    assert len(c2.urls) == 3  # one grid page, campsites for 7, chargers for 7
    assert not any("/facilities/1/campsites" in u for u in c2.urls)
    assert "7" in by_id(load(tmp_path))


def test_query_stage_adds_campground_and_runs_once(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY, grid_points=POINTS, queries=["campground"])
    d = load(tmp_path)
    c9 = by_id(d)["9"]
    assert c9["electric_sites"] == 1 and set(c9["stages_done"]) == {"campsites", "chargers"}
    c2 = FakeClient()
    run(str(tmp_path), c2, TODAY, grid_points=POINTS, queries=["campground"])
    assert c2.urls == []
