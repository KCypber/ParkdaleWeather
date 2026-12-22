"""Builds the site with live data but no script or audio cost.
Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import net; net.install()
import config, agrimet, weather, scorecard, models, webpage, records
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
P("nights", [(p["name"], p["temp"], p.get("nws_temp"), p["detail"][:110]) for p in data["forecast"]["periods"] if not p["is_daytime"]][:2])
import home; P("note on page", "low is our own" in home._five(data))
P("sites", [(s["name"], s["elevation_ft"], s["snow_depth_in"], s["new_snow_24h_in"], s["depth_change_7d_in"], s["pct_of_normal"], s.get("depth_note")) for s in data["snow"]["snotel"]])
import mountain
print("SVG" + mountain.svg(data).replace("\n", " "))
