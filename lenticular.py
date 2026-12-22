"""Will there be lenticular (lens-shaped cap) clouds on Mount Hood, and will we see them?

They need three things at summit height (the 700 and 600 hPa levels, about 10,000 to
14,000 ft): strong wind, stable air so it flows over the peak in waves, and a moist (but
not saturated) layer. To be worth mentioning, the mountain also has to be visible from
town: little low cloud and no precipitation. Daylight hours only.
"""
from datetime import timedelta

import requests

import config

URL = "https://api.open-meteo.com/v1/forecast"
FIELDS = ["wind_speed_700hPa", "wind_speed_600hPa", "relative_humidity_700hPa",
          "relative_humidity_600hPa", "temperature_700hPa", "temperature_500hPa",
          "cloud_cover_low", "precipitation"]


def outlook(today):
    r = requests.get(URL, params={
        "latitude": config.LAT, "longitude": config.LON, "hourly": ",".join(FIELDS),
        "wind_speed_unit": "mph", "timezone": "America/Los_Angeles", "forecast_days": 3},
        timeout=30)
    r.raise_for_status()
    return rate(r.json()["hourly"], today)


def rate(h, today):
    out = []
    for offset, label in ((0, "Today"), (1, "Tomorrow")):
        d = (today + timedelta(days=offset)).isoformat()
        good = 0
        for i, t in enumerate(h["time"]):
            if not t.startswith(d) or not 9 <= int(t[11:13]) <= 16:
                continue
            g = lambda k: h[k][i]
            if None in (g(k) for k in FIELDS):
                continue
            wind = max(g("wind_speed_700hPa"), g("wind_speed_600hPa"))
            moist = 55 <= max(g("relative_humidity_700hPa"), g("relative_humidity_600hPa")) <= 95
            stable = g("temperature_700hPa") - g("temperature_500hPa") < 17
            visible = g("cloud_cover_low") < 40 and g("precipitation") == 0
            if wind >= 25 and moist and stable and visible:
                good += 1
        chance = "likely" if good >= 4 else "possible" if good >= 2 else None
        if chance:
            out.append({"day": label, "chance": chance, "hours": good})
    return out
