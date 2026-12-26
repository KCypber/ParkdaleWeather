"""'How'd we do?': yesterday's forecast next to what actually happened.

Each day we save what we predicted (today's high, tonight's low, snow in town).
The next morning we fetch what was measured and compare:
  - yesterday's high:  yesterday's forecast vs yesterday's measured high
  - yesterday's low:   the "tonight" low forecast two days ago vs yesterday's measured low
                       (in winter the day's low is usually just before dawn)
  - snow in town:      yesterday's forecast vs measured snowfall, when either is above zero

Measured values come from the AgriMet station in Parkdale. There is no measured snow in
town yet, so snow is not scored.
Every comparison is kept, so the page can show a running average of how far off we are.
This is also the raw material for teaching the forecast about the valley later.
"""

import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

import config



def prediction(data, today):
    """What we're forecasting for today's high, tonight's low and today's snow. Anything that
    has already gone by (a build run in the evening) is left empty, never borrowed from tomorrow."""
    def temp(daytime):
        return next((p["temp"] for p in data["forecast"]["periods"]
                     if p.get("is_daytime") is daytime and (p.get("start") or "")[:10] == today.isoformat()
                     and (daytime or int(p["start"][11:13]) >= 12)), None)
    # Before 11am only: by midday the high and most of the day's snow are no longer a forecast.
    early = datetime.now(ZoneInfo("America/Los_Angeles")).hour < 11
    hi = temp(True) if early else None
    snow_fc = (data.get("snow") or {}).get("forecast") or []
    snow_today = next((f["town_snow_in"] for f in snow_fc if f["day"] == "Today"), None)
    return {"high": hi, "low": temp(False), "snow_in": snow_today if hi is not None else None}


# ---------- what actually happened ----------

def _wu_actual(day):
    key = os.environ.get("WU_API_KEY")
    if not key or not config.WU_STATION_IDS:
        return None
    highs, lows, precip = [], [], []
    for sid in config.WU_STATION_IDS:
        try:
            rows = requests.get(
                "https://api.weather.com/v2/pws/dailysummary/7day",
                params={"stationId": sid, "format": "json", "units": "e", "apiKey": key},
                timeout=20).json()["summaries"]
            row = next(r for r in rows if r["obsTimeLocal"][:10] == day.isoformat())
            highs.append(row["imperial"]["tempHigh"])
            lows.append(row["imperial"]["tempLow"])
            precip.append(row["imperial"]["precipTotal"] or 0)
        except Exception as e:
            print(f"No summary from {sid} for {day}: {e}")
    if not highs:
        return None
    avg = lambda xs: round(sum(xs) / len(xs))
    return {"high": avg(highs), "low": avg(lows), "precip_in": round(sum(precip) / len(precip), 2),
            "snow_in": None, "source": "neighborhood stations"}


def _agrimet_actual(day):
    """High and morning low from the AgriMet station."""
    try:
        import agrimet
        return agrimet.day_actual(day)
    except Exception as e:
        print(f"Parkdale station has no {day}: {e}")
        return None


def actual(day):
    """Best measurement for each number: the AgriMet station, then any neighbors' stations."""
    sources = [x for x in (_agrimet_actual(day), _wu_actual(day)) if x]
    if not sources:
        return None
    out = dict(sources[0])
    for x in sources[1:]:
        for k in ("high", "low", "precip_in", "snow_in"):
            if out.get(k) is None:
                out[k] = x.get(k)
    return out


# ---------- compare ----------

def _verdict(miss, close=2, ok=5):
    if miss is None:
        return None
    if abs(miss) <= close:
        return "Nailed it"
    if abs(miss) <= ok:
        return "Close"
    return f"Missed by {abs(miss):.0f}°"


def _rows(item, before, measured, day):
    rows = []
    said, said_before = item.get("predicted") or {}, (before or {}).get("predicted") or {}
    for what, fc, key in ((f"{day:%A}'s high", said.get("high"), "high"),
                          (f"{day:%A} morning's low", said_before.get("low"), "low")):
        if fc is not None and measured.get(key) is not None:
            miss = measured[key] - fc
            rows.append({"what": what, "forecast": fc, "actual": measured[key], "miss": miss,
                         "verdict": _verdict(miss)})
    fc, got = said.get("snow_in"), measured.get("snow_in")
    if got is not None and fc is not None and (fc or got):
        miss = got - fc
        rows.append({"what": f"{day:%A}'s snow in town", "forecast": fc, "actual": got,
                     "miss": miss, "unit": "in",
                     "verdict": "Nailed it" if abs(miss) <= 0.5 else
                                ("Close" if abs(miss) <= 1.5 else f'Missed by {round(abs(miss), 1):g}"')})
    return rows


def check(items, today, fetch=actual):
    """items: saved forecasts, newest first. Scores yesterday, and goes back over the last two
    weeks for days whose measurements came in late. Returns the newest result (or None)."""
    by_date = {i["date"]: i for i in items}
    for back in range(1, 15):
        day = today - timedelta(days=back)
        item, before = by_date.get(day.isoformat()), by_date.get((day - timedelta(days=1)).isoformat())
        if not item or not item.get("predicted"):
            continue
        have = item.get("actual") or {}
        if all(have.get(k) is not None for k in ("high", "low")):
            continue
        measured = fetch(day)
        if measured:
            for k in ("high", "low", "precip_in", "snow_in"):      # keep what we already had
                if measured.get(k) is None:
                    measured[k] = have.get(k)
            item["actual"] = measured
            item["score"] = _rows(item, before, measured, day)
            print(f"Measured {day}: high {measured['high']}, low {measured['low']}, "
                  f"snow {measured['snow_in']}")
    for back in range(1, 4):
        day = today - timedelta(days=back)
        item = by_date.get(day.isoformat()) or {}
        if item.get("score"):
            return {"date": day.isoformat(), "status": "done", "rows": item["score"],
                    "source": item["actual"]["source"], "running": running_average(items)}
    return {"date": (today - timedelta(days=1)).isoformat(), "status": "waiting",
            "note": "Measurements for yesterday aren't in yet."}


def running_average(items):
    """Average miss on highs and lows over everything we've kept."""
    temps = [abs(r["miss"]) for i in items for r in i.get("score", [])
             if r.get("unit") != "in"]
    if len(temps) < 3:
        return None
    return {"avg_miss_deg": round(sum(temps) / len(temps), 1), "checks": len(temps)}
