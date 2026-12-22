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


# ---- location grid enumeration ----
import math
from plugcamper.ridb import in_california, california_grid, list_campgrounds_by_location


def miles(a, b):
    r = 3958.8
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def test_in_california_known_places():
    assert in_california(38.9344, -120.0408)      # Camp Richardson
    assert in_california(39.0382, -120.1234)      # Meeks Bay
    assert in_california(34.05, -118.25)          # Los Angeles
    assert in_california(32.72, -117.16)          # San Diego
    assert in_california(36.46, -116.87)          # Death Valley
    assert not in_california(39.53, -119.81)      # Reno
    assert not in_cal_vegas()
    assert not in_california(45.52, -122.68)      # Portland
    assert not in_california(35.19, -114.05)      # Kingman, AZ


def in_cal_vegas():
    return in_california(36.17, -115.14)


def test_grid_covers_known_campground_areas_within_25_miles():
    pts = california_grid()
    assert 80 <= len(pts) <= 300
    for place in [(38.9344, -120.0408), (39.0382, -120.1234), (36.46, -116.87), (32.72, -117.16),
                  (40.58, -122.39), (41.75, -124.2), (37.75, -119.59), (34.9, -115.5), (33.9, -116.5)]:
        assert min(miles(place, p) for p in pts) <= 25.0, place


def loc_fac(i, lat=38.9, lng=-120.05, typ="Campground", reservable=True, enabled=True):
    return {"FacilityID": str(i), "FacilityName": f"C{i}", "FacilityTypeDescription": typ,
            "FacilityLatitude": lat, "FacilityLongitude": lng, "Reservable": reservable, "Enabled": enabled}


class LocClient:
    def __init__(self, by_point, total_per_point=None):
        self.by_point, self.calls = by_point, []
        self.total_per_point = total_per_point or {}

    def get_json(self, url, headers=None):
        self.calls.append((url, headers))
        q = dict(p.split("=") for p in url.split("?")[1].split("&"))
        key = (float(q["latitude"]), float(q["longitude"]))
        items_all = self.by_point.get(key, [])
        offset = int(q["offset"])
        items = items_all[offset:offset + 50]
        return {"METADATA": {"RESULTS": {"TOTAL_COUNT": len(items_all)}}, "RECDATA": items}


def test_location_list_filters_dedupes_and_pages():
    a = [loc_fac(1), loc_fac(2, typ="Facility"), loc_fac(3, reservable=False), loc_fac(4, enabled=False),
         loc_fac(5, lat=39.53, lng=-119.81)]
    b = [loc_fac(1)] + [loc_fac(100 + i) for i in range(60)]
    c = LocClient({(38.9, -120.0): a, (39.5, -121.0): b})
    out = list_campgrounds_by_location(c, [(38.9, -120.0), (39.5, -121.0)])
    ids = [x["id"] for x in out]
    assert ids.count("1") == 1
    assert "2" not in ids and "3" not in ids and "4" not in ids and "5" not in ids
    assert len(ids) == 61
    url, headers = c.calls[0]
    assert "radius=25" in url and "limit=50" in url and headers == {"apikey": "placeholder"}
    assert sum("latitude=39.5" in u for u, _ in c.calls) == 2  # 61 items need two pages


def test_location_list_zero_coordinates_excluded():
    c = LocClient({(38.9, -120.0): [loc_fac(1, lat=0, lng=0)]})
    assert list_campgrounds_by_location(c, [(38.9, -120.0)]) == []


# ---- text query enumeration ----
from urllib.parse import unquote
from plugcamper.ridb import list_campgrounds_by_query


class QueryClient:
    def __init__(self, by_query):
        self.by_query, self.calls = by_query, []

    def get_json(self, url, headers=None):
        self.calls.append((url, headers))
        q = dict(p.split("=", 1) for p in url.split("?")[1].split("&"))
        items_all = self.by_query.get(unquote(q["query"]), [])
        offset = int(q["offset"])
        return {"METADATA": {"RESULTS": {"TOTAL_COUNT": len(items_all)}},
                "RECDATA": items_all[offset:offset + 50]}


def test_query_list_filters_dedupes_and_pages():
    a = [loc_fac(1), loc_fac(2, typ="Facility"), loc_fac(3, lat=45.5, lng=-122.6)]
    b = [loc_fac(1)] + [loc_fac(100 + i) for i in range(55)]
    c = QueryClient({"campground": a, "RV village": b})
    out = list_campgrounds_by_query(c, ["campground", "RV village"])
    ids = [x["id"] for x in out]
    assert ids.count("1") == 1 and "2" not in ids and "3" not in ids and len(ids) == 56
    url, headers = c.calls[0]
    assert url == "https://ridb.recreation.gov/api/v1/facilities?query=campground&limit=50&offset=0"
    assert headers == {"apikey": "placeholder"}
    assert any("query=RV%20village" in u for u, _ in c.calls)
    assert sum("query=RV%20village" in u for u, _ in c.calls) == 2


def test_query_list_empty_results():
    assert list_campgrounds_by_query(QueryClient({}), ["nothing"]) == []
