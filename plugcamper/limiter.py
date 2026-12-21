import json
import time
from datetime import date


class DailyCapReached(Exception):
    pass


class Limiter:
    def __init__(self, state_path, min_interval=5.0, daily_cap=300,
                 clock=time.time, sleep=time.sleep,
                 today=lambda: date.today().isoformat()):
        self.state_path = state_path
        self.min_interval = min_interval
        self.daily_cap = daily_cap
        self.clock = clock
        self.sleep = sleep
        self.today = today
        self._last = None

    def _load(self):
        try:
            with open(self.state_path) as f:
                s = json.load(f)
            return s["date"], int(s["count"]), s.get("blocked_date")
        except (OSError, ValueError, KeyError, TypeError):
            return None, 0, None

    def _save(self, day, count, blocked_date=None):
        with open(self.state_path, "w") as f:
            json.dump({"date": day, "count": count, "blocked_date": blocked_date}, f)

    def record_block(self):
        day = self.today()
        saved_day, count, _ = self._load()
        self._save(day, count if saved_day == day else 0, blocked_date=day)

    def wait(self):
        day = self.today()
        saved_day, count, blocked_date = self._load()
        if blocked_date == day:
            raise DailyCapReached(f"blocked earlier on {day}; resume tomorrow")
        if saved_day != day:
            count = 0
        if count >= self.daily_cap:
            raise DailyCapReached(f"{count} requests already made on {day}")
        if self._last is not None:
            gap = self.clock() - self._last
            if gap < self.min_interval:
                self.sleep(self.min_interval - gap)
        self._last = self.clock()
        self._save(day, count + 1)
