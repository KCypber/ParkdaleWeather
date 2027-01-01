"""Pull the forecast for Parkdale from the National Weather Service,
plus current readings from any neighborhood stations."""

import os
import requests

import air
import aqi
import snow
import config

NWS = "https://api.weather.gov"


def _get(url, **kw):
    r = requests.get(url, headers={"User-Agent": config.USER_AGENT,
                                   "Accept": "application/geo+json"},
                     timeout=30, **kw)
    r.raise_for_status()
    return r.json()


def nws_forecast():
    """Returns the next few forecast periods, today's hourly temps and any alerts."""
    point = _get(f"{NWS}/points/{config.LAT},{config.LON}")["properties"]
    periods = _get(point["forecast"])["properties"]["periods"][:14]
    hourly = _get(point["forecastHourly"])["properties"]["periods"][:24]
    grid = _get(point["forecastGridData"])["properties"]
    alerts = _get(f"{NWS}/alerts/active", params={
        "point": f"{config.LAT},{config.LON}"})["features"]

    return {
        "periods": [{
            "name": p["name"],
            "is_daytime": p["isDaytime"],
            "start": p.get("startTime"),
            "short": p.get("shortForecast"),
            "temp": p["temperature"],
            "unit": p["temperatureUnit"],
            "wind": f'{p["windSpeed"]} {p["windDirection"]}',
            "rain_chance": (p.get("probabilityOfPrecipitation") or {}).get("value"),
            "detail": p["detailedForecast"],
        } for p in periods],
        "temp_now": hourly[0]["temperature"],
        "overnight_low_hourly": min(h["temperature"] for h in hourly),
        "_grid": grid,
        "alerts": [{"event": a["properties"]["event"],
                    "headline": a["properties"]["headline"],
                    "description": a["properties"].get("description") or "",
                    "instruction": a["properties"].get("instruction") or "",
                    "severity": a["properties"].get("severity") or "",
                    "onset": a["properties"].get("onset") or a["properties"].get("effective"),
                    "ends": a["properties"].get("ends") or a["properties"].get("expires"),
                    "areas": a["properties"].get("areaDesc") or "",
                    "sender": a["properties"].get("senderName") or "National Weather Service"}
                   for a in alerts],
    }


def local_stations():
    """Current conditions from neighbors' Weather Underground stations.
    Needs WU_API_KEY (free to anyone who owns a station on Weather Underground)."""
    key = os.environ.get("WU_API_KEY")
    if not key or not config.WU_STATION_IDS:
        return []
    out = []
    for sid in config.WU_STATION_IDS:
        try:
            obs = requests.get(
                "https://api.weather.com/v2/pws/observations/current",
                params={"stationId": sid, "format": "json",
                        "units": "e", "apiKey": key},
                timeout=20).json()["observations"][0]
            out.append({
                "station": sid,
                "neighborhood": obs.get("neighborhood"),
                "temp_f": obs["imperial"]["temp"],
                "wind_mph": obs["imperial"]["windSpeed"],
                "rain_today_in": obs["imperial"]["precipTotal"],
                "humidity": obs["humidity"],
            })
        except Exception as e:          # one bad station shouldn't stop the show
            print(f"Skipping station {sid}: {e}")
    return out


def five_day(periods, grid, today, days=5):
    """Today plus the next four days: high, low, sky, chance of rain or snow, snow in town."""
    from datetime import datetime, timedelta
    snow = air._expand(grid.get("snowfallAmount", {}).get("values"), lambda v: v / 25.4,
                       spread=True)
    out = []
    for i in range(days):
        d = today + timedelta(days=i)
        day_p = night_p = None
        for p in periods:
            if not p.get("start"):
                continue
            if datetime.fromisoformat(p["start"]).date() == d:
                if p["is_daytime"] and not day_p:
                    day_p = p
                elif not p["is_daytime"] and not night_p:
                    night_p = p
        if not day_p and not night_p:
            continue
        main = day_p or night_p
        chance = main.get("rain_chance") or 0
        # The words describe the daytime, so the chance beside them must too. A wetter night gets its own line.
        night = (night_p.get("rain_chance") or 0) if day_p and night_p else 0
        out.append({
            "date": d.isoformat(),
            "label": ("Today" if day_p else "Tonight") if i == 0 else f"{d:%a}",
            "high": day_p["temp"] if day_p else None,
            "low": night_p["temp"] if night_p else None,
            "short": main.get("short") or "",
            "chance": chance,
            "night_chance": night if night >= 30 and night >= chance + 15 else None,
            "night_short": night_p.get("short") if night_p else None,
            "snow_in": round(sum(v for h, v in snow.items() if h.date() == d), 1),
        })
    return out


def drop_overnight(periods, today):
    """Before about 6am the first period is "Overnight", the tail end of last night. Skip it,
    or the page would show last night's low all day instead of today's high."""
    from datetime import datetime
    if len(periods) > 1 and periods[0].get("start") and not periods[0]["is_daytime"]:
        first, nxt = (datetime.fromisoformat(p["start"]) for p in periods[:2])
        if first.hour < 12 and periods[1]["is_daytime"] and nxt.date() == today:
            return periods[1:]
    return periods


def gather(today):
    forecast = nws_forecast()
    forecast["periods"] = drop_overnight(forecast["periods"], today)
    if config.VALLEY_CORRECTION:
        try:
            import blend
            blend.apply(forecast, blend.temps(today))
        except Exception as e:
            print(f"Blend skipped, using the weather service's temperatures ({e}).")
    try:
        import agrimet
        got = agrimet.latest()
        if got:
            forecast["temp_now"] = round(got["temp"])
            forecast["temp_now_source"] = f"measured in Parkdale at {got['time']:%-I:%M %p}"
            print(f"Parkdale station: {got['temp']:.0f}°F at {got['time']:%-I:%M %p}")
        else:
            print("Parkdale station: no recent reading.")
    except Exception as e:
        print(f"Parkdale station unavailable ({e}).")
    stations = local_stations()
    grid = forecast.pop("_grid")
    # Town temperature: neighbors' stations if we have them, else the forecast.
    town_temp = (sum(s["temp_f"] for s in stations) / len(stations)
                 if stations else forecast["temp_now"])
    try:
        air_quality = aqi.fetch(today)
    except Exception as e:
        print(f"Air quality unavailable today ({e}).")
        air_quality = None
    return {"forecast": forecast, "stations": stations, "aqi": air_quality,
            "five_day": five_day(forecast["periods"], grid, today),
            "air": {"outlook": air.outlook(grid, today), "live": air.live_check(stations)},
            "snow": snow.gather(grid, today, town_temp)}
