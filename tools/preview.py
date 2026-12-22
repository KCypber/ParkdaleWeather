"""Builds the site with live data but no script or audio cost, and tests the low correction.
Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import net; net.install()
import config, agrimet, valley, weather, scorecard, models, webpage, records
P = lambda *a: print("PRE", *a)
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
data = weather.gather(today)
P("temp now", data["forecast"]["temp_now"], data["forecast"].get("temp_now_source"))
P("five", [(d["label"], d["high"], d["low"], d["snow_in"]) for d in data["five_day"]])
P("snow", data["snow"].get("forecast"), [(s["name"], s["snow_depth_in"], s["new_snow_24h_in"], s.get("depth_note"), s["pct_of_normal"]) for s in data["snow"]["snotel"]], data["snow"].get("town_depth_in"), data["snow"].get("park_depth_in"))
P("aqi", data["aqi"]["now"], data["aqi"].get("source")) if data["aqi"] else P("no aqi")
recs = records.load(); P("records", recs["since"], recs["through"], recs["all_time"], recs["days"]["12-21"])
data["on_this_day"] = records.on_this_day(recs, today, data["forecast"])
items = webpage.load_items()
for b in (1, 2, 3): P("actual", today - timedelta(days=b), scorecard.actual(today - timedelta(days=b)))
data["models"] = models.run(data, today, items); P("models", data["models"]["tomorrow"])
data["cues"] = []
webpage.add_forecast(today, "This is a preview. The first real spoken forecast is made after launch.", None, data, recs, items, scorecard.prediction(data, today))
if "--test-lows" not in sys.argv:
    sys.exit()
meas = agrimet.morning_lows(); hist = agrimet.history(today - timedelta(days=92)); highs = {r["DATE"]: r["TMAX"] for r in hist}
P("mornings", len(meas))
valley.HISTORY_DAYS = 30
import requests
def past(m, lead):
    h = valley._get(valley.PAST, models=m, past_days=92, forecast_days=1, hourly=f"temperature_2m_previous_day{lead}")
    return h["time"], h[f"temperature_2m_previous_day{lead}"]
F, G = {}, {}
for m in valley.MODELS:
    try: t, v = past(m, 1)
    except Exception as e: P(m, "no history", e); continue
    F[m] = valley.morning_lows(t, v)
    d = {}
    for a, b in zip(t, v):
        if b is not None: d.setdefault(a[:10], []).append(b)
    G[m] = {k: max(x) for k, x in d.items() if len(x) >= 23}
mean = lambda x: sum(x) / len(x)
E = {}
for d in sorted(meas):
    now = {m: F[m][d] for m in F if d in F[m]}; b = {m: valley.habit(F[m], meas, d) for m in now}
    if valley.NBM not in now or len(now) < 4 or any(x is None for x in b.values()): continue
    o = meas[d]; rest = [m for m in now if m != valley.NBM]
    for k, x in {"plain others": mean([now[m] for m in rest]), "NBM": now[valley.NBM], "all corrected": mean([now[m] - b[m] for m in now]),
                 "our blend": (now[valley.NBM] + mean([now[m] - b[m] / 2 for m in rest])) / 2,
                 "NBM corrected": now[valley.NBM] - b[valley.NBM], "NBM half corrected": now[valley.NBM] - b[valley.NBM]/2}.items(): E.setdefault(k, []).append(x - o)
for k, e in E.items(): P("LOW", f"{k:20s} nights {len(e)} miss {mean([abs(x) for x in e]):.2f} bias {mean(e):+.1f} within3 {sum(abs(x) <= 3 for x in e)}")
for m in G:
    e = [G[m][d] - highs[d] for d in G[m] if highs.get(d) is not None]
    P("HIGH", m, "days", len(e), "miss", round(mean([abs(x) for x in e]), 2), "bias", round(mean(e), 1))
