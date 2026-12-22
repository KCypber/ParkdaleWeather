"""Writes docs/now.json with the current temperature, so the page can show 'right now'.

Runs every 20 minutes with the satellite job. The page reads this file in the browser,
so the number stays fresh between the once-a-day forecast builds.
"""
import json
import os
from datetime import datetime, timezone

import requests

import config


def main():
    for attempt in range(3):
        try:
            return _fetch()
        except requests.RequestException as e:
            print(f"Try {attempt + 1}: {e}")
    raise RuntimeError("Open-Meteo didn't answer")


def _fetch():
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": config.LAT, "longitude": config.LON,
        "current": "temperature_2m,apparent_temperature,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m",
        "wind_speed_unit": "mph",
        "hourly": "pressure_msl", "past_hours": 3, "forecast_hours": 1,
        "temperature_unit": "fahrenheit", "timezone": "UTC"}, timeout=45)
    r.raise_for_status()
    cur = r.json()["current"]
    hp = [v for v in r.json()["hourly"]["pressure_msl"] if v is not None]
    change = cur["pressure_msl"] - hp[0] if hp else 0          # hPa over ~3 hours
    trend = "rising" if change >= 1 else "falling" if change <= -1 else "steady"
    out = {"temp": round(cur["temperature_2m"]),
           "wind": round(cur["wind_speed_10m"]), "gust": round(cur["wind_gusts_10m"]),
           "wind_from": "N NE E SE S SW W NW".split()[round(cur["wind_direction_10m"] / 45) % 8],
           "pressure_in": round(cur["pressure_msl"] * 0.02953, 2), "trend": trend,
           "feels": round(cur["apparent_temperature"]),
           "time": datetime.now(timezone.utc).isoformat(timespec="minutes")}
    try:                       # the real station in town beats the model's estimate
        import agrimet
        got = agrimet.latest()
        if got:
            out["station"] = True
            out["temp"], out["temp_time"] = round(got["temp"]), got["time"].isoformat(timespec="minutes")
            if got["wind"] is not None:
                out["wind"], out["gust"] = round(got["wind"]), round(got["gust"] or got["wind"])
                if got["dir"] is not None:
                    out["wind_from"] = "N NE E SE S SW W NW".split()[round(got["dir"] / 45) % 8]
            print("Using the Parkdale station.")
    except Exception as e:
        print("Parkdale station skipped:", e)
    os.makedirs(config.SITE_DIR, exist_ok=True)
    with open(os.path.join(config.SITE_DIR, "now.json"), "w") as f:
        json.dump(out, f)
    print(f"Now: {out['temp']}°F (feels {out['feels']}°F), {out['pressure_in']} in, {trend}")


if __name__ == "__main__":
    import net
    net.install()
    try:
        main()
    except Exception as e:          # never break the site over this
        print("Current temperature skipped:", e)
