"""Air Quality Index (US AQI) for Parkdale: right now, and the worst hour of each of the next three days.

Source: Open-Meteo's free air quality service (no key needed for non-commercial use),
which serves the European CAMS air quality model. It's a model estimate for the area,
not a monitor in town, so the page says so and links to AirNow for measured readings.
Open-Meteo asks that CAMS and Open-Meteo be credited, which the page does.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import math
import os
import time

import requests

import config

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TZ = ZoneInfo("America/Los_Angeles")

# EPA categories: (top of range, name, color, text color, advice)
CATEGORIES = [
    (50, "Good", "#00b050", "#fff", "Air is clean. Enjoy being outside."),
    (100, "Moderate", "#f4d03f", "#1c2833",
     "Fine for most. Unusually sensitive people may want to take it easier outdoors."),
    (150, "Unhealthy for sensitive groups", "#ff7e00", "#fff",
     "People with heart or lung conditions, older adults and kids should limit long or hard outdoor activity."),
    (200, "Unhealthy", "#e74c3c", "#fff",
     "Everyone should cut back on long or hard outdoor activity. Sensitive groups should avoid it."),
    (300, "Very unhealthy", "#8f3f97", "#fff",
     "Everyone should avoid long or hard outdoor activity. Keep windows closed if you can."),
    (10_000, "Hazardous", "#7e0023", "#fff",
     "Health alert. Everyone should stay indoors and keep activity low."),
]


def category(aqi):
    for top, name, color, text, advice in CATEGORIES:
        if aqi <= top:
            return {"name": name, "color": color, "text": text, "advice": advice}
    return None


# ---------- PurpleAir: measured readings from neighborhood sensors ----------

PURPLEAIR = "https://api.purpleair.com/v1/sensors"

# EPA PM2.5 AQI breakpoints (2024 update): (pm low, pm high, aqi low, aqi high)
PM25_BREAKPOINTS = [(0.0, 9.0, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150),
                    (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)]


def aqi_from_pm25(pm):
    pm = math.floor(max(pm, 0) * 10) / 10
    for lo, hi, alo, ahi in PM25_BREAKPOINTS:
        if pm <= hi:
            return round((ahi - alo) / (hi - lo) * (max(pm, lo) - lo) + alo)
    return 500


def epa_correct(pm_cf1, rh):
    """EPA's US-wide correction for PurpleAir sensors (Barkjohn et al.), which otherwise
    read high, especially in wood smoke. Humidity defaults to 50% if the sensor lacks it."""
    rh = 50 if rh is None else rh
    if pm_cf1 <= 343:
        return max(0.0, 0.524 * pm_cf1 - 0.0862 * rh + 5.75)
    return 0.46 * pm_cf1 + 3.93e-4 * pm_cf1 ** 2 + 2.97


def _km(lat1, lon1, lat2, lon2):
    dy = (lat2 - lat1) * 111.0
    dx = (lon2 - lon1) * 111.0 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def purpleair_now():
    """Median EPA-corrected AQI from the outdoor PurpleAir sensors nearest Parkdale.
    Returns None without a key or without recent, reliable readings."""
    key = os.environ.get("PURPLEAIR_API_KEY")
    if not key:
        return None
    pad_lat, pad_lon = config.PURPLEAIR_RADIUS_KM / 111.0, config.PURPLEAIR_RADIUS_KM / 78.0
    r = requests.get(PURPLEAIR, headers={"X-API-Key": key}, timeout=30, params={
        "fields": "name,latitude,longitude,pm2.5_cf_1,humidity,last_seen,confidence",
        "location_type": 0, "max_age": 7200,
        "nwlat": config.LAT + pad_lat, "nwlng": config.LON - pad_lon,
        "selat": config.LAT - pad_lat, "selng": config.LON + pad_lon})
    r.raise_for_status()
    js = r.json()
    rows = [dict(zip(js["fields"], row)) for row in js.get("data", [])]
    return summarize_purpleair(rows, time.time())


def summarize_purpleair(rows, now_ts):
    good = []
    for s in rows:
        if s.get("pm2.5_cf_1") is None or s.get("latitude") is None:
            continue
        if (s.get("confidence") or 0) < 70 or now_ts - (s.get("last_seen") or 0) > 7200:
            continue
        dist = _km(config.LAT, config.LON, s["latitude"], s["longitude"])
        if dist > config.PURPLEAIR_RADIUS_KM:
            continue
        pm = epa_correct(s["pm2.5_cf_1"], s.get("humidity"))
        print(f"PurpleAir {s.get('name')}: {dist:.1f} km, raw {s['pm2.5_cf_1']}, "
              f"humidity {s.get('humidity')}, corrected {pm:.1f}")
        good.append((dist, pm, s.get("name") or "sensor"))
    if not good:
        return None
    good.sort()
    nearest = good[:config.PURPLEAIR_MAX_SENSORS]
    pms = sorted(pm for _, pm, _ in nearest)
    mid = pms[len(pms) // 2] if len(pms) % 2 else (pms[len(pms) // 2 - 1] + pms[len(pms) // 2]) / 2
    aqi = aqi_from_pm25(mid)
    return {"aqi": aqi, "pm2_5": round(mid, 1), **category(aqi),
            "sensors": len(nearest), "nearest_km": round(nearest[0][0], 1)}


def fetch(today):
    r = requests.get(URL, params={
        "latitude": config.LAT, "longitude": config.LON,
        "hourly": "us_aqi,pm2_5", "timezone": "America/Los_Angeles", "forecast_days": 3,
    }, headers={"User-Agent": config.USER_AGENT}, timeout=30)
    r.raise_for_status()
    out = summarize(r.json()["hourly"], today, datetime.now(TZ))
    # Prefer real readings from nearby PurpleAir sensors for "right now".
    try:
        measured = purpleair_now()
    except Exception as e:
        print(f"PurpleAir unavailable ({e}); using the model estimate.")
        measured = None
    if measured and out:
        out["now"] = measured
        out["source"] = (f"right now: {measured['sensors']} PurpleAir sensor"
                         f"{'s' if measured['sensors'] > 1 else ''} near {config.TOWN}, EPA-corrected; "
                         "3-day outlook: CAMS air quality model via Open-Meteo")
        out["measured"] = True
    return out


def summarize(hourly, today, now):
    rows = [(datetime.fromisoformat(t), a, p) for t, a, p in
            zip(hourly["time"], hourly["us_aqi"], hourly.get("pm2_5", [None] * len(hourly["time"])))
            if a is not None]
    if not rows:
        return None
    hour = now.replace(minute=0, second=0, microsecond=0, tzinfo=None)
    current = min(rows, key=lambda r: abs((r[0] - hour).total_seconds()))
    out = {"now": {"aqi": round(current[1]), "pm2_5": current[2], **category(current[1])},
           "days": [],
           "source": "CAMS air quality model via Open-Meteo (an estimate, not a local monitor)"}
    for offset, label in enumerate(["Today", "Tomorrow", f"{today + timedelta(days=2):%A}"]):
        day = today + timedelta(days=offset)
        vals = [a for t, a, _ in rows if t.date() == day]
        if vals:
            worst = round(max(vals))
            out["days"].append({"day": label, "worst_aqi": worst, **category(worst)})
    return out
