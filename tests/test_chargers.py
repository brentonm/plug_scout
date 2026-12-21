from plugcamper.chargers import nearby_chargers


def st(**kw):
    d = {"station_name": "Zephyr Cove", "latitude": 38.98, "longitude": -119.94, "distance": 3.2,
         "ev_connector_types": ["TESLA"], "ev_dc_fast_num": 8, "ev_level2_evse_num": None,
         "ev_network": "Tesla", "access_code": "public"}
    d.update(kw)
    return d


class FakeClient:
    def __init__(self, stations):
        self.stations, self.calls = stations, []

    def get_json(self, url, headers=None):
        self.calls.append((url, headers))
        return {"fuel_stations": self.stations}


def test_maps_fields():
    out = nearby_chargers(FakeClient([st()]), 39.0, -120.0)
    assert out == [{"name": "Zephyr Cove", "lat": 38.98, "lng": -119.94, "miles": 3.2, "network": "Tesla",
                    "connectors": ["TESLA"], "dc_fast_ports": 8, "level2_ports": 0, "access": "public"}]


def test_null_ports_become_zero():
    out = nearby_chargers(FakeClient([st(ev_dc_fast_num=None, ev_level2_evse_num=None)]), 39.0, -120.0)
    assert out[0]["dc_fast_ports"] == 0 and out[0]["level2_ports"] == 0


def test_non_public_filtered():
    out = nearby_chargers(FakeClient([st(), st(station_name="Private", access_code="private")]), 39.0, -120.0)
    assert [o["name"] for o in out] == ["Zephyr Cove"]


def test_sends_api_key_header_and_params():
    c = FakeClient([])
    nearby_chargers(c, 39.0, -120.0, radius_miles=10, limit=10)
    url, headers = c.calls[0]
    assert url.startswith("https://developer.nlr.gov/api/alt-fuel-stations/v1/nearest.json?")
    for part in ("latitude=39.0", "longitude=-120.0", "radius=10", "fuel_type=ELEC", "limit=10"):
        assert part in url
    assert headers == {"X-Api-Key": "placeholder"}


def test_missing_connectors_is_empty_list():
    out = nearby_chargers(FakeClient([st(ev_connector_types=None)]), 39.0, -120.0)
    assert out[0]["connectors"] == []
