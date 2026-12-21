import pytest
from plugcamper.client import Blocked
from plugcamper.details import sample_site_details


def campsite(amps=None, water="No", lat=38.9, lng=-120.0):
    m = {"water_hookup": {"attribute_value": water}}
    if amps is not None:
        m["electric_hookup"] = {"attribute_value": amps}
    return {"campsite": {"campsite_latitude": lat, "campsite_longitude": lng, "site_details_map": m}}


class FakeClient:
    def __init__(self, by_id):
        self.by_id, self.urls = by_id, []

    def get_json(self, url, headers=None):
        self.urls.append(url)
        r = self.by_id[url.rsplit("/", 1)[1]]
        if isinstance(r, Exception):
            raise r
        return r


def test_reads_amps_and_water():
    out = sample_site_details(FakeClient({"1": campsite("30", "Yes")}), {"A": ["1"]})
    assert out == [{"site_id": "1", "loop": "A", "amps": 30, "amps_status": "known", "amps_raw": "30",
                    "plug": "TT-30", "plug_status": "inferred", "water": True, "lat": 38.9, "lng": -120.0}]


def test_missing_amp_attribute_is_unknown():
    out = sample_site_details(FakeClient({"1": campsite(None)}), {"A": ["1"]})
    assert out[0]["amps"] is None and out[0]["amps_status"] == "unknown"
    assert out[0]["plug"] is None and out[0]["plug_status"] == "unknown"
    assert out[0]["water"] is False


def test_samples_at_most_per_loop():
    c = FakeClient({str(i): campsite("30") for i in range(1, 8)})
    out = sample_site_details(c, {"A": ["1", "2", "3", "4"], "B": ["5", "6", "7"]}, per_loop=3)
    assert [o["site_id"] for o in out] == ["1", "2", "3", "5", "6", "7"]


def test_runtime_error_skips_site():
    c = FakeClient({"1": RuntimeError("HTTP 500"), "2": campsite("50")})
    out = sample_site_details(c, {"A": ["1", "2"]})
    assert [o["site_id"] for o in out] == ["2"]


def test_blocked_propagates():
    with pytest.raises(Blocked):
        sample_site_details(FakeClient({"1": Blocked("x")}), {"A": ["1"]})


def test_missing_coordinates_are_none():
    out = sample_site_details(FakeClient({"1": campsite("30", lat=0, lng=0)}), {"A": ["1"]})
    assert out[0]["lat"] is None and out[0]["lng"] is None
