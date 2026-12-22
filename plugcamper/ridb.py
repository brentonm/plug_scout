BASE = "https://ridb.recreation.gov/api/v1/facilities?state=CA&activity=CAMPING&limit=50&offset={offset}"
HEADERS = {"apikey": "placeholder"}


def _coord(v):
    return float(v) if v else None


def list_campgrounds(client):
    out, offset = [], 0
    while True:
        page = client.get_json(BASE.format(offset=offset), headers=HEADERS)
        items = page.get("RECDATA", [])
        total = page["METADATA"]["RESULTS"]["TOTAL_COUNT"]
        for f in items:
            if f.get("Reservable") and f.get("Enabled"):
                lat, lng = _coord(f.get("FacilityLatitude")), _coord(f.get("FacilityLongitude"))
                if lat is None or lng is None:
                    lat = lng = None
                out.append({"id": str(f["FacilityID"]), "name": f["FacilityName"], "lat": lat, "lng": lng})
        offset += len(items)
        if not items or offset >= total:
            return out


# ---- location grid enumeration (finds campgrounds RIDB does not tag with state or activity) ----
import math
from urllib.parse import quote

LOC_URL = ("https://ridb.recreation.gov/api/v1/facilities"
           "?latitude={lat}&longitude={lng}&radius=25&limit=50&offset={offset}")

# Coarse California outline (lat, lng). The coast is drawn generously into the ocean on purpose.
CA_OUTLINE = [(42.0, -124.8), (42.0, -120.0), (39.0, -120.0), (35.0, -114.63), (34.3, -114.13),
              (32.72, -114.72), (32.4, -117.5), (34.4, -121.0), (37.0, -123.5), (40.0, -124.8)]


def in_california(lat, lng):
    inside = False
    n = len(CA_OUTLINE)
    for i in range(n):
        y1, x1 = CA_OUTLINE[i]
        y2, x2 = CA_OUTLINE[(i + 1) % n]
        if (y1 > lat) != (y2 > lat) and lng < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def california_grid(spacing_miles=38.0):
    """Staggered grid of search centres covering California, each within 25 miles of every nearby point."""
    pts, row, lat = [], 0, 32.4
    dlat = spacing_miles / 69.17
    while lat <= 42.3:
        dlng = spacing_miles / (69.17 * math.cos(math.radians(lat)))
        lng = -124.9 + (dlng / 2 if row % 2 else 0)
        while lng <= -114.0:
            near = any(in_california(lat + a, lng + b) for a in (-0.3, 0, 0.3) for b in (-0.3, 0, 0.3))
            if near:
                pts.append((round(lat, 3), round(lng, 3)))
            lng += dlng
        lat += dlat
        row += 1
    return pts


def _keep(f):
    """A reservable, enabled California campground as a record, or None."""
    if not (f.get("FacilityTypeDescription") == "Campground" and f.get("Reservable") and f.get("Enabled")):
        return None
    lat, lng = _coord(f.get("FacilityLatitude")), _coord(f.get("FacilityLongitude"))
    if lat is None or lng is None or not in_california(lat, lng):
        return None
    return {"id": str(f["FacilityID"]), "name": f["FacilityName"], "lat": lat, "lng": lng}


def _walk(client, url_for_offset, found):
    offset = 0
    while True:
        page = client.get_json(url_for_offset(offset), headers=HEADERS)
        items = page.get("RECDATA", [])
        total = page["METADATA"]["RESULTS"]["TOTAL_COUNT"]
        for f in items:
            rec = _keep(f)
            if rec:
                found.setdefault(rec["id"], rec)
        offset += len(items)
        if not items or offset >= total:
            return


def list_campgrounds_by_location(client, points):
    found = {}
    for lat, lng in points:
        _walk(client, lambda o, lat=lat, lng=lng: LOC_URL.format(lat=lat, lng=lng, offset=o), found)
    return list(found.values())


QUERY_URL = "https://ridb.recreation.gov/api/v1/facilities?query={q}&limit=50&offset={offset}"
DEFAULT_QUERIES = ("campground", "resort", "rv")


def list_campgrounds_by_query(client, queries):
    found = {}
    for q in queries:
        _walk(client, lambda o, q=q: QUERY_URL.format(q=quote(q), offset=o), found)
    return list(found.values())
