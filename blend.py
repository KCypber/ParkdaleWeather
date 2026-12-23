"""Our own highs and lows: a weighted blend of the forecast models.

Each morning, for today's high, tomorrow's high, tonight's low and tomorrow night's low:
  1. take off each model's habit: how far it has run warm or cold here, on average, over 30 days
  2. weight each model by how close it has been since: a small miss counts a lot more than a
     big one (1 / miss cubed), using its long-run record plus the last 60 days
  3. average them. The best model counts most, but no single model decides.

The starting record came from replaying past forecasts from October 2024 to December 2026
against measured temperatures. From there it learns every day. Tested on Nov 2025 - Dec 2026,
which played no part in the starting weights used for the test, against the weather service's
own archived forecasts for the same spots (average miss in degrees, ours / theirs):
  Parkdale, 402 days:    today's high 2.1 / 2.8, tomorrow's 2.4 / 3.1, tonight's low 3.2 / 4.1
  Trout Lake, neighbor's station, fall 2026, 24-41 days: 2.2 / 3.1, 2.4 / 2.5, 2.5 / 3.6
Snow is NOT blended: weights didn't beat a plain average of the models in the same test.

A "low" is the coldest from midnight to 10am. State is kept in docs/blend.json.
"""
import json
import os
import re
from datetime import date, datetime, timedelta

import requests

import config

LIVE = "https://api.open-meteo.com/v1/forecast"
PAST = "https://previous-runs-api.open-meteo.com/v1/forecast"
STATE = os.path.join(config.SITE_DIR, "blend.json")
NAME = config.OUR_NAME
MODELS = ["ecmwf_aifs025_single", "ecmwf_ifs025", "ecmwf_ifs", "gfs_global", "gem_seamless",
          "ncep_hrrr_conus", "ncep_nbm_conus", "icon_seamless", "ukmo_seamless"]
GOOGLE = "google"                # no past forecasts to replay: joins once our own log has enough days
TARGETS = {"hi1": 0, "hi2": 1, "lo1": 1, "lo2": 2}      # target: days from today to the day it's for
HABIT_DAYS, MIN_HABIT = 30, 10
RECENT_DAYS, PRIOR_DAYS, POWER = 60, 30, 3
MIN_MODELS = 4
KEEP_DAYS = 100
MAX_CHANGE = 12          # further than this from the weather service: something's wrong, use theirs


def _hourly(url, **params):
    r = requests.get(url, timeout=60, params={
        "latitude": config.BLEND_LATLON[0], "longitude": config.BLEND_LATLON[1],
        "temperature_unit": "fahrenheit", "timezone": "America/Los_Angeles", **params})
    r.raise_for_status()
    return r.json()["hourly"]


def highs_lows(times, values):
    """({day: high}, {day: low from midnight to 10am}), only for days with the hours to back it up."""
    by = {}
    for t, v in zip(times, values or []):
        if v is not None:
            by.setdefault(t[:10], {})[int(t[11:13])] = v
    return ({d: round(max(h.values()), 1) for d, h in by.items() if len(h) >= 23},
            {d: round(min(v for k, v in h.items() if k <= 9), 1) for d, h in by.items()
             if sum(k <= 9 for k in h) == 10})


def load():
    return json.load(open(STATE))


def save(state, today):
    old = (today - timedelta(days=KEEP_DAYS)).isoformat()
    for group in [state["measured"]] + list(state["said"].values()):
        for k in group:
            group[k] = {d: v for d, v in sorted(group[k].items()) if d >= old}
    json.dump(state, open(STATE, "w"), indent=0)


def update(state, today):
    """Add the newest measurements and what each model had said about those days."""
    try:
        highs, lows = config_measured()
        for k, got in (("hi", highs), ("lo", lows)):
            state["measured"][k].update({d.isoformat(): v for d, v in got.items()
                                         if d < today and v is not None})
    except Exception as e:
        print(f"Blend: measurements unavailable, using the saved ones ({e}).")
    for m in MODELS:
        have = state["said"]["hi1"].get(m) or {}
        last = date.fromisoformat(max(have)) if have else today - timedelta(days=HABIT_DAYS + 5)
        back = min(max((today - last).days + 2, 3), 60)
        leads = (1,) if m == "ncep_hrrr_conus" else (1, 2)
        try:
            h = _hourly(PAST, models=m, past_days=back, forecast_days=1,
                        hourly=",".join(f"temperature_2m_previous_day{n}" for n in leads))
        except Exception as e:
            print(f"Blend: no recent history for {m} ({e}).")
            continue
        for n in leads:
            hi, lo = highs_lows(h["time"], h.get(f"temperature_2m_previous_day{n}" if len(leads) > 1
                                                 or f"temperature_2m_previous_day{n}" in h else "temperature_2m"))
            for k, got in ((f"hi{n}", hi), (f"lo{n}", lo)):
                state["said"][k].setdefault(m, {}).update({d: v for d, v in got.items() if d < today.isoformat()})


def _google_history(state, today):
    """Google's forecasts come from our own daily log."""
    import models
    runs = models.load_log()["runs"]
    for k, ahead in TARGETS.items():
        out = {}
        for run, by_model in runs.items():
            day = (date.fromisoformat(run) + timedelta(days=ahead)).isoformat()
            f = next((x for x in by_model.get(models.GOOGLE) or [] if x["date"] == day), None)
            v = f and f.get("high" if k[0] == "h" else "low")
            if v is not None and day < today.isoformat():
                out[day] = v
        state["said"][k][GOOGLE] = out


