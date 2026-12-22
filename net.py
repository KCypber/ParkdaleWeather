"""Patience for busy data services. Many projects share GitHub's addresses, so a free weather
service will sometimes say "too many requests" or time out. Wait and ask again before giving up.
"""
import time

import requests

WAITS = (20, 65)                  # seconds before the second and third tries
BUSY = {429, 500, 502, 503, 504}
_get = requests.get
_down = set()                     # servers that already failed a full round of tries this run


def patient_get(url, **kw):
    host = url.split("/")[2]
    t = kw.get("timeout")
    if isinstance(t, (int, float)):       # a server that won't even pick up gets 15 seconds, not 60
        kw["timeout"] = (min(15, t), t)
    for wait in ((None,) if host in _down else (*WAITS, None)):
        try:
            r = _get(url, **kw)
            if r.status_code not in BUSY or wait is None:
                (_down.discard if r.status_code not in BUSY else _down.add)(host)
                return r
            why = r.status_code
        except (requests.ConnectionError, requests.Timeout) as e:
            if wait is None:
                _down.add(host)
                raise
            why = type(e).__name__
        print(f"{host} is busy ({why}); trying again in {wait}s.")
        time.sleep(wait)


def install():
    requests.get = patient_get
