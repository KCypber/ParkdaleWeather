"""Draws the Mount Hood snow-level graphic as an SVG.

Default: a drawn Mount Hood, seen from town, with forest, rock and snow, the
snow painted down to the forecast snow level, horizontal elevation lines, the town
and the SNOTEL snow sites marked, and falling snow or rain when it's stormy.

Picture mode (the default now): MOUNTAIN_PHOTO in config.py points to the Mount Hood
illustration in assets/. Its traced outline (assets/hood.json) lets the day's snow be
painted onto the mountain only, down to the snow level. Heights use a straight scale set
by PHOTO_TOP_FT / PHOTO_BOTTOM_FT, lined up so the summit sits at 11,239 ft. It's an
approximation: a picture has perspective, so the lines are a guide, not a survey.
To go back to the drawn mountain, set MOUNTAIN_PHOTO = "".
"""

import json
import os
import random
from html import escape

import config

W, H = 800, 460
PAD = 46          # a strip of ground under the picture, so low snow-level labels aren't cut off
TOP_FT, BOTTOM_FT = 13000, 1500
SUMMIT_FT = config.SUMMIT_FT

# Simple stand-in silhouette, only used if the picture is missing: (x, elevation in feet)
PROFILE = [(0, 3900), (110, 4800), (200, 5800), (290, 7000), (370, 8300), (430, 9700),
           (470, 10700), (505, SUMMIT_FT), (540, 10500), (590, 9200), (650, 7900), (720, 6700),
           (800, 5700)]


BREAK_FT, LOW_SHARE = 7000, 0.62
_PHOTO = False      # set while drawing over a photo: then heights use a straight scale


def y(ft, top=None, bottom=None):
    """Elevation to picture height. For the drawing, the lower slopes (where the snow
    level usually sits) get more room than the summit. For a photo it's a straight scale."""
    if _PHOTO:
        top, bottom = config.PHOTO_TOP_FT, config.PHOTO_BOTTOM_FT
        return (top - ft) / (top - bottom) * H
    h = H - 60
    if config.MOUNTAIN_TRUE_SCALE:
        top, bottom = (top, bottom) if _PHOTO else (TOP_FT, BOTTOM_FT)
        return 30 + (top - ft) / (top - bottom) * h
    if ft <= BREAK_FT:
        return H - 30 - (ft - BOTTOM_FT) / (BREAK_FT - BOTTOM_FT) * LOW_SHARE * h
    return H - 30 - LOW_SHARE * h - (ft - BREAK_FT) / (TOP_FT - BREAK_FT) * (1 - LOW_SHARE) * h


def _left_slope_x(ft):
    """x position on the left (south-west) slope at a given elevation."""
    pts = [p for p in PROFILE if p[0] <= 505]
    for (x1, e1), (x2, e2) in zip(pts, pts[1:]):
        if e1 <= ft <= e2 and e2 != e1:
            return x1 + (ft - e1) * (x2 - x1) / (e2 - e1)
    return 505


def _condition(data):
    p = data["forecast"]["periods"][0]
    text = (p.get("detail") or "").lower()
    wet = (p.get("rain_chance") or 0) >= 50
    return wet, ("snow" in text), ("rain" in text)


