import pytest
from plugcamper.amps import parse_amps, infer_plug


@pytest.mark.parametrize("raw,amps", [
    ("30", 30), ("30 /30", 30), ("50 /30/50", 50), ("50", 50),
    ("N/A", None), ("", None), (None, None), ("yes", None),
])
def test_parse_amps(raw, amps):
    r = parse_amps(raw)
    assert r["amps"] == amps
    assert r["status"] == ("known" if amps else "unknown")
    assert r["raw"] == raw


@pytest.mark.parametrize("amps,plug", [(30, "TT-30"), (50, "14-50"), (20, "5-20")])
def test_infer_plug_known(amps, plug):
    assert infer_plug(amps) == {"plug": plug, "status": "inferred"}


@pytest.mark.parametrize("amps", [15, 25, None])
def test_infer_plug_unknown(amps):
    assert infer_plug(amps) == {"plug": None, "status": "unknown"}
