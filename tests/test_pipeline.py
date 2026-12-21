import json
from datetime import date
import pytest
from plugcamper.client import Blocked
from plugcamper.limiter import DailyCapReached
from plugcamper.pipeline import run

TODAY = date(2026, 12, 21)


def fac(i, lat=38.0):
    return {"FacilityID": str(i), "FacilityName": f"C{i}", "FacilityLatitude": lat,
            "FacilityLongitude": -120.0, "Reservable": True, "Enabled": True}


AVAIL = {
    "1": {"campsites": {"10": {"campsite_id": "10", "campsite_type": "RV ELECTRIC", "loop": "A"},
                        "11": {"campsite_id": "11", "campsite_type": "STANDARD NONELECTRIC", "loop": "A"}}},
    "2": {"campsites": {"20": {"campsite_id": "20", "campsite_type": "TENT ONLY NONELECTRIC", "loop": "B"}}},
    "3": {"count": 0},
}


class FakeClient:
    def __init__(self, fail_at=None, exc=None):
        self.urls, self.fail_at, self.exc = [], fail_at, exc

    def get_json(self, url, headers=None):
        self.urls.append(url)
        if self.fail_at is not None and len(self.urls) == self.fail_at:
            raise self.exc
        if "ridb.recreation.gov" in url:
            items = [fac(1), fac(2), fac(3)] if "offset=0" in url else []
            return {"METADATA": {"RESULTS": {"TOTAL_COUNT": 3}}, "RECDATA": items}
        if "/availability/campground/" in url:
            return AVAIL[url.split("/campground/")[1].split("/")[0]]
        if "/camps/campsites/" in url:
            return {"campsite": {"campsite_latitude": 38.1, "campsite_longitude": -120.1,
                                 "site_details_map": {"electric_hookup": {"attribute_value": "30"}}}}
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
    res = run(str(tmp_path), FakeClient(), TODAY)
    assert res["stopped"] is None
    c = by_id(load(tmp_path))["1"]
    assert c["electric_sites"] == 1 and c["types"] == {"RV ELECTRIC": 1, "STANDARD NONELECTRIC": 1}
    assert c["sites"][0]["amps"] == 30 and c["sites"][0]["plug"] == "TT-30"
    assert c["chargers"][0]["name"] == "S"
    assert set(c["stages_done"]) == {"index", "details", "chargers"}


def test_availability_month_is_two_months_ahead(tmp_path):
    c = FakeClient()
    run(str(tmp_path), c, TODAY)
    assert any("start_date=2027-02-01T" in u for u in c.urls)


def test_rerun_makes_no_new_requests(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY)
    c2 = FakeClient()
    run(str(tmp_path), c2, TODAY)
    assert c2.urls == []


def test_chargers_only_for_electric_campgrounds(tmp_path):
    c = FakeClient()
    run(str(tmp_path), c, TODAY)
    assert sum("nearest.json" in u for u in c.urls) == 1
    d = by_id(load(tmp_path))
    assert d["2"].get("chargers", []) == [] and d["2"].get("sites", []) == []


def test_unknown_types_campground_kept_with_unknown(tmp_path):
    run(str(tmp_path), FakeClient(), TODAY)
    c = by_id(load(tmp_path))["3"]
    assert c["types"] == "unknown" and c["electric_sites"] == 0


def test_blocked_midrun_saves_progress_and_stops(tmp_path):
    c = FakeClient(fail_at=3, exc=Blocked("403"))
    res = run(str(tmp_path), c, TODAY)
    assert res["stopped"] == "blocked"
    d = by_id(load(tmp_path))
    assert "index" in d["1"]["stages_done"] and "index" not in d["2"]["stages_done"]
    assert len(c.urls) == 3


def test_daily_cap_stops_and_resumes_next_run(tmp_path):
    res = run(str(tmp_path), FakeClient(fail_at=3, exc=DailyCapReached("cap")), TODAY)
    assert res["stopped"] == "daily_cap"
    c2 = FakeClient()
    res2 = run(str(tmp_path), c2, date(2026, 12, 22))
    assert res2["stopped"] is None
    assert not any("ridb.recreation.gov" in u for u in c2.urls)
    assert not any("/campground/1/" in u for u in c2.urls)
