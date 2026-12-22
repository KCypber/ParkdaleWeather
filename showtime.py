"""How the daily spoken forecast is built: which format it uses today, what's happening on the
ground in town, and the check it has to pass before it's recorded."""

import re
from datetime import date, timedelta

import config

# Each format is the order a seasoned forecaster might tell the day in. They take turns.
FORMATS = {
    "classic": """THE CLASSIC. Yesterday in one or two lines (what fell, how cold it got, how the
forecast did), then right now, then today and tonight, then the next few days.""",
    "headline": """HEADLINE FIRST. Open on the one thing people will be talking about today, in a single
strong sentence. Say why it's happening, then what it means for today and tonight, then the days
ahead. Work yesterday in as a short comparison, not its own section.""",
    "window": """OUT THE WINDOW. Start with what people see and feel stepping outside this morning:
the temperature, the snow on the ground, the sky. Then walk forward from there: how the day changes,
tonight, tomorrow, beyond. Compare with yesterday where it helps.""",
    "clock": """THE DAY BY THE CLOCK. After a one-line overview, take it in order: this morning, this
afternoon, this evening, overnight. Then tomorrow and the days after, more briefly. Fit yesterday's
result in near the start.""",
    "next_up": """WHAT'S COMING. Name the next real change in the weather and when it arrives. Then
come back to right now, today and tonight as the lead-up to it, and finish with what it brings and
what follows. Mention yesterday in passing.""",
    "storm": """STORM DESK. There's an active alert. Lead with it: what, where, when it ends. Then what's
on the ground now, what's still to come hour by hour, when it eases, and the days after. Steady and
clear. No jokes at all in this one.""",
    "weekend": """THE WEEKEND EDITION. It's Friday. Quick look at right now, today and tonight, then most of
the time on Saturday and Sunday: the better day, the Sno-Parks and the drive up.
Call it the weekend edition. End with a glance at Monday.""",
}
ROTATION = ["classic", "window", "headline", "clock", "next_up"]


def pick(data, today):
    if (data.get("forecast") or {}).get("alerts"):
        return "storm"
    if today.weekday() == 4:
        return "weekend"
    choice = ROTATION[today.toordinal() % len(ROTATION)]
    if choice == "next_up":               # only when something is actually on the way
        ahead = (data.get("five_day") or [])[1:4]
        if not any((d.get("chance") or 0) >= 50 or (d.get("snow_in") or 0) >= 1 for d in ahead):
            return "classic"
    return choice


def recent_scripts(items, today, n=3):
    """The last few scripts, so today's doesn't lean on the same lines and jokes."""
    past = [i for i in items if i.get("script") and i["date"] < today.isoformat()]
    return [i["script"] for i in sorted(past, key=lambda i: i["date"], reverse=True)[:n]]


def on_the_ground(data, items, today, morning_low=None):
    """What it's really like in town: measured where we can, labeled when it's an estimate."""
    snow = data.get("snow") or {}
    out = {"temperature_now": (data.get("forecast") or {}).get("temp_now"),
           "lowest_so_far_this_morning": morning_low}
    if snow.get("town_depth_in") is not None:
        out["snow_depth_in_town_inches"] = snow["town_depth_in"]
        out["snow_depth_is"] = ("measured by a neighbor" if snow.get("town_depth_source") == "measured"
                                else "an estimate, so say 'about' or 'roughly'")
    by = {i["date"]: i.get("actual") or {} for i in items}
    y = by.get((today - timedelta(days=1)).isoformat()) or {}
    out["yesterday_measured"] = {k: y.get(k) for k in ("high", "low", "snow_in") if y.get(k) is not None}
    week = [by.get((today - timedelta(days=b)).isoformat(), {}).get("snow_in") for b in range(1, 4)]
    if all(v is not None for v in week) and sum(week) >= 1:
        out["snow_last_3_days_inches"] = round(sum(week), 1)
    return {k: v for k, v in out.items() if v not in (None, {})}


# ---------- the check before recording ----------

BANNED = re.compile(r"mother nature|old man winter|\bfavou?rite blanket\b|\bneighbour|\bcolour|"
                    r"\b(?:it's|it is|is|are|be|perfectly) safe to\b|"
                    r"\bI(?:'ve| have) (?:lived|been (?:here|doing this|forecasting))\b", re.I)


def banned(script):
    return [m.group(0) for m in BANNED.finditer(script)]


def strip_banned(script):
    """Last resort: drop any sentence that still has something in it we don't say."""
    paras = []
    for p in script.split("\n"):
        keep = [s for s in re.split(r"(?<=[.!?])\s+", p) if not BANNED.search(s)]
        paras.append(" ".join(keep))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(paras)).strip()
