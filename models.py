"""Several forecast models side by side, logged every day and scored against reality.

Models (all free through Open-Meteo, no key), plus the National Weather Service:
  - ECMWF, the European model: usually the best all-rounder
  - GFS, the American global model
  - GEM, the Canadian model: often good in the Northwest
  - HRRR, the American high-resolution model: sharpest for mountain storms, ~2 days out
  - Google's model (WeatherNext), via the Google Maps Weather API, when
    GOOGLE_WEATHER_API_KEY is set

Each morning we save every model's high, low and snow for today, tomorrow and the day
after (docs/model_log.json). When the measured numbers for a day arrive, each model's
day-ahead forecast is scored. Over time this ranks which model handles the valley best,
which is the groundwork for blending and correcting them ("the valley correction").
"""

import functools
import json
import os
from datetime import date, timedelta

import requests

import config
import blend

URL = "https://api.open-meteo.com/v1/forecast"
LOG = os.path.join(config.SITE_DIR, "model_log.json")

# Display name -> Open-Meteo model ids to try, first one that works wins.
MODELS = {
    "European (ECMWF)": ["ecmwf_ifs", "ecmwf_ifs025"],
    "American (GFS)": ["gfs_global"],     # not gfs_seamless: near term that IS the HRRR
    "Canadian (GEM)": ["gem_seamless"],
    "High-res (HRRR)": ["ncep_hrrr_conus", "gfs_hrrr"],
}
NWS = "Weather Service (NWS)"


def _fetch_model(ids, today):
    for model_id in ids:
        try:
            r = requests.get(URL, params={
                "latitude": config.LAT, "longitude": config.LON, "models": model_id,
                "daily": "temperature_2m_max,temperature_2m_min,snowfall_sum,precipitation_sum",
                "temperature_unit": "fahrenheit", "timezone": "America/Los_Angeles",
                "forecast_days": 3,
            }, headers={"User-Agent": config.USER_AGENT}, timeout=30)
            if r.status_code != 200:
                print(f"Model {model_id}: {r.status_code} {r.text[:150]}")
                continue
            d = r.json()["daily"]
            days = []
            for i in range(len(d["time"])):
                hi, lo = d["temperature_2m_max"][i], d["temperature_2m_min"][i]
                snow_cm = d["snowfall_sum"][i]
                days.append({"date": d["time"][i],
                             "high": None if hi is None else round(hi),
                             "low": None if lo is None else round(lo),
                             "snow_in": None if snow_cm is None else round(snow_cm / 2.54, 1)})
            if any(x["high"] is not None for x in days):
                return days
        except Exception as e:
            print(f"Model {model_id} unavailable ({e}).")
    return None


def _nws_days(data, today):
    """The weather service's numbers in the same shape. A night's low counts toward the
    next morning's date (that's when the day's low usually happens)."""
    from datetime import datetime
    highs, lows = {}, {}
    for p in data["forecast"]["periods"]:
        if not p.get("start"):
            continue
        t = datetime.fromisoformat(p["start"])
        if p.get("is_daytime"):
            highs.setdefault(t.date(), p.get("nws_temp", p["temp"]))
        else:
            lows.setdefault(t.date() + timedelta(days=1) if t.hour >= 12 else t.date(),
                            p.get("nws_temp", p["temp"]))      # theirs, not ours
    snow = {f["day"]: f["town_snow_in"] for f in (data.get("snow") or {}).get("forecast", [])}
    out = []
    for i in range(3):
        d = today + timedelta(days=i)
        out.append({"date": d.isoformat(), "high": highs.get(d), "low": lows.get(d),
                    "snow_in": snow.get(["Today", "Tomorrow"][i]) if i < 2 else None})
    return out


GOOGLE = "Google (WeatherNext)"


def _amount_in(obj):
    """Google gives amounts as {"quantity": x, "unit": "INCHES" | "MILLIMETERS"}."""
    if not obj or obj.get("quantity") is None:
        return None
    q = obj["quantity"]
    return q / 25.4 if str(obj.get("unit", "")).upper().startswith("MILLI") else q


