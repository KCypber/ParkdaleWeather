"""Historical weather records for Parkdale, from 1912.

NOAA's volunteer observers in Parkdale kept daily records at three spots, one after the
other, until 2013. The AgriMet station carries on from there. They sit within a couple of
miles and a few hundred feet of each other, so the oldest records are a good guide, not a
perfect match. Boiled down to daily and all-time records, saved to docs/records.json and
refreshed once a week.
"""

import json
import os
from collections import defaultdict
from datetime import date, datetime, timedelta

import requests

import config

DATA_URL = "https://www.ncei.noaa.gov/access/services/data/v1"
RECORDS_FILE = os.path.join(config.SITE_DIR, "records.json")
NORMALS_YEARS = (1991, 2020)            # the official 30-year "normal" period


# ---------- download ----------

def download_daily(start_year=1910):
    """All daily observations for the stations, oldest first, in °F and inches."""
    today = date.today()
    rows = []
    # NOAA prefers requests of a few decades at a time.
    for y0 in range(start_year, today.year + 1, 25):
        y1 = min(y0 + 24, today.year)
        r = requests.get(DATA_URL, params={
            "dataset": "daily-summaries",
            "stations": config.RECORDS_STATION_ID,
            "dataTypes": "TMAX,TMIN,PRCP,SNOW",
            "startDate": f"{y0}-01-01", "endDate": f"{y1}-12-31",
            "units": "standard", "format": "json",
        }, headers={"User-Agent": config.USER_AGENT}, timeout=120)
        r.raise_for_status()
        rows += r.json()
    rows.sort(key=lambda r: r["DATE"])
    try:
        import agrimet
        after = date.fromisoformat(rows[-1]["DATE"][:10]) + timedelta(days=1)
        rows += agrimet.history(after)
    except Exception as e:
        print(f"AgriMet history unavailable ({e}); records end with NOAA's.")
    return rows


# ---------- crunch ----------

def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _better(cur, value, year, higher=True):
    """Keep the record value; on a tie, remember every year it happened."""
    if value is None:
        return cur
    if cur is None or (value > cur["value"] if higher else value < cur["value"]):
        return {"value": value, "years": [year]}
    if value == cur["value"] and year not in cur["years"]:
        cur["years"].append(year)
    return cur


def build(rows):
    days = defaultdict(lambda: {"high": None, "low": None, "wettest": None,
                                "snowiest": None, "highs": [], "lows": []})
    all_time = {"hottest": None, "coldest": None, "wettest_day": None, "snowiest_day": None}
    first = last = None

    for r in rows:
        d = datetime.strptime(r["DATE"][:10], "%Y-%m-%d").date()
        key = f"{d:%m-%d}"
        tmax, tmin = _num(r.get("TMAX")), _num(r.get("TMIN"))
        prcp, snow = _num(r.get("PRCP")), _num(r.get("SNOW"))
        if tmax is None and tmin is None and prcp is None and snow is None:
            continue
        first, last = first or d, d
        day = days[key]

        day["high"] = _better(day["high"], tmax, d.year, higher=True)
        day["low"] = _better(day["low"], tmin, d.year, higher=False)
        if prcp:
            day["wettest"] = _better(day["wettest"], prcp, d.year)
        if snow:
            day["snowiest"] = _better(day["snowiest"], snow, d.year)
        if NORMALS_YEARS[0] <= d.year <= NORMALS_YEARS[1]:
            if tmax is not None:
                day["highs"].append(tmax)
            if tmin is not None:
                day["lows"].append(tmin)

        for name, val, hi in (("hottest", tmax, True), ("coldest", tmin, False),
                              ("wettest_day", prcp or None, True),
                              ("snowiest_day", snow or None, True)):
            if val is None:
                continue
            cur = all_time[name]
            if cur is None or (val > cur["value"] if hi else val < cur["value"]):
                all_time[name] = {"value": val, "dates": [d.isoformat()]}
            elif val == cur["value"]:
                cur["dates"].append(d.isoformat())

    out_days = {}
    for key in sorted(days):
        day = days[key]
        out_days[key] = {
            "record_high": day["high"], "record_low": day["low"],
            "wettest": day["wettest"], "snowiest": day["snowiest"],
            "typical_high": round(sum(day["highs"]) / len(day["highs"])) if day["highs"] else None,
            "typical_low": round(sum(day["lows"]) / len(day["lows"])) if day["lows"] else None,
        }

    return {
        "station": config.RECORDS_STATION_NAME,
        "station_id": config.RECORDS_STATION_ID,
        "since": first.isoformat() if first else None,
        "through": last.isoformat() if last else None,
        "updated": date.today().isoformat(),
        "all_time": all_time,
        "days": out_days,
    }


# ---------- load / refresh ----------

def load(refresh_after_days=7):
    """Returns records, re-downloading if the saved copy is missing or a week old.
    If NOAA is down, the saved copy is used; if there is none, returns None."""
    saved = None
    if os.path.exists(RECORDS_FILE):
        saved = json.load(open(RECORDS_FILE))
        age = date.today() - date.fromisoformat(saved["updated"])
        if age < timedelta(days=refresh_after_days):
            return saved
    try:
        fresh = build(download_daily())
        if fresh["days"]:
            os.makedirs(config.SITE_DIR, exist_ok=True)
            json.dump(fresh, open(RECORDS_FILE, "w"), indent=1)
            return fresh
    except Exception as e:
        print(f"Couldn't refresh records ({e}); using saved copy.")
    return saved


# ---------- today ----------

def on_this_day(recs, day, forecast=None):
    """The records for one date, plus a flag if today's forecast threatens one."""
    if not recs:
        return None
    entry = recs["days"].get(f"{day:%m-%d}")
    if not entry:
        return None
    info = {"date": f"{day:%B %-d}", "records_since": recs["since"][:4], **entry,
            "record_watch": []}
    if forecast:
        periods = forecast["periods"]
        hi = next((p["temp"] for p in periods if p.get("is_daytime")), None)
        lo = next((p["temp"] for p in periods if p.get("is_daytime") is False), None)
        rh, rl = entry["record_high"], entry["record_low"]
        if hi is not None and rh and hi >= rh["value"] - 2:
            info["record_watch"].append(
                f"Forecast high {hi:.0f}°F is near or above the record high of "
                f"{rh['value']:.0f}°F ({', '.join(map(str, rh['years']))})")
        if lo is not None and rl and lo <= rl["value"] + 2:
            info["record_watch"].append(
                f"Forecast low {lo:.0f}°F is near or below the record low of "
                f"{rl['value']:.0f}°F ({', '.join(map(str, rl['years']))})")
    return info
