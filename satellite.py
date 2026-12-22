"""Zoomed-in satellite loop around Parkdale.

Every run downloads the latest frames of NOAA's GOES-West "Pacific Northwest" view
(GeoColor: true color by day, infrared clouds and city lights at night), crops them to
a box around Mount Hood and the Gorge, marks Parkdale, and saves a small looping
animation to docs/sat-loop.webp plus the newest still frame to docs/sat-latest.jpg.

Run it with --calibrate to save one full, uncropped frame to docs/sat-calibrate.jpg,
which is used to set SAT_CROP and SAT_TOWN_XY in config.py.
"""

import io
import os
import re
import sys

import requests
from PIL import Image, ImageDraw, ImageFilter

import config

BAND = config.SAT_BAND          # "GEOCOLOR" (true color) or "13" (infrared, day and night)
BASE = f"https://cdn.star.nesdis.noaa.gov/GOES18/ABI/SECTOR/pnw/{BAND}/"
HEADERS = {"User-Agent": config.USER_AGENT}


def frame_urls():
    """Newest frames, oldest first, from NOAA's file listing. Uses the sharper 2400px
    pictures when NOAA has them, otherwise 1200px. Returns (urls, scale vs 1200px)."""
    html = requests.get(BASE, headers=HEADERS, timeout=60).text
    for size, scale in (("2400x2400", 2), ("1200x1200", 1)):
        names = sorted(set(re.findall(rf"\d{{11}}_GOES18-ABI-pnw-{BAND}-{size}\.jpg", html)))
        if names:
            step = config.SAT_FRAME_STEP
            picked = names[-config.SAT_FRAMES * step::step]
            return [BASE + n for n in picked], scale
    return [], 1


def get(url):
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def crop(img, scale=1):
    x0, y0, x1, y1 = (v * scale for v in config.SAT_CROP)
    out = img.crop((x0, y0, x1, y1)).resize((config.SAT_OUT_PX, config.SAT_OUT_PX),
                                            Image.LANCZOS)
    out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    tx, ty = (v * scale for v in config.SAT_TOWN_XY)
    s = config.SAT_OUT_PX / (x1 - x0)
    px, py = (tx - x0) * s, (ty - y0) * s
    d = ImageDraw.Draw(out)
    d.ellipse((px - 7, py - 7, px + 7, py + 7), outline="white", width=3)
    d.ellipse((px - 3, py - 3, px + 3, py + 3), fill="#f5b041")
    return out


def main():
    os.makedirs(config.SITE_DIR, exist_ok=True)
    if "--calibrate" in sys.argv:
        get(BASE + "1200x1200.jpg").save(os.path.join(config.SITE_DIR, "sat-calibrate.jpg"),
                                       quality=90)
        print("Saved calibration frame.")
        return
    try:
        urls, scale = frame_urls()
        print(f"Using {1200 * scale}px NOAA frames.")
        frames = [crop(get(u), scale) for u in urls]
    except Exception as e:
        print(f"Satellite frames unavailable ({e}).")
        return
    if not frames:
        print("No satellite frames found.")
        return
    frames[-1].save(os.path.join(config.SITE_DIR, "sat-latest.jpg"), quality=85)
    # Hold the newest frame a bit longer so the eye lands on "now".
    durations = [config.SAT_FRAME_MS] * (len(frames) - 1) + [config.SAT_FRAME_MS * 4]
    frames[0].save(os.path.join(config.SITE_DIR, "sat-loop.webp"), save_all=True,
                   append_images=frames[1:], duration=durations, loop=0, quality=70,
                   method=4)
    print(f"Saved satellite loop of {len(frames)} frames.")


if __name__ == "__main__":
    main()