def _deg_f(obj):
    if not obj or obj.get("degrees") is None:
        return None
    d = obj["degrees"]
    return round(d * 9 / 5 + 32) if str(obj.get("unit", "")).upper() == "CELSIUS" else round(d)


@functools.lru_cache(maxsize=None)
def fetch_google(today):
    key = os.environ.get("GOOGLE_WEATHER_API_KEY")
    if not key:
        return None
    r = requests.get("https://weather.googleapis.com/v1/forecast/days:lookup", params={
        "key": key, "location.latitude": config.LAT, "location.longitude": config.LON,
        "days": 4, "pageSize": 4, "unitsSystem": "IMPERIAL"}, timeout=30)
    if r.status_code != 200:
        print(f"Google weather: {r.status_code} {r.text[:200]}")
        return None
    days = []
    for fd in r.json().get("forecastDays", []):
        dd = fd.get("displayDate", {})
        if not dd:
            continue
        snow = None
        for part in ("daytimeForecast", "nighttimeForecast"):  # 7am to 7am the next day
            amt = _amount_in(((fd.get(part) or {}).get("precipitation") or {}).get("snowQpf"))
            if amt is not None:
                snow = (snow or 0) + amt
        days.append({"date": date(dd["year"], dd["month"], dd["day"]).isoformat(),
                     "high": _deg_f(fd.get("maxTemperature")),
                     "low": _deg_f(fd.get("minTemperature")),
                     "snow_in": None if snow is None else round(snow, 1)})
    # Google's day runs 7am to 7am, so its low is really the next morning's. Everyone else's
    # low is filed under the morning it happens, so move Google's over by a day.
    lows = {(date.fromisoformat(d["date"]) + timedelta(days=1)).isoformat(): d["low"] for d in days}
    out = [{**d, "low": lows.get(d["date"])} for d in days if d["date"] >= today.isoformat()][:3]
    return out if len(out) == 3 else None


def gather(data, today):
    forecasts = {NWS: _nws_days(data, today)}
    for name, ids in MODELS.items():
        days = _fetch_model(ids, today)
        if days:
            forecasts[name] = days
    try:
        g = fetch_google(today)
        if g:
            forecasts[GOOGLE] = g
    except Exception as e:
        print(f"Google weather unavailable ({e}).")
    return forecasts


# ---------- log and score ----------

def load_log():
    return json.load(open(LOG)) if os.path.exists(LOG) else {"runs": {}, "scores": {}}


def save_log(log, today):
    cutoff = (today - timedelta(days=config.MODEL_LOG_DAYS)).isoformat()
    log["runs"] = {k: v for k, v in log["runs"].items() if k >= cutoff}
    log["scores"] = {k: v for k, v in log["scores"].items() if k >= cutoff}
    os.makedirs(config.SITE_DIR, exist_ok=True)
    json.dump(log, open(LOG, "w"), indent=1)


def score_day(log, day, measured):
    """Score each model's forecast for `day` made the morning before (a day ahead)."""
    run = log["runs"].get((day - timedelta(days=1)).isoformat())
    if not run or not measured:
        return
    scores = {}
    for name, days in run.items():
        f = next((x for x in days if x["date"] == day.isoformat()), None)
        if not f:
            continue
        s = {}
        for key, mkey in (("high", "high"), ("low", "low"), ("snow_in", "snow_in")):
            if f.get(key) is not None and measured.get(mkey) is not None:
                s[key] = round(f[key] - measured[mkey], 1)
        if s:
            scores[name] = s
    if scores:
        log["scores"][day.isoformat()] = scores


