import pathlib
import subprocess


def test_site_playwright_suite():
    root = pathlib.Path(__file__).resolve().parent.parent
    r = subprocess.run(["node", "--test", "tests/site.test.cjs"], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
