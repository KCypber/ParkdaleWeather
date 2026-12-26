"""The permanent record: what we said, what the weather service said, and what was measured.

docs/history.csv has one row a day and is never trimmed. The rules that keep it honest:
  - A forecast is written down once, from the first run of the morning, and never changed.
  - High and snow are left blank if that first run came after 11am, when the day was half over.
  - Nothing is estimated. No measurement means a blank, not a zero.
  - A measurement can be corrected (the snow log gets added to), and the old number is kept
    in the "corrections" column with the date it changed.
Lows are for that morning, as forecast the day before. Misses are measured minus forecast.
"""
import csv
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import config

FILE = os.path.join(config.SITE_DIR, "history.csv")
SAID = ["our_high", "our_low", "our_snow_in", "nws_high", "nws_low"]
GOT = ["measured_high", "measured_low", "measured_snow_in"]
COLS = (["date", "forecast_made"] + SAID + GOT + ["our_high_miss", "our_low_miss", "our_snow_miss_in",
        "nws_high_miss", "nws_low_miss", "measured_by", "snow_measured_by", "corrections"])
PAIRS = [("our_high_miss", "our_high", "measured_high"), ("our_low_miss", "our_low", "measured_low"),
         ("our_snow_miss_in", "our_snow_in", "measured_snow_in"),
         ("nws_high_miss", "nws_high", "measured_high"), ("nws_low_miss", "nws_low", "measured_low")]
NWS = "Weather Service (NWS)"


def load():
    if not os.path.exists(FILE):
        return {}
    with open(FILE, newline="") as f:
        return {r["date"]: r for r in csv.DictReader(f)}


def _txt(v):
    return "" if v is None else f"{round(float(v), 1):g}"


def _nws(runs, made, day, key):
    return next((d.get(key) for d in runs.get(made, {}).get(NWS, []) if d["date"] == day), None)


def update(items, runs, today, now=None):
    now = now or datetime.now(ZoneInfo("America/Los_Angeles"))
    rows, by = load(), {i["date"]: i for i in items}
    for day, item in by.items():
        before = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
        said, got = item.get("predicted") or {}, item.get("actual") or {}
        new = day not in rows
        r = rows.setdefault(day, {c: "" for c in COLS})
        r["date"] = day
        if new:
            if day == today.isoformat():
                r["forecast_made"] = now.isoformat(timespec="minutes")
            r["our_high"], r["our_snow_in"] = _txt(said.get("high")), _txt(said.get("snow_in"))
            r["our_low"] = _txt(((by.get(before) or {}).get("predicted") or {}).get("low"))
            r["nws_high"] = _txt(_nws(runs, day, day, "high")) if r["our_high"] else ""
            r["nws_low"] = _txt(_nws(runs, before, day, "low")) if r["our_low"] else ""
        for col, key in zip(GOT, ("high", "low", "snow_in")):
            v = _txt(got.get(key))
            if v and r[col] and v != r[col]:
                r["corrections"] = "; ".join(x for x in (r["corrections"],
                    f"{col} was {r[col]} until {today.isoformat()}") if x)
            r[col] = v or r[col]
        if got:
            r["measured_by"] = got.get("source") or r["measured_by"]
            if r["measured_snow_in"]:
                r["snow_measured_by"] = ("Mount Adams Ranger Station (NOAA)" if got.get("snow_from") == "backup"
                                         else got.get("source") or r["snow_measured_by"])
        for out, a, b in PAIRS:
            r[out] = _txt(float(r[b]) - float(r[a])) if r[a] and r[b] else ""
    with open(FILE, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows[d] for d in sorted(rows))
    print(f"Permanent record: {len(rows)} days in history.csv")
    return rows
