"""Prints visit counts from GoatCounter. Needs GOATCOUNTER_API_KEY with the "Read statistics"
permission only. Prints totals, pages and referrers: nothing about individual visitors."""
import os
import sys
import time
from datetime import date, timedelta

import requests

key = (os.environ.get("GOATCOUNTER_API_KEY") or "").strip().strip("'\"").removeprefix("Bearer ").strip()
if not key:
    sys.exit("GOATCOUNTER_API_KEY isn't set in this repository's secrets yet.")
print("TRAFFIC key length", len(key), "plain letters and numbers:", key.isalnum())
code, days = os.environ.get("SITE_CODE") or "parkdaleweather", int(os.environ.get("DAYS") or 7)
start, end = date.today() - timedelta(days=days - 1), date.today()


def get(path, **params):
    for wait in (5, 20, 60, None):         # GoatCounter now and then answers 404 or 429, then works
        r = requests.get(f"https://{code}.goatcounter.com/api/v0/{path}", timeout=45,
                         headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                         params={"start": f"{start}T00:00:00Z", "end": f"{end + timedelta(days=1)}T23:59:59Z", **params})
        if r.status_code == 200 or wait is None:
            break
        time.sleep(wait)
    if r.status_code != 200:
        sys.exit(f"GoatCounter said {r.status_code}: {r.text[:200]}")
    return r.json()


print(f"TRAFFIC {code}, last {days} days ({start} to {end})")
total = get("stats/total")
print("TRAFFIC visitors:", total.get("total"))
for d in total.get("stats") or []:
    print("TRAFFIC  ", d.get("day"), d.get("daily"))
for h in get("stats/hits", limit=15).get("hits") or []:
    print("TRAFFIC page", h.get("path"), h.get("count"))
for page in ("toprefs", "systems", "sizes", "locations"):
    for s in (get(f"stats/{page}", limit=8).get("stats") or []):
        print(f"TRAFFIC {page}", s.get("name") or "(direct or unknown)", s.get("count"))
