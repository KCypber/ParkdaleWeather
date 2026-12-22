"""Builds the public web pages:
  index.html    today's forecast, "on this day" records, all-time records, recent forecasts
  records.html  the record high, low, rain and snow for every day of the year
Only today's forecast is published, which keeps hosting free."""

import html
import json
import shutil
import os
from datetime import date, timedelta

import config
import home
import terms
import about
import alerts_page

INDEX = os.path.join(config.SITE_DIR, "forecasts.json")
esc = html.escape

CSS = """
 body{font-family:system-ui,sans-serif;max-width:820px;margin:0 auto;padding:1rem;
      background:#f4f6f8;color:#1c2833}
 header h1{margin:.2rem 0} header p{margin:0;color:#5d6d7e}
 nav a{margin-right:1rem;color:#2e86c1;font-weight:600;text-decoration:none}
 article,section{background:#fff;border-radius:12px;padding:1rem;margin:1rem 0;box-shadow:0 1px 3px #0002}
 video{width:100%;border-radius:8px;background:#000;margin:.5rem 0}
 .headline{font-weight:600} .alert{color:#b03a2e;font-weight:600}
 h2{margin:.2rem 0 .6rem;font-size:1.1rem} summary{cursor:pointer;color:#2e86c1}
 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:.6rem}
 .stat{background:#f4f6f8;border-radius:8px;padding:.6rem}
 .stat b{display:block;font-size:1.5rem} .stat small{color:#5d6d7e}
 .hot b{color:#c0392b} .cold b{color:#2471a3}
 .watch{background:#fdebd0;border-radius:8px;padding:.5rem .7rem;font-weight:600}
 table{border-collapse:collapse;width:100%;font-size:.9rem}
 th,td{padding:.35rem .4rem;border-bottom:1px solid #e5e8e8;text-align:left}
 th{background:#f4f6f8;position:sticky;top:0} tr.today td{background:#fef9e7;font-weight:600}
 .months a{display:inline-block;margin:.15rem .4rem .15rem 0;color:#2e86c1}
 .note{color:#5d6d7e;font-size:.85rem}
 .air{border-left:6px solid #aab7b8} .air.good{border-color:#27ae60} .air.fair{border-color:#f39c12}
 .air.poor{border-color:#c0392b;background:#fdedec} .air b{font-size:1.1rem}
 .air .rating{font-weight:700;text-transform:uppercase;font-size:.8rem;letter-spacing:.05em}
 .score td.v{font-weight:700} .v.nailed{color:#1e8449} .v.close{color:#b9770e} .v.missed{color:#c0392b}
 .good .rating{color:#1e8449} .fair .rating{color:#b9770e} .poor .rating{color:#c0392b}
"""


