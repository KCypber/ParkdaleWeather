"""Today's blend with live data: weights, our numbers, and what the page would say. Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime
from zoneinfo import ZoneInfo
import net; net.install()
import blend, home, models, weather, webpage
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
data = weather.gather(today); P = lambda *a: print("LOOK", *a)
P("periods", [(p["name"], p["temp"], p.get("nws_temp"), p["detail"][:150]) for p in data["forecast"]["periods"][:4]])
P("days", [(d["label"], d["high"], d["low"]) for d in data["five_day"]])
st = blend.load(); P("measured to", {k: max(v) for k, v in st["measured"].items()}); P("weights", json.dumps(st["weights"]))
P("said to", {k: {m: max(v, default=None) for m, v in x.items()} for k, x in st["said"].items()}["hi1"])
P("google", models.fetch_google(today))
P("log day", {k: [(x["high"], x["low"]) for x in v] for k, v in models.gather(data, today).items()}, "ours", models._our_days(data, today))
models.run(data, today, webpage.load_items())
P("note", "weighted by how close" in home.render(data, today, webpage.load_items(), None))
