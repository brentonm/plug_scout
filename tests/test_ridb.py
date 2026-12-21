from plugcamper.ridb import list_campgrounds


def fac(i, **kw):
    d = {"FacilityID": str(i), "FacilityName": f"C{i}", "FacilityLatitude": 38.0 + i,
         "FacilityLongitude": -120.0, "Reservable": True, "Enabled": True}
    d.update(kw)
    return d


class FakeClient:
    def __init__(self, pages, total):
        self.pages, self.total, self.calls = pages, total, []

    def get_json(self, url, headers=None):
        self.calls.append((url, headers))
        offset = int(url.split("offset=")[1])
        items = self.pages.get(offset, [])
        return {"METADATA": {"RESULTS": {"CURRENT_COUNT": len(items), "TOTAL_COUNT": self.total}},
                "RECDATA": items}


def test_pages_until_total_count():
    c = FakeClient({0: [fac(1), fac(2)], 2: [fac(3)]}, total=3)
    out = list_campgrounds(c)
    assert [x["id"] for x in out] == ["1", "2", "3"]
    assert len(c.calls) == 2


def test_filters_unreservable_and_disabled():
    c = FakeClient({0: [fac(1), fac(2, Reservable=False), fac(3, Enabled=False)]}, total=3)
    assert [x["id"] for x in list_campgrounds(c)] == ["1"]


def test_zero_coordinates_become_none():
    c = FakeClient({0: [fac(1, FacilityLatitude=0, FacilityLongitude=0), fac(2, FacilityLatitude=None)]}, total=2)
    out = list_campgrounds(c)
    assert out[0]["lat"] is None and out[0]["lng"] is None
    assert out[1]["lat"] is None


def test_sends_apikey_header_and_params():
    c = FakeClient({0: [fac(1)]}, total=1)
    list_campgrounds(c)
    url, headers = c.calls[0]
    assert "state=CA" in url and "activity=CAMPING" in url and "limit=50" in url
    assert headers == {"apikey": "placeholder"}


def test_empty_page_before_total_stops():
    c = FakeClient({}, total=5)
    assert list_campgrounds(c) == []