def _page(title, body):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Parkdale, Oregon Weather Records</title>
<meta name="description" content="Record highs, lows and snowfall for Parkdale, Oregon and the upper Hood River Valley, for every day of the year.">
<link rel="canonical" href="https://parkdaleweather.com/records.html"><style>{CSS}{terms.NOTICE_CSS}</style></head><body>
<header><h1>{config.TOWN} Weather</h1>
<p>Your daily local forecast for {config.TOWN} and {config.REGION.split(",")[0]}.</p>
<nav><a href="index.html">Today</a><a href="records.html">Weather records</a><a href="about.html">About</a></nav></header>
{body}
{terms.notice()}
<p class="note">Forecasts: National Weather Service.
Records: NOAA, {esc(config.RECORDS_STATION_NAME)}. Satellite: NOAA GOES-West. The voice is AI-generated.</p>
</body></html>"""


def _write(name, text):
    with open(os.path.join(config.SITE_DIR, name), "w") as f:
        f.write(text)


def _deg(v):
    return f"{v:.0f}°" if v is not None else "–"


def _rec(r, unit="°", decimals=0):
    if not r:
        return "–"
    years = ", ".join(map(str, r["years"]))
    return f"{r['value']:.{decimals}f}{unit} <small>({years})</small>"


def _dates(dates):
    return ", ".join(f"{date.fromisoformat(d):%b %-d, %Y}" for d in dates)


# ---------- daily update ----------

def load_items():
    return json.load(open(INDEX)) if os.path.exists(INDEX) else []


def add_forecast(day, script, video_file, data, recs=None, items=None, predicted=None,
                 video_url=None, audio_file=None):
    os.makedirs(config.SITE_DIR, exist_ok=True)
    items = load_items() if items is None else items
    same = next((i for i in items if i["date"] == day.isoformat()), {})
    if not video_url and same.get("video_url"):      # a re-run without video keeps today's forecast
        video_url = same["video_url"]
        data.setdefault("cues", same.get("cues") or [])
    items = [i for i in items if i["date"] != day.isoformat()]
    p = data["forecast"]["periods"][0]
    items.insert(0, {"date": day.isoformat(),
                     "script": script,
                     "headline": f'{p["name"]}: {p["temp"]}°{p["unit"]}',
                     "alerts": [a["event"] for a in data["forecast"]["alerts"]],
                     "predicted": predicted, "video_url": video_url,
                     "audio": audio_file or same.get("audio"),
                     "cues": data.get("cues") or []})
    cutoff = (day - timedelta(days=config.KEEP_DAYS)).isoformat()
    items = [i for i in items if i["date"] >= cutoff]
    json.dump(items, open(INDEX, "w"), indent=2)

    _write("index.html", home.render(data, day, items, video_file,
                                     all_time_html=_all_time(recs),
                                     snotel_table=_snotel_table(data.get("snow"))))
    _write("terms.html", terms.page())
    _write("about.html", about.page())
    _write("alerts.html", alerts_page.page(data["forecast"].get("alerts") or []))
    app = os.path.join(os.path.dirname(__file__), "assets", "app")
    for f in os.listdir(app):                 # install-as-app files: manifest, icons, offline worker
        shutil.copy(os.path.join(app, f), os.path.join(config.SITE_DIR, f))
    if config.MOUNTAIN_PHOTO and os.path.exists(os.path.join("assets", config.MOUNTAIN_PHOTO)):
        shutil.copy(os.path.join("assets", config.MOUNTAIN_PHOTO),
                    os.path.join(config.SITE_DIR, config.MOUNTAIN_PHOTO))
    if recs:
        _write("records.html", render_records(recs, day))


# ---------- home page ----------

def _forecast_card(i, today, video_file):
    d = date.fromisoformat(i["date"])
    alerts = "".join(f'<p class="alert">⚠ {esc(a)}</p>' for a in i["alerts"])
    vid = (f'<video controls preload="metadata" src="{video_file}"></video>'
           if today and video_file else "")
    opened = " open" if today and not vid else ""
    text = esc(i["script"]).replace("\n", "<br>")
    return f"""<article>
  <h2>{d:%A, %B %-d}</h2><p class="headline">{esc(i["headline"])}</p>{alerts}
  {vid}
  <details{opened}><summary>Read the forecast</summary><p>{text}</p></details>
</article>"""


def _air(air):
    if not air or not air.get("outlook"):
        return ""
    live = air.get("live")
    live_html = f'<p class="watch">{esc(live["note"])}</p>' if live and live["inversion_now"] else ""
    tiles = ""
    for d in air["outlook"]:
        r = d["rating"] or "unknown"
        label = {"good": "Mixing well", "fair": "So-so", "poor": "Inversion likely"}.get(r, "No data")
        window = f'<small>Best window: {d["best_window"]}</small>' if d.get("best_window") else ""
        tiles += (f'<div class="stat air {r}"><b>{esc(d["day"])}</b>'
                  f'<span class="rating">{label}</span><br><small>{esc(d["summary"])}</small><br>{window}</div>')
    return f"""<section><h2>Air and smoke outlook</h2>{live_html}<div class="grid">{tiles}</div>
