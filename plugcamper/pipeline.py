import argparse
import json
import os
from datetime import date

from plugcamper.chargers import nearby_chargers
from plugcamper.client import Blocked, Client
from plugcamper.details import sample_site_details
from plugcamper.index import index_campground
from plugcamper.limiter import DailyCapReached, Limiter
from plugcamper.ridb import list_campgrounds

STAGES = ("enumerate", "index", "details", "chargers")


def month_start(today):
    m = today.month + 2
    year, month = today.year + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{year:04d}-{month:02d}-01"


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"generated": None, "enumerated": False, "campgrounds": []}


def _save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def _charger_point(c):
    if c.get("lat") is not None and c.get("lng") is not None:
        return c["lat"], c["lng"]
    for s in c.get("sites", []):
        if s.get("lat") is not None and s.get("lng") is not None:
            return s["lat"], s["lng"]
    return None


def run(data_dir, client, today, stages=STAGES):
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, "campgrounds.json")
    data = _load(path)
    data["generated"] = today.isoformat()
    try:
        if "enumerate" in stages and not data["enumerated"]:
            data["campgrounds"] = [dict(c, types=None, electric_sites=0, site_ids_by_loop={},
                                        sites=[], chargers=[], stages_done=[])
                                   for c in list_campgrounds(client)]
            data["enumerated"] = True
            _save(path, data)
        if "index" in stages:
            for c in data["campgrounds"]:
                if "index" in c["stages_done"]:
                    continue
                r = index_campground(client, c["id"], month_start(today))
                c.update(types=r["types"], electric_sites=r["electric_sites"],
                         site_ids_by_loop=r["site_ids_by_loop"])
                c["stages_done"].append("index")
                _save(path, data)
        if "details" in stages:
            for c in data["campgrounds"]:
                if "details" in c["stages_done"] or c["electric_sites"] == 0:
                    continue
                c["sites"] = sample_site_details(client, c["site_ids_by_loop"])
                c["stages_done"].append("details")
                _save(path, data)
        if "chargers" in stages:
            for c in data["campgrounds"]:
                if "chargers" in c["stages_done"] or c["electric_sites"] == 0:
                    continue
                point = _charger_point(c)
                c["chargers"] = nearby_chargers(client, *point) if point else []
                c["stages_done"].append("chargers")
                _save(path, data)
    except Blocked:
        _save(path, data)
        return {"stopped": "blocked", "campgrounds": len(data["campgrounds"])}
    except DailyCapReached:
        _save(path, data)
        return {"stopped": "daily_cap", "campgrounds": len(data["campgrounds"])}
    _save(path, data)
    return {"stopped": None, "campgrounds": len(data["campgrounds"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    args = ap.parse_args()
    os.makedirs(args.data, exist_ok=True)
    client = Client(os.path.join(args.data, "cache"), Limiter(os.path.join(args.data, "state.json")))
    print(run(args.data, client, date.today()))


if __name__ == "__main__":
    main()
