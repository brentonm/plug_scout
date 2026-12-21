import pytest
from plugcamper.client import Blocked
from plugcamper.index import index_campground


def site(cid, typ, loop="A"):
    return {"campsite_id": cid, "campsite_type": typ, "loop": loop}


class FakeClient:
    def __init__(self, resp=None, exc=None):
        self.resp, self.exc, self.urls = resp, exc, []

    def get_json(self, url, headers=None):
        self.urls.append(url)
        if self.exc:
            raise self.exc
        return self.resp


RESP = {"campsites": {
    "1": site("1", "RV ELECTRIC", "A"),
    "2": site("2", "RV ELECTRIC", "A"),
    "3": site("3", "STANDARD NONELECTRIC", "B"),
    "4": site("4", "STANDARD ELECTRIC", "B"),
}}


def test_counts_types_and_electric_sites():
    r = index_campground(FakeClient(RESP), "99", "2027-03-01")
    assert r["types"] == {"RV ELECTRIC": 2, "STANDARD NONELECTRIC": 1, "STANDARD ELECTRIC": 1}
    assert r["electric_sites"] == 3


def test_nonelectric_not_counted_as_electric():
    r = index_campground(FakeClient({"campsites": {"1": site("1", "TENT ONLY NONELECTRIC")}}), "99", "2027-03-01")
    assert r["electric_sites"] == 0 and r["site_ids_by_loop"] == {}


def test_groups_electric_site_ids_by_loop():
    r = index_campground(FakeClient(RESP), "99", "2027-03-01")
    assert r["site_ids_by_loop"] == {"A": ["1", "2"], "B": ["4"]}


def test_missing_campsites_key_is_unknown():
    r = index_campground(FakeClient({"count": 0}), "99", "2027-03-01")
    assert r == {"types": "unknown", "electric_sites": 0, "site_ids_by_loop": {}}


def test_runtime_error_is_unknown_not_zero():
    r = index_campground(FakeClient(exc=RuntimeError("HTTP 500")), "99", "2027-03-01")
    assert r["types"] == "unknown"


def test_blocked_propagates():
    with pytest.raises(Blocked):
        index_campground(FakeClient(exc=Blocked("x")), "99", "2027-03-01")


def test_url_shape():
    c = FakeClient(RESP)
    index_campground(c, "232447", "2027-03-01")
    assert c.urls == ["https://www.recreation.gov/api/camps/availability/campground/232447/month?start_date=2027-03-01T00%3A00%3A00.000Z"]