<p class="note">Will smoke clear out of the valley or sit in it? Based on how high and how fast
the air is mixing in the daytime. Always check current burn restrictions before burning.</p></section>"""


def _ft(v):
    return f"{v:,.0f} ft" if v is not None else "–"


def _snow(sn):
    if not sn or not (sn.get("forecast") or sn.get("snotel")):
        return ""
    tiles = ""
    for f in sn.get("forecast", []):
        lo, hi = f["lowest_ft"], f["highest_ft"]
        level = _ft(lo) if abs(hi - lo) < 300 else f"{lo:,.0f}–{hi:,.0f} ft"
        where = ("snow could reach town" if lo <= f["town_elevation_ft"] + 300
                 else "rain in town, snow above")
        town = f'<small>Snow in town: {f["town_snow_in"]}"</small>' if f["town_snow_in"] else ""
        tiles += (f'<div class="stat"><small>{esc(f["day"])}: {where}</small>'
                  f'<b>{level}</b>{town}</div>')
    obs = sn.get("observed")
    if obs:
        val = _ft(obs["snow_level_ft"]) if obs["snow_level_ft"] is not None else "Town and up"
        tiles += (f'<div class="stat cold"><small>Right now (estimated)</small><b>{val}</b>'
                  f'<small>{esc(obs["note"])}</small></div>')
    rows = ""
    for s in sn.get("snotel", []):
        def n(v, unit='"', d=0):
            return f"{v:.{d}f}{unit}" if v is not None else "–"
        chg = s["depth_change_7d_in"]
        chg = (f"+{chg:.0f}\"" if chg and chg > 0 else n(chg)) if chg is not None else "–"
        pct = f'{s["pct_of_normal"]}%' if s["pct_of_normal"] is not None else "–"
        rows += (f'<tr><td>{esc(s["name"])}</td><td>{_ft(s["elevation_ft"])}</td>'
                 f'<td>{n(s["snow_depth_in"])}</td><td>{n(s["new_snow_24h_in"])}</td>'
                 f'<td>{chg}</td><td>{pct}</td><td>{n(s["temp_f"], "°")}</td></tr>')
    table = ("" if not rows else
             "<h2 style='margin-top:1rem'>Mountain snow sites</h2><table>"
             "<tr><th>Site</th><th>Elevation</th><th>Snow depth</th><th>New (24h)</th>"
             "<th>7-day change</th><th>Snowpack vs normal</th><th>Temp</th></tr>"
             f"{rows}</table>")
    return f"""<section><h2>Snow level</h2><div class="grid">{tiles}</div>{table}
<p class="note">Snow level: where rain turns to snow. Forecast from the National Weather Service;
mountain readings from USDA SNOTEL sites, and NOAA for Timberline Lodge. Snowpack vs normal compares snow water with the
site's median for the date.</p></section>"""


def _scorecard(check):
    if not check:
        return ""
    d = date.fromisoformat(check["date"])
    if check["status"] != "done" or not check["rows"]:
        return (f'<section><h2>How\'d we do? {d:%A}</h2>'
                f'<p class="note">{esc(check.get("note", "Nothing to check yet."))}</p></section>')
    rows = ""
    for r in check["rows"]:
        u = '"' if r.get("unit") == "in" else "°"
        fmt = (lambda v: f"{v:.1f}{u}") if u == '"' else (lambda v: f"{v:.0f}{u}")
        cls = ("nailed" if r["verdict"] == "Nailed it" else
               "close" if r["verdict"] == "Close" else "missed")
        rows += (f'<tr><td>{esc(r["what"])}</td><td>{fmt(r["forecast"])}</td>'
                 f'<td>{fmt(r["actual"])}</td><td class="v {cls}">{esc(r["verdict"])}</td></tr>')
    run = check.get("running")
    run_html = (f' Over the last {run["checks"]} checks, temperatures have been off by '
                f'{run["avg_miss_deg"]}° on average.' if run else "")
    return f"""<section class="score"><h2>How'd we do? {d:%A}</h2><table>
<tr><th></th><th>Forecast</th><th>Actual</th><th></th></tr>{rows}</table>
<p class="note">Measured by {esc(check["source"])}.{run_html}</p></section>"""


def _snotel_table(sn):
    html_ = _snow(sn)
    start = html_.find("<h2 style")
    if start < 0:
        return ""
    end = html_.find("</table>") + len("</table>")
    return '<div class="card">' + html_[start:end] + "</div>"


