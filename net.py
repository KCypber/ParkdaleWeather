"""Patience for busy data services. Many projects share GitHub's addresses, so a free weather
service will sometimes say "too many requests" or time out. Wait and ask again before giving up.
"""
import time

import requests

WAITS = (20, 65)                  # seconds before the second and third tries
BUSY = {429, 500, 502, 503, 504}
_get = requests.get


def patient_get(url, **kw):
    for wait in (*WAITS, None):
        try:
            r = _get(url, **kw)
            if r.status_code not in BUSY or wait is None:
                return r
            why = r.status_code
        except (requests.ConnectionError, requests.Timeout) as e:
            if wait is None:
                raise
            why = type(e).__name__
        print(f"{url.split('/')[2]} is busy ({why}); trying again in {wait}s.")
        time.sleep(wait)


def install():
    requests.get = patient_get
