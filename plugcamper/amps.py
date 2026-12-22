import re

_PLUGS = {20: "5-20", 30: "TT-30", 50: "14-50"}


def parse_amps(raw):
    nums = [int(n) for n in re.findall(r"\d+", raw)] if isinstance(raw, str) else []
    if not nums:
        return {"amps": None, "status": "unknown", "raw": raw}
    return {"amps": max(nums), "status": "known", "raw": raw}


def infer_plug(amps):
    plug = _PLUGS.get(amps)
    return {"plug": plug, "status": "inferred" if plug else "unknown"}
