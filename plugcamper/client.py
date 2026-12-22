import hashlib
import json
import os
import urllib.error
import urllib.request

USER_AGENT = "Mozilla/5.0 (personal research)"


class Blocked(Exception):
    pass


class Client:
    def __init__(self, cache_dir, limiter, opener=urllib.request.urlopen):
        self.cache_dir = cache_dir
        self.limiter = limiter
        self.opener = opener
        os.makedirs(cache_dir, exist_ok=True)

    def _path(self, url):
        return os.path.join(self.cache_dir, hashlib.sha256(url.encode()).hexdigest() + ".json")

    def get_json(self, url, headers=None):
        path = self._path(url)
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
        self.limiter.wait()
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
        try:
            with self.opener(req, timeout=30) as resp:
                body = resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                record = getattr(self.limiter, "record_block", None)
                if record:
                    record()
                raise Blocked(f"HTTP {e.code} for {url}")
            raise RuntimeError(f"HTTP {e.code} for {url}")
        data = json.loads(body)
        with open(path, "w") as f:
            json.dump(data, f)
        return data
