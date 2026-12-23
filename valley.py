"""No longer used by the site (see blend.py); kept for tools/frost_*.py.

Our first low for tonight at Parkdale.

Takes one forecast model, the European center's AI model (ECMWF AIFS), and removes however far
off it has been, on average, against the Parkdale station over the last month.

Tested a day ahead against the weather service's own zone forecast for the upper valley,
average miss in degrees (ours / theirs):
  spring 2025, 78 nights: 3.3 / 4.4      winter 2025-26, 105 nights: 2.9 / 3.2
  spring 2026, 78 nights: 3.2 / 4.8      fall 2026, 81 nights:        2.8 / 3.8
Highs and later nights stay with the weather service: not tested yet.

"Low" here means the coldest it gets from midnight to 10am at the station.
"""
import re
from datetime import date, datetime, timedelta

import requests

import config

LIVE = "https://api.open-meteo.com/v1/forecast"
PAST = "https://previous-runs-api.open-meteo.com/v1/forecast"
NBM = "ncep_nbm_conus"
MODELS = ["ecmwf_ifs", "gfs_global", "gem_seamless", "ncep_hrrr_conus", NBM]    # used by tools/
OUR_MODEL = "ecmwf_aifs025_single"
NAME = "Parkdale Weather (ours)"
HISTORY_DAYS = 30        # how far back each model's habit is measured
MIN_HISTORY = 14         # nights needed before a model's correction is trusted
MAX_CHANGE = 12          # further than this from the weather service: something's wrong, use theirs


def _get(url, **params):
    err = None
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60, params={
                "latitude": config.STATION_LATLON[0], "longitude": config.STATION_LATLON[1], "temperature_unit": "fahrenheit",
                "timezone": "America/Los_Angeles", **params})
            r.raise_for_status()
            return r.json()["hourly"]
        except Exception as e:
            err = e
    raise err


def morning_lows(times, values):
    """{date: coldest value from midnight to 9am}, only for mornings with every hour present."""
    by = {}
    for t, v in zip(times, values):
        if v is not None and int(t[11:13]) <= 9:
            by.setdefault(date.fromisoformat(t[:10]), []).append(v)
    return {d: min(v) for d, v in by.items() if len(v) == 10}


def habit(said, measured, before):
    """Average (forecast - measured) over the month up to `before`, or None if too few nights."""
    e = [said[d] - measured[d] for d in said
         if d in measured and before - timedelta(days=HISTORY_DAYS) <= d < before]
    return sum(e) / len(e) if len(e) >= MIN_HISTORY else None


def lows(today):
    """{today: our low for tonight}, or {} if there isn't enough to go on."""
    import agrimet
    measured = agrimet.morning_lows(35)
    h = _get(PAST, models=OUR_MODEL, past_days=40, forecast_days=1, hourly="temperature_2m_previous_day1")
    off = habit(morning_lows(h["time"], h["temperature_2m_previous_day1"]), measured, today + timedelta(days=1))
    h = _get(LIVE, models=OUR_MODEL, hourly="temperature_2m", forecast_days=2)
    raw = morning_lows(h["time"], h["temperature_2m"]).get(today + timedelta(days=1))
    if off is None or raw is None:
        print(f"Our low: not enough to go on (model {raw}, correction {off}).")
        return {}
    print(f"Our low: model says {raw:.1f}, it has been {off:+.1f} off lately, so {raw - off:.1f}.")
    return {today: round(raw - off)}


def apply(forecast, ours):
    """Put our lows into the night periods, keeping the weather service's as "nws_temp"."""
    used = {}
    for p in forecast["periods"]:
        if p["is_daytime"] or not p.get("start"):
            continue
        t = datetime.fromisoformat(p["start"])
        v = ours.get(t.date()) if t.hour >= 12 else None
        if v is None:
            continue
        if abs(v - p["temp"]) > MAX_CHANGE:
            print(f"Valley correction: {t.date()} skipped, {v} vs weather service {p['temp']}.")
            continue
        p["nws_temp"], p["temp"] = p["temp"], v
        p["detail"] = re.sub(r"(low (?:around|near) )-?\d+", rf"\g<1>{v}", p.get("detail") or "", flags=re.I)
        used[t.date()] = (v, p["nws_temp"])
    if used:
        forecast.pop("overnight_low_hourly", None)      # the weather service's; would contradict ours
        forecast["lows_by"] = NAME
    print("Our lows (weather service in brackets):",
          ", ".join(f"{d:%a} {a} ({b})" for d, (a, b) in sorted(used.items())) or "none, using theirs")
    return used
