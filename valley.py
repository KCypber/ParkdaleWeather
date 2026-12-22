"""The valley correction: our own low for tonight.

Cold air pools on the valley floor and most big models miss it, running several degrees too
warm. Our number is half the National Blend of Models (already tuned to local stations, and
the best single source here) and half the other models, each nudged by half of how far off it
has usually been against the lows measured in town over the last month.

Switched off (config.VALLEY_CORRECTION). Tested on 79 nights, Sep-Dec 2026: the blend missed by
3.5 degrees, no better than the NBM alone at 3.4. The other models missed by 4.9.

"Low" here means the coldest it gets from midnight to 9am.
"""
import re
from datetime import date, datetime, timedelta

import requests

import config

LIVE = "https://api.open-meteo.com/v1/forecast"
PAST = "https://previous-runs-api.open-meteo.com/v1/forecast"
NBM = "ncep_nbm_conus"
MODELS = ["ecmwf_ifs", "gfs_global", "gem_seamless", "ncep_hrrr_conus", NBM]
STRENGTH = 0.5           # how much of each model's usual error to take off
NAME = "Parkdale Weather (ours)"
HISTORY_DAYS = 30        # how far back each model's habit is measured
MIN_HISTORY = 14         # nights needed before a model's correction is trusted
MIN_OTHERS = 2           # models needed besides the NBM
MAX_CHANGE = 12          # further than this from the weather service: something's wrong, use theirs


def _get(url, **params):
    err = None
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60, params={
                "latitude": config.LAT, "longitude": config.LON, "temperature_unit": "fahrenheit",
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


def past_lows(leads):
    """{model: {lead: {date: low}}}: what each model said `lead` days ahead."""
    out = {}
    for m in MODELS:
        try:
            h = _get(PAST, models=m, past_days=60, forecast_days=1,
                     hourly=",".join(f"temperature_2m_previous_day{n}" for n in leads))
        except Exception as e:
            print(f"Valley correction: no history for {m} ({e}).")
            continue
        out[m] = {n: morning_lows(h["time"], h.get(f"temperature_2m_previous_day{n}") or []) for n in leads}
    return out


def habit(said, measured, before):
    """Average (forecast - measured) over the month up to `before`, or None if too few nights."""
    e = [said[d] - measured[d] for d in said
         if d in measured and before - timedelta(days=HISTORY_DAYS) <= d < before]
    return sum(e) / len(e) if len(e) >= MIN_HISTORY else None


def blend(now, past, measured, day, lead, before):
    """Our low for the morning of `day`; None if there isn't enough to go on."""
    others = []
    for m, lows in now.items():
        if m == NBM or day not in lows:
            continue
        b = habit(past.get(m, {}).get(lead, {}), measured, before)
        if b is not None:
            others.append(lows[day] - STRENGTH * b)
    nbm = now.get(NBM, {}).get(day)
    if nbm is None or len(others) < MIN_OTHERS:
        return None
    return (nbm + sum(others) / len(others)) / 2


def lows(today, days=1):
    """{evening's date: our low for that night}. Tonight only: see the test results above."""
    import agrimet
    measured = agrimet.morning_lows(35)
    past = past_lows(range(1, days + 1))
    now = {}
    for m in past:
        try:
            h = _get(LIVE, models=m, hourly="temperature_2m", forecast_days=days + 1)
            now[m] = morning_lows(h["time"], h["temperature_2m"])
        except Exception as e:
            print(f"Valley correction: no forecast from {m} ({e}).")
    out = {}
    for lead in range(1, days + 1):
        v = blend(now, past, measured, today + timedelta(days=lead), lead, today + timedelta(days=1))
        if v is not None:
            out[today + timedelta(days=lead - 1)] = round(v)
    return out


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
