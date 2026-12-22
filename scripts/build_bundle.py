"""Assemble the static page and its data into one folder ready to host.

usage: python3 scripts/build_bundle.py OUT_DIR [--data data/campgrounds.json]
The data file is written as a JSON array with one campground per line.
"""
import argparse
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--data", default=str(ROOT / "data" / "campgrounds.json"))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "site", out)
    campgrounds = json.loads(pathlib.Path(args.data).read_text())["campgrounds"]
    (out / "data").mkdir()
    with open(out / "data" / "campgrounds.json", "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(c, separators=(",", ":")) for c in campgrounds) + "\n]\n")
    print(f"bundle written to {out} ({len(campgrounds)} campgrounds)")


if __name__ == "__main__":
    main()
