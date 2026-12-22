"""Inversion and air-mixing outlook: will smoke clear out of the valley, or sit there?

For today and the next two days it works out how well the air is mixing during
daylight, and the best few hours for burning or being outside.

How: the National Weather Service publishes two numbers for every square of its grid
that fire crews use for smoke:
  - mixing height: how high smoke can rise before it hits a lid of warmer air
  - transport wind: how fast the air in that layer carries it away
Multiply them and you get the "ventilation index". Low = an inversion, smoke stays put.

If the weather service hasn't filled those in, it falls back to the classic inversion
recipe: calm wind plus clear skies on a long night.

If you set a valley station and a hillside station in config.py, it also checks
live: when the hill is warmer than the valley, there's an inversion right now.
"""

import re
from collections import defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import config

TZ = ZoneInfo("America/Los_Angeles")
M_TO_FT = 3.28084
KMH_TO_MPH = 0.621371


def _expand(series, convert=lambda v: v, spread=False):
    """NWS grid values look like {"validTime": "2026-12-19T12:00:00+00:00/PT6H", "value": 450}.
    Expand into one value per local hour. For amounts that pile up over the period
    (like snowfall), spread=True splits the amount evenly across its hours, so adding
    the hours back up gives the right total instead of counting it once per hour."""
    out = {}
    for item in series or []:
        if item.get("value") is None:
            continue
        start, dur = item["validTime"].split("/")
        t = datetime.fromisoformat(start).astimezone(TZ)
        m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?", dur)
        hours = int(m.group(1) or 0) * 24 + int(m.group(2) or 0) or 1
        for h in range(hours):
            out[(t + timedelta(hours=h)).replace(minute=0, second=0)] = (
                convert(item["value"]) / (hours if spread else 1))
    return out


def _rate(vent):
    good, fair = config.VENT_GOOD, config.VENT_FAIR
    if vent >= good:
        return "good"
    if vent >= fair:
        return "fair"
    return "poor"


SUMMARY = {
    "good": "Air mixing well. Smoke should rise and clear.",
    "fair": "Air mixing so-so. Smoke may hang around in the valley for a while.",
    "poor": "Inversion likely. Smoke will sit in the valley. Not a good day to burn.",
}


def outlook(grid, today):
    """grid = the 'properties' of the NWS gridpoint data. Returns three days."""
    mix = _expand(grid.get("mixingHeight", {}).get("values"), lambda v: v * M_TO_FT)
    wind = _expand(grid.get("transportWindSpeed", {}).get("values"), lambda v: v * KMH_TO_MPH)
    sfc_wind = _expand(grid.get("windSpeed", {}).get("values"), lambda v: v * KMH_TO_MPH)
    sky = _expand(grid.get("skyCover", {}).get("values"))

    days = []
    for offset in range(3):
        day = today + timedelta(days=offset)
        hours = [datetime(day.year, day.month, day.day, h, tzinfo=TZ)
                 for h in range(config.DAYLIGHT_HOURS[0], config.DAYLIGHT_HOURS[1] + 1)]
        label = ["Today", "Tomorrow", f"{day:%A}"][offset]

        vents = {h: mix[h] * wind[h] for h in hours if h in mix and h in wind}
        if vents:
            peak = max(vents.values())
            rating = _rate(peak)
            # best window: the run of hours within 80% of the day's peak
            good_hours = [h for h in hours if vents.get(h, 0) >= 0.8 * peak]
            window = (f"{good_hours[0]:%-I%p}–{(good_hours[-1] + timedelta(hours=1)):%-I%p}"
                      .lower() if rating != "poor" and good_hours else None)
            days.append({
                "day": label, "date": day.isoformat(), "rating": rating,
                "summary": SUMMARY[rating], "best_window": window,
                "max_mixing_height_ft": round(max(mix[h] for h in vents), -2),
                "method": "ventilation",
            })
            continue

        # Fallback: calm + clear the night before means a morning inversion.
        night = [datetime(day.year, day.month, day.day, h, tzinfo=TZ) - timedelta(hours=k)
                 for h in (6,) for k in range(0, 10)]       # ~8pm to 6am
        calm = [sfc_wind[h] for h in night if h in sfc_wind]
        clear = [sky[h] for h in night if h in sky]
        if not calm or not clear:
            days.append({"day": label, "date": day.isoformat(), "rating": None,
                         "summary": "No mixing data for this day.", "best_window": None,
                         "method": "none"})
            continue
        winter = day.month in (10, 11, 12, 1, 2, 3)
        calm_clear = sum(calm) / len(calm) < 5 and sum(clear) / len(clear) < 40
        rating = "poor" if calm_clear and winter else ("fair" if calm_clear else "good")
        days.append({"day": label, "date": day.isoformat(), "rating": rating,
                     "summary": SUMMARY[rating], "best_window": None,
                     "method": "calm-and-clear rule"})
    return days


def live_check(stations):
    """Inversion right now, if the hillside station is warmer than the valley one."""
    by_id = {s["station"]: s for s in stations}
    v, h = by_id.get(config.VALLEY_STATION), by_id.get(config.HILLSIDE_STATION)
    if not v or not h:
        return None
    diff = h["temp_f"] - v["temp_f"]
    return {"inversion_now": diff >= 2, "valley_f": v["temp_f"], "hillside_f": h["temp_f"],
            "note": (f"Inversion right now: {diff:.0f}° warmer up the hill than in the valley."
                     if diff >= 2 else "No inversion right now.")}
