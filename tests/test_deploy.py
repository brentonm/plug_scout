import os
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "deploy" / "plugscout_sync.sh"


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


def make_remote(tmp_path):
    work = tmp_path / "work"
    (work / "scripts").mkdir(parents=True)
    (work / "data").mkdir()
    shutil.copy(ROOT / "scripts" / "build_bundle.py", work / "scripts")
    shutil.copytree(ROOT / "site", work / "site")
    shutil.copy(ROOT / "tests" / "fixtures" / "campgrounds_small.json", work / "data" / "campgrounds.json")
    git(work, "init", "-q", "-b", "main")
    git(work, "add", "-A")
    git(work, "commit", "-qm", "first")
    bare = tmp_path / "origin.git"
    git(tmp_path, "clone", "-q", "--bare", str(work), str(bare))
    clone = tmp_path / "server_clone"
    git(tmp_path, "clone", "-q", str(bare), str(clone))
    return work, bare, clone


def run_sync(tmp_path, clone):
    env = {**os.environ, "PLUGSCOUT_REPO": str(clone), "PLUGSCOUT_WEBROOT": str(tmp_path / "www" / "plugscout"),
           "PLUGSCOUT_LOGDIR": str(tmp_path / "logs"), "PLUGSCOUT_PYTHON": "python3"}
    (tmp_path / "www").mkdir(exist_ok=True)
    subprocess.run(["bash", str(SCRIPT)], env=env, check=False)
    return (tmp_path / "logs" / "sync.log").read_text()


def test_first_run_deploys_site_and_data(tmp_path):
    _, _, clone = make_remote(tmp_path)
    log = run_sync(tmp_path, clone)
    web = tmp_path / "www" / "plugscout"
    assert "deployed" in log
    assert (web / "index.html").exists() and (web / "data" / "campgrounds.json").exists()
    assert not (tmp_path / "www" / "plugscout.new").exists() and not (tmp_path / "www" / "plugscout.old").exists()


def test_second_run_without_changes_does_nothing(tmp_path):
    _, _, clone = make_remote(tmp_path)
    run_sync(tmp_path, clone)
    marker = tmp_path / "www" / "plugscout" / "marker.txt"
    marker.write_text("x")
    log = run_sync(tmp_path, clone)
    assert "up to date" in log and marker.exists()


def test_new_commit_on_main_is_picked_up(tmp_path):
    work, bare, clone = make_remote(tmp_path)
    run_sync(tmp_path, clone)
    (work / "site" / "style.css").write_text("/* v2 */\n")
    git(work, "commit", "-qam", "second")
    git(work, "push", "-q", str(bare), "main")
    log = run_sync(tmp_path, clone)
    assert "deployed" in log
    assert (tmp_path / "www" / "plugscout" / "style.css").read_text() == "/* v2 */\n"


def test_failed_build_keeps_the_live_site(tmp_path):
    work, bare, clone = make_remote(tmp_path)
    run_sync(tmp_path, clone)
    (work / "data" / "campgrounds.json").write_text("not json")
    git(work, "commit", "-qam", "broken data")
    git(work, "push", "-q", str(bare), "main")
    log = run_sync(tmp_path, clone)
    assert "build failed" in log
    web = tmp_path / "www" / "plugscout"
    assert (web / "index.html").exists() and not (tmp_path / "www" / "plugscout.new").exists()