def _our_days(data, today):
    """Our own numbers in the log's shape, so they're scored head to head with the rest."""
    from datetime import datetime
    highs, lows = {}, {}
    for p in data["forecast"]["periods"]:
        if "nws_temp" in p:
            d = datetime.fromisoformat(p["start"]).date()
            if p["is_daytime"]:
                highs[d] = p["temp"]
            else:
                lows[d + timedelta(days=1)] = p["temp"]
    days = [today + timedelta(days=i) for i in range(3)]
    return [{"date": d.isoformat(), "high": highs.get(d), "low": lows.get(d), "snow_in": None}
            for d in days] if highs or lows else None


def duel(log, key):
    """Highs or lows, ours against the weather service's, on days when both were scored."""
    both = [(s[blend.NAME][key], s[NWS][key]) for s in log["scores"].values()
            if key in s.get(blend.NAME, {}) and key in s.get(NWS, {})]
    if not both:
        return None
    avg = lambda i: round(sum(abs(x[i]) for x in both) / len(both), 1)
    return {"nights": len(both), "ours_miss": avg(0), "nws_miss": avg(1),
            "ours_closer": sum(abs(a) < abs(b) for a, b in both),
            "nws_closer": sum(abs(b) < abs(a) for a, b in both)}


def leaderboard(log):
    """Average miss per model across all scored days, best first."""
    totals = {}
    for day_scores in log["scores"].values():
        for name, s in day_scores.items():
            t = totals.setdefault(name, {"temp": [], "snow": []})
            for k in ("high", "low"):
                if k in s:
                    t["temp"].append(abs(s[k]))
            if "snow_in" in s:
                t["snow"].append(abs(s["snow_in"]))
    board = []
    for name, t in totals.items():
        if t["temp"] and name != blend.NAME:      # ours is compared in duel()
            board.append({"model": name,
                          "temp_miss": round(sum(t["temp"]) / len(t["temp"]), 1),
                          "snow_miss": round(sum(t["snow"]) / len(t["snow"]), 1) if t["snow"] else None,
                          "days": len(t["temp"]) // 2 or 1})
    return sorted(board, key=lambda b: b["temp_miss"])


def summary(forecasts, log):
    """Tomorrow's numbers from each model, how far apart they are, and the ranking so far."""
    tomorrow = []
    for name, days in forecasts.items():
        if len(days) > 1:
            t = days[1]
            tomorrow.append({"model": name, "high": t["high"], "low": t["low"],
                             "snow_in": t["snow_in"]})
    highs = [t["high"] for t in tomorrow if t["high"] is not None]
    snows = [t["snow_in"] for t in tomorrow if t["snow_in"] is not None]
    spread = {"high": (min(highs), max(highs)) if highs else None,
              "snow_in": (min(snows), max(snows)) if snows else None}
    agree = ((not highs or max(highs) - min(highs) <= 4) and
             (not snows or max(snows) - min(snows) <= 2))
    return {"tomorrow": tomorrow, "spread": spread, "agree": agree,
            "leaderboard": leaderboard(log)}


def run(data, today, items):
    """Called from main.py: gather, log, score yesterday, return the summary."""
    forecasts = gather(data, today)
    log = load_log()
    # The first run of the day is the one that gets scored; later rebuilds only add models
    # that were missing, so nobody gets credit for a forecast made after the fact.
    fresh = today.isoformat() not in log["runs"]
    first = log["runs"].setdefault(today.isoformat(), {})
    ours = _our_days(data, today)
    if fresh and ours:                    # logged only when made at the same time as the rest
        first[blend.NAME] = ours
    for name, days in forecasts.items():
        first.setdefault(name, days)
    for i in items:                       # includes days whose measurements arrived late
        if i.get("actual") and i["date"] < today.isoformat():
            score_day(log, date.fromisoformat(i["date"]), i["actual"])
    for key in ("low", "high"):
        log[f"{key}_duel"] = duel(log, key)
        print(f"Day-ahead {key}s, ours vs the weather service:", log[f"{key}_duel"] or "none scored yet")
    save_log(log, today)
    return summary(forecasts, log)