def current(today):
    """{target: {model: what it says now}}"""
    now = {k: {} for k in TARGETS}
    for m in MODELS:
        try:
            h = _hourly(LIVE, models=m, hourly="temperature_2m", forecast_days=3)
        except Exception as e:
            print(f"Blend: no forecast from {m} ({e}).")
            continue
        hi, lo = highs_lows(h["time"], h["temperature_2m"])
        for k, ahead in TARGETS.items():
            v = (hi if k[0] == "h" else lo).get((today + timedelta(days=ahead)).isoformat())
            if v is not None:
                now[k][m] = v
    try:
        import models
        for x in models.fetch_google(today) or []:
            for k, ahead in TARGETS.items():
                v = x.get("high" if k[0] == "h" else "low")
                if x["date"] == (today + timedelta(days=ahead)).isoformat() and v is not None:
                    now[k][GOOGLE] = v
    except Exception as e:
        print(f"Blend: Google unavailable ({e}).")
    return now


def weigh(target, state, day):
    """{model: (habit to take off, share of the blend before normalizing)} using days before `day`."""
    seen = state["measured"]["hi" if target[0] == "h" else "lo"]
    prior = state["prior"][target]
    typical = sum(prior.values()) / len(prior)
    out = {}
    for m, said in state["said"][target].items():
        errs = {d: said[d] - seen[d] for d in said if d in seen and d < day}
        since = lambda end, n: (date.fromisoformat(end) - timedelta(days=n)).isoformat()
        habit = [e for d, e in errs.items() if d >= since(day, HABIT_DAYS)]
        if len(habit) < MIN_HABIT:
            continue
        misses = []                # how it did lately, with only the habit known at the time removed
        for d in errs:
            if d < since(day, RECENT_DAYS):
                continue
            before = [e for x, e in errs.items() if since(d, HABIT_DAYS) <= x < d]
            if len(before) >= MIN_HABIT:
                misses.append(abs(errs[d] - sum(before) / len(before)))
        miss = (prior.get(m, typical) * PRIOR_DAYS + sum(misses)) / (PRIOR_DAYS + len(misses))
        out[m] = (sum(habit) / len(habit), max(miss, 0.5) ** -POWER)
    return out


def blend(now, state, day):
    """{target: (our number, {model: share})}"""
    out = {}
    for k, said in now.items():
        w = {m: v for m, v in weigh(k, state, day).items() if m in said}
        if len(w) < MIN_MODELS:
            print(f"Blend: only {len(w)} models for {k}; using the weather service.")
            continue
        total = sum(s for _, s in w.values())
        out[k] = (sum((said[m] - habit) * s for m, (habit, s) in w.items()) / total,
                  {m: round(100 * s / total) for m, (_, s) in sorted(w.items(), key=lambda x: -x[1][1])})
    return out


def config_measured():
    """({day: high}, {day: low}) measured in town lately."""
    if config.BLEND_STATION == "neighbor":
        import neighbor
        d = neighbor.daily()
        return {k: v["high"] for k, v in d.items()}, {k: v["morning_low"] for k, v in d.items()}
    import agrimet
    got = {d: agrimet._high_low(rows) for d, rows in agrimet._by_day(12 * 24).items()}
    return {d: v[0] for d, v in got.items()}, {d: v[1] for d, v in got.items()}


def temps(today):
    """{(day, is_daytime): our number}. A night is filed under the evening it starts."""
    state = load()
    update(state, today)
    try:
        _google_history(state, today)
    except Exception as e:
        print(f"Blend: Google's log unavailable ({e}).")
    got = blend(current(today), state, today.isoformat())
    state["weights"] = {k: v[1] for k, v in got.items()}
    save(state, today)
    for k, (v, share) in got.items():
        print(f"Blend {k}: {v:.1f}  " + ", ".join(f"{m} {s}%" for m, s in share.items()))
    return {(today + timedelta(days=int(k[2]) - 1), k[0] == "h"): round(v) for k, (v, _) in got.items()}


DRIFT = re.compile(r",? (?:with|and) (?:a )?temperatures? (?:rising|falling) to (?:around|near) -?\d+[^.]*", re.I)


def apply(forecast, ours):
    """Put our numbers into the forecast, keeping the weather service's as "nws_temp"."""
    used, nights = [], False
    for p in forecast["periods"]:
        if not p.get("start"):
            continue
        t = datetime.fromisoformat(p["start"])
        if not p["is_daytime"] and t.hour < 12:
            continue                       # the tail end of last night
        v = ours.get((t.date(), bool(p["is_daytime"])))
        if v is None:
            continue
        if abs(v - p["temp"]) > MAX_CHANGE:
            print(f"Blend: {p['name']} skipped, {v} vs weather service {p['temp']}.")
            continue
        p["nws_temp"], p["temp"] = p["temp"], v
        word = "high" if p["is_daytime"] else "low"
        text = re.sub(rf"({word} (?:around|near) )-?\d+", rf"\g<1>{v}", p.get("detail") or "", flags=re.I)
        p["detail"] = DRIFT.sub("", text)
        nights = nights or not p["is_daytime"]
        used.append(f"{p['name']} {v} ({p['nws_temp']})")
    if nights:
        forecast.pop("overnight_low_hourly", None)      # the weather service's; would contradict ours
    if used:
        forecast["temps_by"] = NAME
    print("Our numbers (weather service in brackets):", ", ".join(used) or "none, using theirs")
    return used
