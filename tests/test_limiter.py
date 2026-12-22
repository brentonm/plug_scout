import pytest
from plugcamper.limiter import Limiter, DailyCapReached


class FakeTime:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def clock(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now += s


def make(tmp_path, ft, **kw):
    return Limiter(str(tmp_path / "state.json"), clock=ft.clock, sleep=ft.sleep, **kw)


def test_sleeps_to_enforce_interval(tmp_path):
    ft = FakeTime()
    lim = make(tmp_path, ft)
    lim.wait()
    ft.now += 1.0
    lim.wait()
    assert ft.slept == [4.0]


def test_raises_at_daily_cap(tmp_path):
    ft = FakeTime()
    lim = make(tmp_path, ft, daily_cap=2)
    lim.wait()
    lim.wait()
    with pytest.raises(DailyCapReached):
        lim.wait()


def test_count_survives_new_instance(tmp_path):
    ft = FakeTime()
    make(tmp_path, ft, daily_cap=2).wait()
    lim2 = make(tmp_path, ft, daily_cap=2)
    lim2.wait()
    with pytest.raises(DailyCapReached):
        lim2.wait()


def test_count_resets_on_new_day(tmp_path):
    ft = FakeTime()
    day = {"d": "2026-12-21"}
    lim = Limiter(str(tmp_path / "state.json"), daily_cap=1, clock=ft.clock,
                  sleep=ft.sleep, today=lambda: day["d"])
    lim.wait()
    day["d"] = "2026-12-22"
    lim.wait()


def test_corrupt_state_file_starts_fresh(tmp_path):
    (tmp_path / "state.json").write_text("{not json")
    ft = FakeTime()
    make(tmp_path, ft).wait()


def test_block_persists_until_next_day(tmp_path):
    ft = FakeTime()
    day = {"d": "2026-12-21"}
    path = str(tmp_path / "state.json")
    lim = Limiter(path, clock=ft.clock, sleep=ft.sleep, today=lambda: day["d"])
    lim.wait()
    lim.record_block()
    again = Limiter(path, clock=ft.clock, sleep=ft.sleep, today=lambda: day["d"])
    with pytest.raises(DailyCapReached):
        again.wait()
    day["d"] = "2026-12-22"
    again.wait()
