import argparse
import json
import os
from datetime import date

from plugcamper.chargers import nearby_chargers
from plugcamper.client import Blocked, Client
from plugcamper.campsites import fetch_campsites
from plugcamper.limiter import DailyCapReached, Limiter
from plugcamper.ridb import (DEFAULT_QUERIES, california_grid, list_campgrounds,
                             list_campgrounds_by_location, list_campgrounds_by_query)

STAGES = ("enumerate", "grid", "query", "campsites", "chargers")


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


def run(data_dir, client, today, stages=STAGES, grid_points=None, queries=None):
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, "campgrounds.json")
    data = _load(path)
    data["generated"] = today.isoformat()
    try:
        if "enumerate" in stages and not data["enumerated"]:
            data["campgrounds"] = [dict(c, types=None, electric_sites=0, amps_counts={},
                                        sites=[], chargers=[], stages_done=[])
                                   for c in list_campgrounds(client)]
            data["enumerated"] = True
            _save(path, data)
        if "grid" in stages and not data.get("grid_enumerated"):
            have = {c["id"] for c in data["campgrounds"]}
            points = california_grid() if grid_points is None else grid_points
            for c in list_campgrounds_by_location(client, points):
                if c["id"] not in have:
                    data["campgrounds"].append(dict(c, types=None, electric_sites=0, amps_counts={},
                                                    sites=[], chargers=[], stages_done=[]))
            data["grid_enumerated"] = True
            _save(path, data)
        if "query" in stages:
            wanted = list(DEFAULT_QUERIES if queries is None else queries)
            pending = [q for q in wanted if q not in data.setdefault("queries_done", [])]
            if pending:
                have = {c["id"] for c in data["campgrounds"]}
                for c in list_campgrounds_by_query(client, pending):
                    if c["id"] not in have:
                        data["campgrounds"].append(dict(c, types=None, electric_sites=0, amps_counts={},
                                                        sites=[], chargers=[], stages_done=[]))
                data["queries_done"].extend(pending)
                _save(path, data)
        if "campsites" in stages:
            for c in data["campgrounds"]:
                if "campsites" in c["stages_done"]:
                    continue
                r = fetch_campsites(client, c["id"])
                c.update(types=r["types"], electric_sites=r["electric_sites"],
                         amps_counts=r["amps_counts"], sites=r["sites"])
                c["stages_done"].append("campsites")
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


def parse_args(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--min-interval", type=float, default=5.0)
    ap.add_argument("--daily-cap", type=int, default=300)
    return ap.parse_args(argv)


def main():
    args = parse_args()
    os.makedirs(args.data, exist_ok=True)
    limiter = Limiter(os.path.join(args.data, "state.json"),
                      min_interval=args.min_interval, daily_cap=args.daily_cap)
    client = Client(os.path.join(args.data, "cache"), limiter)
    print(run(args.data, client, date.today()))


if __name__ == "__main__":
    main()
