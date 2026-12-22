"""Daily true-color picture of Mount Hood from NASA satellites ("snow on the mountain
from space").

GOES (the live loop) sees the area every few minutes but only at about half a mile to a
mile per pixel. NASA's polar-orbiting satellites pass once or twice a day and see much
finer detail (MODIS: about 250 m, VIIRS: about 375 m), enough to see the snow line on
the mountain on a clear day.

Pictures come from NASA GIBS (the service behind NASA Worldview): free, no key. Because the
area is given in latitude and longitude, town and the summit are marked exactly.
Saves docs/space-snow.jpg and docs/space-snow.json (which day and satellite).
"""

import io
import json
import os
from datetime import date, timedelta

import requests
from PIL import Image, ImageDraw, ImageFont, ImageStat

import config

WMS = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
# Sharpest first; the next is tried when a picture is missing (gaps between passes).
LAYERS = [
    ("MODIS_Terra_CorrectedReflectance_TrueColor", "NASA Terra (MODIS)"),
    ("MODIS_Aqua_CorrectedReflectance_TrueColor", "NASA Aqua (MODIS)"),
    ("VIIRS_NOAA20_CorrectedReflectance_TrueColor", "NOAA-20 (VIIRS)"),
    ("VIIRS_SNPP_CorrectedReflectance_TrueColor", "Suomi NPP (VIIRS)"),
]
SUMMIT = config.SUMMIT_LATLON
W = 900


def _box():
    s, w, n, e = config.SPACE_BOX          # south, west, north, east
    # keep the picture's shape true to the ground (a degree of longitude is shorter here)
    import math
    km_w = (e - w) * 111.0 * math.cos(math.radians((s + n) / 2))
    km_h = (n - s) * 111.0
    return s, w, n, e, round(W * km_h / km_w)


def _xy(lat, lon, s, w, n, e, h):
    return (lon - w) / (e - w) * W, (n - lat) / (n - s) * h


def fetch(day, layer, s, w, n, e, h):
    r = requests.get(WMS, params={
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": layer,
        "STYLES": "", "CRS": "EPSG:4326", "BBOX": f"{s},{w},{n},{e}",
        "WIDTH": W, "HEIGHT": h, "FORMAT": "image/jpeg", "TIME": day.isoformat()},
        headers={"User-Agent": config.USER_AGENT}, timeout=60)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
        return None
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    # Missing swaths come back black; skip pictures that are mostly empty.
    dark = sum(1 for p in img.resize((60, 60)).getdata() if sum(p) < 30) / 3600
    return None if dark > 0.25 else img


def mark(img, s, w, n, e, h, caption):
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=22)
        small = ImageFont.load_default(size=17)
    except TypeError:                     # older Pillow
        font = small = ImageFont.load_default()
    tx, ty = _xy(config.LAT, config.LON, s, w, n, e, h)
    d.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), outline="white", width=3)
    d.ellipse((tx - 4, ty - 4, tx + 4, ty + 4), fill="#f5b041")
    d.text((tx + 14, ty - 12), config.TOWN, font=font, fill="white",
           stroke_width=3, stroke_fill="black")
    sx, sy = _xy(*SUMMIT, s, w, n, e, h)
    d.polygon([(sx, sy - 10), (sx - 9, sy + 7), (sx + 9, sy + 7)], outline="white", width=3)
    d.text((sx + 14, sy - 12), config.MOUNTAIN_NAME, font=font, fill="white",
           stroke_width=3, stroke_fill="black")
    d.text((10, h - 28), caption, font=small, fill="white", stroke_width=3, stroke_fill="black")
    return img


CLEAR_MAX = 40      # % midday cloud cover: above this the picture is mostly white cloud tops


def midday_cloud(today, days_back=4):
    """Average cloud cover over town around the satellite passes (10am-2pm), by day."""
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": config.LAT, "longitude": config.LON, "hourly": "cloud_cover",
        "past_days": days_back, "forecast_days": 1, "timezone": "America/Los_Angeles"},
        timeout=45)
    r.raise_for_status()
    hrs = r.json()["hourly"]
    by_day = {}
    for t, c in zip(hrs["time"], hrs["cloud_cover"]):
        if c is not None and 10 <= int(t[11:13]) <= 14:
            by_day.setdefault(t[:10], []).append(c)
    return {d: sum(v) / len(v) for d, v in by_day.items()}


def main(today=None):
    today = today or date.today()
    s, w, n, e, h = _box()
    cloud = {}
    for attempt in range(3):
        try:
            cloud = midday_cloud(today)
            break
        except Exception as ex:
            print(f"Cloud check try {attempt + 1} failed ({ex}).")
    clear_days = [today - timedelta(days=b) for b in range(0, 4)
                  if cloud.get((today - timedelta(days=b)).isoformat(), 100) <= CLEAR_MAX]
    print("Midday cloud cover:", {d: round(c) for d, c in sorted(cloud.items())})
    if not clear_days:
        json.dump({"clear": False}, open(os.path.join(config.SITE_DIR, "space-snow.json"), "w"))
        print("No clear day lately: NASA picture hidden.")
        return
    for day in clear_days:                          # newest clear day first
        for layer, name in LAYERS:
            try:
                img = fetch(day, layer, s, w, n, e, h)
            except Exception as ex:
                print(f"NASA {layer} {day}: {ex}")
                continue
            if img:
                caption = f"{name} · {day:%b %-d, %Y}"
                mark(img, s, w, n, e, h, caption).save(
                    os.path.join(config.SITE_DIR, "space-snow.jpg"), quality=88)
                json.dump({"date": day.isoformat(), "satellite": name, "clear": True,
                           "cloud_pct": round(cloud.get(day.isoformat(), 0))},
                          open(os.path.join(config.SITE_DIR, "space-snow.json"), "w"))
                print(f"Saved NASA picture: {caption}.")
                return
    json.dump({"clear": False}, open(os.path.join(config.SITE_DIR, "space-snow.json"), "w"))
    print("No NASA picture for the clear days: hidden.")


if __name__ == "__main__":
    os.makedirs(config.SITE_DIR, exist_ok=True)
    main()
