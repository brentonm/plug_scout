import pytest
from plugcamper.campsites import fetch_campsites
from plugcamper.client import Blocked


def camp(i, typ, loop="A", hookup=None, water=None, lat=38.0, lng=-120.0):
    attrs = [{"AttributeName": "Campfire Allowed", "AttributeValue": "Yes"}]
    if hookup is not None:
        attrs.append({"AttributeName": "Electricity Hookup", "AttributeValue": hookup})
    if water is not None:
        attrs.append({"AttributeName": "Water Hookup", "AttributeValue": water})
    return {"CampsiteID": str(i), "CampsiteType": typ, "Loop": loop, "CampsiteLatitude": lat,
            "CampsiteLongitude": lng, "ATTRIBUTES": attrs}


class FakeClient:
    def __init__(self, pages, total, exc_at=None, exc=None):
        self.pages, self.total, self.calls = pages, total, []
        self.exc_at, self.exc = exc_at, exc

    def get_json(self, url, headers=None):
        self.calls.append((url, headers))
        if self.exc_at == len(self.calls):
            raise self.exc
        offset = int(url.split("offset=")[1])
        items = self.pages.get(offset, [])
        return {"METADATA": {"RESULTS": {"TOTAL_COUNT": self.total}}, "RECDATA": items}


PAGE0 = [camp(1, "RV ELECTRIC", "A", "30", "Yes"), camp(2, "RV ELECTRIC", "A", "30", "No"),
         camp(3, "STANDARD NONELECTRIC", "B")]
PAGE1 = [camp(4, "RV ELECTRIC", "A", "50"), camp(5, "RV ELECTRIC", "A", None), camp(6, "CABIN ELECTRIC", "B", "N/A")]


def test_pages_until_total_and_counts_types():
    c = FakeClient({0: PAGE0, 3: PAGE1}, total=6)
    r = fetch_campsites(c, "99")
    assert len(c.calls) == 2
    assert r["types"] == {"RV ELECTRIC": 4, "STANDARD NONELECTRIC": 1, "CABIN ELECTRIC": 1}
    assert r["electric_sites"] == 5


def test_nonelectric_not_counted_as_electric():
    r = fetch_campsites(FakeClient({0: [camp(1, "TENT ONLY NONELECTRIC", "A", "30")]}, total=1), "99")
    assert r["electric_sites"] == 0 and r["sites"] == [] and r["amps_counts"] == {}


def test_amps_counts_cover_all_electric_sites_with_unknown_bucket():
    r = fetch_campsites(FakeClient({0: PAGE0, 3: PAGE1}, total=6), "99")
    assert r["amps_counts"] == {"30": 2, "50": 1, "unknown": 2}


def test_sample_is_three_per_loop_with_details():
    many = [camp(i, "RV ELECTRIC", "A", "30", "Yes") for i in range(1, 8)]
    r = fetch_campsites(FakeClient({0: many}, total=7), "99")
    assert [s["site_id"] for s in r["sites"]] == ["1", "2", "3"]
    assert r["sites"][0] == {"site_id": "1", "loop": "A", "amps": 30, "amps_status": "known", "amps_raw": "30",
                             "plug": "TT-30", "plug_status": "inferred", "water": True, "lat": 38.0, "lng": -120.0}


def test_missing_attributes_and_zero_coords():
    r = fetch_campsites(FakeClient({0: [camp(1, "RV ELECTRIC", "A", None, None, lat=0, lng=0)]}, total=1), "99")
    s = r["sites"][0]
    assert s["amps"] is None and s["amps_status"] == "unknown" and s["plug"] is None
    assert s["water"] is None and s["lat"] is None and s["lng"] is None


def test_sends_apikey_header_and_limit():
    c = FakeClient({0: PAGE0}, total=3)
    fetch_campsites(c, "232447")
    url, headers = c.calls[0]
    assert url == "https://ridb.recreation.gov/api/v1/facilities/232447/campsites?limit=50&offset=0"
    assert headers == {"apikey": "placeholder"}


def test_runtime_error_on_any_page_is_unknown_not_partial():
    c = FakeClient({0: PAGE0, 3: PAGE1}, total=6, exc_at=2, exc=RuntimeError("HTTP 500"))
    r = fetch_campsites(c, "99")
    assert r == {"types": "unknown", "electric_sites": 0, "amps_counts": {}, "sites": []}


def test_empty_campground_is_zero_not_unknown():
    r = fetch_campsites(FakeClient({}, total=0), "99")
    assert r["types"] == {} and r["electric_sites"] == 0


def test_blocked_propagates():
    with pytest.raises(Blocked):
        fetch_campsites(FakeClient({}, total=1, exc_at=1, exc=Blocked("x")), "99")
