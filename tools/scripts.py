"""Writes today's script in every format, so they can be read side by side. No audio, nothing published."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime
from zoneinfo import ZoneInfo
import net; net.install()
import main, models, records, scorecard, showtime, weather, webpage
import config
from script_writer import write_script, find_mistakes
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
data = weather.gather(today)
data["on_this_day"] = records.on_this_day(records.load(), today, data["forecast"])
items = webpage.load_items()
data["yesterday_check"] = scorecard.check(items, today)
data["models"] = models.run(data, today, items)
g = main.ground(data, items, today)
print("SHOW ground", json.dumps(g)); print("SHOW today would be", showtime.pick(data, today))
print("SHOW check", json.dumps(data["yesterday_check"], default=str)[:600])
print("SHOW days", [(d["label"], d["high"], d["low"], d["snow_in"], d["short"]) for d in data["five_day"]])
for model in ("claude-opus-5-6", "claude-sonnet-5-5"):
  config.SCRIPT_MODEL = model
  past = showtime.recent_scripts(items, today)
  for form in (os.environ.get("FORMS") or "classic,window,headline").split(","):
      s = write_script(data, today, form, g, past)
      print(f"SHOW ===== {model} {form} ({len(s.split())} words)")
      for line in s.splitlines():
          print("SHOW", line)
      print("SHOW second check:", find_mistakes(s, data, g) or "clean")
      past = [s] + past[:5]