def _lines(top, bottom, label_x):
    out = ""
    step = 1000
    ft = (bottom // step + 1) * step
    while ft < min(top, 13000):
        yy = y(ft, top, bottom)
        label = not (ft % 2000 and (_PHOTO or config.MOUNTAIN_TRUE_SCALE or ft >= BREAK_FT))
        out += (f'<line x1="0" x2="{W}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#fff" '
                f'stroke-opacity="{".35" if label else ".18"}" stroke-dasharray="4 6"/>')
        if label:
            out += f'<text x="{label_x}" y="{yy - 5:.1f}" text-anchor="end" class="el">{ft:,} ft</text>'
        ft += step
    return out


def _level_line(ft, label, dashed, top, bottom, color):
    yy = y(ft, top, bottom)
    dash = ' stroke-dasharray="10 6"' if dashed else ""
    return (f'<line x1="0" x2="{W}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{color}" '
            f'stroke-width="3"{dash}/>'
            f'<text x="24" y="{min(yy + 5, H + PAD - 12):.1f}" class="pill" stroke="{color}">{escape(label)}</text>')


def _precip(level_ft, snow_text, rain_text):
    rnd = random.Random(7)
    out = ""
    for _ in range(140):
        x, yy = rnd.uniform(0, W), rnd.uniform(20, H - 40)
        ft = (config.PHOTO_TOP_FT - yy / H * (config.PHOTO_TOP_FT - config.PHOTO_BOTTOM_FT) if _PHOTO
              else TOP_FT - (yy - 30) / (H - 60) * (TOP_FT - BOTTOM_FT))
        snowing_here = ft >= level_ft if level_ft else snow_text
        if snowing_here and (snow_text or level_ft):
            out += f'<circle cx="{x:.0f}" cy="{yy:.0f}" r="{rnd.uniform(1.2, 2.6):.1f}" fill="#fff" opacity=".85"/>'
        elif rain_text or level_ft:
            out += (f'<line x1="{x:.0f}" y1="{yy:.0f}" x2="{x - 3:.0f}" y2="{yy + 11:.0f}" '
                    f'stroke="#d6eaf8" stroke-width="1.4" opacity=".7"/>')
    return out


def svg(data):
    sn = data.get("snow") or {}
    fc = {f["day"]: f for f in sn.get("forecast", [])}
    today, tomorrow = fc.get("Today"), fc.get("Tomorrow")
    level = today["lowest_ft"] if today else (sn.get("observed") or {}).get("snow_level_ft")
    wet, snow_text, rain_text = _condition(data)
    global _PHOTO, H
    photo = getattr(config, "MOUNTAIN_PHOTO", "")
    if photo and not (os.path.exists(os.path.join("assets", photo))
                      and os.path.exists(config.MOUNTAIN_OUTLINE)):
        print(f"Mountain picture or outline missing from assets/, using the drawn mountain.")
        photo = ""
    _PHOTO = bool(photo)

    if photo:
        # The picture, with today's snow painted onto the mountain (inside its traced outline)
        # down to the snow level.
        shape = json.load(open(config.MOUNTAIN_OUTLINE))
        H = shape["height"]
        top, bottom = config.PHOTO_TOP_FT, config.PHOTO_BOTTOM_FT
        outline = "M" + " L".join(f"{x},{yy}" for x, yy in shape["outline"]) + f" L{W},{H} L0,{H} Z"
        sx, sy = shape["summit"]
        snow_y = y(level) if level else y(SUMMIT_FT - 600)
        storm = f'<rect width="{W}" height="{H}" fill="#5d6d7e" opacity=".28"/>' if wet else ""
        scene = f"""
<defs>
 <clipPath id="mtn"><path d="{outline}"/></clipPath>
 <linearGradient id="snowfade" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff" stop-opacity=".8"/><stop offset=".93" stop-color="#f4f8fb" stop-opacity=".68"/>
  <stop offset="1" stop-color="#f4f8fb" stop-opacity="0"/></linearGradient>
</defs>
<image href="{escape(photo)}" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none"/>
{storm}
<rect x="0" y="0" width="{W}" height="{snow_y + 10:.1f}" fill="url(#snowfade)" clip-path="url(#mtn)"/>
<text x="{sx}" y="{sy - 12:.1f}" text-anchor="middle" class="lbl">{config.MOUNTAIN_NAME} · {config.SUMMIT_FT:,} ft</text>"""
    else:
        H = 460
        top, bottom = TOP_FT, BOTTOM_FT
        path = "M0,{H} ".format(H=H) + " ".join(f"L{x},{y(e):.1f}" for x, e in PROFILE) + f" L{W},{H} Z"
        sky = "#7f8c8d,#bdc3c7" if wet else "#5dade2,#d6eaf8"
        snow_y = y(level) if level else y(SUMMIT_FT - 1500)
        scene = f"""
<defs>
 <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{sky.split(',')[0]}"/><stop offset="1" stop-color="{sky.split(',')[1]}"/></linearGradient>
 <linearGradient id="slope" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#6c7a89"/><stop offset=".45" stop-color="#566573"/>
  <stop offset=".62" stop-color="#2e5e3e"/><stop offset="1" stop-color="#1e4229"/></linearGradient>
 <linearGradient id="snowfade" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff"/><stop offset=".92" stop-color="#f4f8fb"/>
  <stop offset="1" stop-color="#f4f8fb" stop-opacity="0"/></linearGradient>
 <clipPath id="mtn"><path d="{path}"/></clipPath>
</defs>
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<path d="{path}" fill="url(#slope)"/>
<rect x="0" y="0" width="{W}" height="{snow_y + 14:.1f}" fill="url(#snowfade)" clip-path="url(#mtn)"/>
<path d="M505,{y(SUMMIT_FT):.1f} L530,{y(12150):.1f} L565,{y(11400):.1f} L605,{y(10000):.1f} L650,{y(8400):.1f} L700,{y(6700):.1f} L750,{y(5200):.1f} L800,{y(4300):.1f} L800,{H} L560,{H} L540,{y(6000):.1f} L520,{y(9000):.1f} Z" fill="#1b2f45" opacity=".16"/>
<path d="M470,{y(11800):.1f} L452,{y(9800):.1f} L462,{y(8200):.1f} M540,{y(11900):.1f} L572,{y(10200):.1f} L590,{y(8800):.1f} M500,{y(12000):.1f} L507,{y(10400):.1f}" stroke="#aab7b8" stroke-width="2" fill="none" opacity=".55"/>
<text x="505" y="{y(SUMMIT_FT) - 10:.1f}" text-anchor="middle" class="lbl">{config.MOUNTAIN_NAME} · {config.SUMMIT_FT:,} ft</text>"""

    marks = ""
    # town
    tx, ty = (600 if photo else 70), y(config.TOWN_ELEVATION_FT, top, bottom)
    label_y = ty - 14 if photo else ty + 24
    marks += (f'<circle cx="{tx}" cy="{ty:.1f}" r="7" fill="#f5b041" stroke="#fff" stroke-width="2"/>'
              f'<text x="{tx}" y="{label_y:.1f}" text-anchor="middle" class="lbl">{escape(config.TOWN)}</text>')
    # SNOTEL sites
    for i, s in enumerate(sorted(sn.get("snotel", []), key=lambda s: s.get("elevation_ft") or 0)):
        if not s.get("elevation_ft"):
            continue
        sx = _left_slope_x(s["elevation_ft"]) if not photo else 392
        sy = y(s["elevation_ft"], top, bottom)
        depth = f' · {s["snow_depth_in"]:.0f}" deep' if s.get("snow_depth_in") is not None else ""
        ly = sy - 14 - i * 30
        for f in [today, tomorrow]:              # keep labels clear of the snow-level lines
            if f and abs(ly + 3 - y(f["lowest_ft"], top, bottom)) < 15:
                ly = y(f["lowest_ft"], top, bottom) - 22
        marks += (f'<line x1="{sx:.0f}" y1="{sy:.1f}" x2="{sx + 14:.0f}" y2="{ly + 4:.1f}" stroke="#1b2f45" stroke-width="1.5"/>'
                  f'<circle cx="{sx:.0f}" cy="{sy:.1f}" r="5" fill="#2471a3" stroke="#fff" stroke-width="2"/>'
                  f'<text x="{sx + 18:.0f}" y="{ly + 8:.1f}" class="lbl sm site">'
                  f'{escape(s["name"])}{depth}</text>')

    # Sno-Parks: small markers at their elevations (drawn last so lines don't cover them)
    parks = ""
    for n, (name, elev, px) in enumerate(getattr(config, "SNO_PARKS", []), 1):
        py = y(elev, top, bottom)
        if not photo:
            px = _left_slope_x(elev) - 40 if px < 400 else px
        col = config.PARK_COLORS[(n - 1) % len(config.PARK_COLORS)]
        parks += (f'<circle cx="{px}" cy="{py:.1f}" r="9" class="pdot" fill="{col}" stroke="#fff" stroke-width="2"/>'
                  f'<text x="{px}" y="{py:.1f}" class="pnum" text-anchor="middle" dominant-baseline="central">{n}</text>'
                  f'<text x="{px}" y="{py - 11:.1f}" text-anchor="middle" class="lbl parklbl">'
                  f'{escape(name)} {elev:,}\'</text>')

    levels = ""
    if today:
        levels += _level_line(today["lowest_ft"], f"Snow level today · {today['lowest_ft']:,.0f} ft",
                              False, top, bottom, "#1f618d")
    if tomorrow and (not today or (abs(tomorrow["lowest_ft"] - today["lowest_ft"]) >= 700
                                   and max(tomorrow["lowest_ft"], today["lowest_ft"]) > config.TOWN_ELEVATION_FT)):
        levels += _level_line(tomorrow["lowest_ft"], f"Tomorrow · {tomorrow['lowest_ft']:,.0f} ft",
                              True, top, bottom, "#7d3c98")

    precip = _precip(level, snow_text, rain_text) if wet else ""
    ground = f'<rect x="0" y="{H - 1}" width="{W}" height="{PAD + 1}" fill="#3e5049"/>'
    return f"""<svg viewBox="0 0 {W} {H + PAD}" xmlns="http://www.w3.org/2000/svg" role="img"
 aria-label="{config.MOUNTAIN_NAME} with today's snow level" class="mtn">
<style>
 .el{{font:700 12px system-ui,sans-serif;fill:#fff;paint-order:stroke;stroke:#0007;stroke-width:3px}}
 .lbl{{font:700 14px system-ui,sans-serif;fill:#fff;paint-order:stroke;stroke:#0006;stroke-width:3px}}
 .sm{{font-size:12px}}
 .site{{fill:#1b2f45;stroke:#fff;stroke-width:4px}}
 .parklbl{{display:none}}
 .pnum{{font:800 11px system-ui,sans-serif;fill:#fff}}
 .pill{{font:700 14px system-ui,sans-serif;fill:#fff;paint-order:stroke;stroke-width:14px;
        stroke-linejoin:round}}
 @media (max-width:600px){{
  .el{{font-size:22px}} .lbl{{font-size:26px}} .sm{{font-size:17px}} .pill{{font-size:25px;stroke-width:20px}}
  .parklbl{{display:none}}
  .pdot{{r:15px}} .pnum{{font-size:18px}}
 }}
</style>
{scene}
{ground}
{_lines(top, bottom, W - 8)}
{'' if photo or config.MOUNTAIN_TRUE_SCALE else f'<text x="{W - 8}" y="{H - 8}" text-anchor="end" class="el sm" opacity=".7">heights stretched below 7,000 ft</text>'}
{precip}
{marks}
{levels}
{parks}
</svg>"""