def _on_this_day(otd):
    if not otd:
        return ""
    watch = "".join(f'<p class="watch">Record watch: {esc(w)}</p>' for w in otd["record_watch"])
    snow = (f'<div class="stat"><small>Most snow</small><b>{otd["snowiest"]["value"]:.1f}"</b>'
            f'<small>{", ".join(map(str, otd["snowiest"]["years"]))}</small></div>'
            if otd.get("snowiest") else "")
    rain = (f'<div class="stat"><small>Most rain</small><b>{otd["wettest"]["value"]:.2f}"</b>'
            f'<small>{", ".join(map(str, otd["wettest"]["years"]))}</small></div>'
            if otd.get("wettest") else "")
    rh, rl = otd["record_high"], otd["record_low"]
    return f"""<section><h2>On this day in {config.TOWN}: {esc(otd["date"])}</h2>{watch}
<div class="grid">
 <div class="stat"><small>Typical high / low</small><b>{_deg(otd["typical_high"])} / {_deg(otd["typical_low"])}</b><small>1991–2020 average</small></div>
 <div class="stat hot"><small>Record high</small><b>{_deg(rh and rh["value"])}</b><small>{", ".join(map(str, rh["years"])) if rh else ""}</small></div>
 <div class="stat cold"><small>Record low</small><b>{_deg(rl and rl["value"])}</b><small>{", ".join(map(str, rl["years"])) if rl else ""}</small></div>
 {snow}{rain}
</div><p class="note">Records since {otd["records_since"]}. <a href="records.html">See every day of the year →</a></p></section>"""


def _all_time(recs):
    if not recs:
        return ""
    a = recs["all_time"]
    def stat(cls, label, key, fmt):
        r = a.get(key)
        if not r:
            return ""
        return (f'<div class="stat {cls}"><small>{label}</small><b>{fmt(r["value"])}</b>'
                f'<small>{_dates(r["dates"])}</small></div>')
    return f"""<section><h2>All-time {config.TOWN} records</h2><div class="grid">
 {stat("hot", "Hottest", "hottest", lambda v: f"{v:.0f}°F")}
 {stat("cold", "Coldest", "coldest", lambda v: f"{v:.0f}°F")}
 {stat("cold", "Snowiest day", "snowiest_day", lambda v: f'{v:.1f}"')}
 {stat("", "Wettest day", "wettest_day", lambda v: f'{v:.2f}"')}
</div><p class="note">Since {date.fromisoformat(recs["since"]):%B %Y}.</p></section>"""


def render_home(items, video_file, otd, recs, air=None, snow=None, check=None):
    cards = [_forecast_card(i, n == 0, video_file)
             for n, i in enumerate(items[:config.SHOW_RECENT + 1])]
    body = ((cards[0] if cards else "") + _air(air) + _snow(snow) + _scorecard(check)
            + _on_this_day(otd) + _all_time(recs))
    if len(cards) > 1:
        body += "<h2>Recent forecasts</h2>" + "".join(cards[1:])
    return _page(f"{config.TOWN} Weather", body)


# ---------- records page ----------

def render_records(recs, today):
    by_month = {}
    for key, r in recs["days"].items():
        by_month.setdefault(int(key[:2]), []).append((key, r))

    months = '<p class="months">' + "".join(
        f'<a href="#m{m}">{date(2000, m, 1):%b}</a>' for m in sorted(by_month)) + "</p>"
    tables = ""
    for m in sorted(by_month):
        rows = ""
        for key, r in by_month[m]:
            cls = ' class="today"' if key == f"{today:%m-%d}" else ""
            rows += (f'<tr{cls}><td>{date(2000, m, int(key[3:])):%b %-d}</td>'
                     f'<td>{_deg(r["typical_high"])} / {_deg(r["typical_low"])}</td>'
                     f'<td>{_rec(r["record_high"])}</td><td>{_rec(r["record_low"])}</td>'
                     f'<td>{_rec(r["wettest"], chr(34), 2)}</td>'
                     f'<td>{_rec(r["snowiest"], chr(34), 1)}</td></tr>')
        tables += (f'<section id="m{m}"><h2>{date(2000, m, 1):%B}</h2><table>'
                   "<tr><th>Date</th><th>Typical high / low</th><th>Record high</th>"
                   "<th>Record low</th><th>Most rain</th><th>Most snow</th></tr>"
                   f"{rows}</table></section>")

    intro = (f"<section><h2>{config.TOWN} weather records, day by day</h2>"
             f"<p>Records from {date.fromisoformat(recs['since']):%B %Y} to "
             f"{date.fromisoformat(recs['through']):%B %-d, %Y}, measured at "
             f"{esc(recs['station'])}. Years in brackets are when each record was set; "
             "ties list every year. Typical highs and lows are the 1991–2020 average. "
             "Older records can have gaps, so a few days may be missing.</p>"
             f"{months}</section>")
    return _page(f"{config.TOWN} Weather Records", intro + _all_time(recs) + tables)
