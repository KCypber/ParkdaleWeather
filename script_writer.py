"""Claude turns the raw weather data into a presenter's script."""

import json
from datetime import date

import anthropic

import config


def big_day(data):
    """True when there's extra content worth a longer forecast."""
    fc = data.get("forecast", {})
    snow = (data.get("snow") or {}).get("forecast") or []
    aq = data.get("aqi") or {}
    return bool(fc.get("alerts")
                or (data.get("on_this_day") or {}).get("record_watch")
                or any((f.get("town_snow_in") or 0) >= 6 for f in snow)
                or any(d.get("worst_aqi", 0) > 100 for d in aq.get("days", [])))


def build_prompt(data, today=None):
    today = today or date.today()
    seconds = config.SCRIPT_SECONDS_BIG_DAY if big_day(data) else config.SCRIPT_SECONDS
    words = int(seconds * 2.5)                     # ~150 spoken words a minute
    return f"""You are writing today's TV weather script for {config.TOWN}, {config.REGION}.
Date: {today:%A, %B %-d, %Y}.
{("Presenter's name: " + config.PRESENTER_NAME + ".") if config.PRESENTER_NAME else "The presenter has no name yet: never introduce them by name or say who is speaking."} Style: {config.PRESENTER_STYLE}

Rules:
- No more than {words} words (about {seconds} seconds). Shorter is fine; never pad. Written to be spoken aloud. No headings, no stage directions, no emoji.
- Open with a greeting and the date, then today, tonight, and tomorrow. Give tomorrow's
  high, low, sky and any snow clearly (use "five_day"), then a quick nod to the days after.
- Lows: use the ones in "periods" and "five_day". If a night has "nws_temp", that low is
  our own, adjusted for the valley. Ignore "nws_temp" and don't quote another model's low for tonight.
- From March through June, orchards are budding and blooming: if tonight's or tomorrow night's
  low is 36 or colder, say plainly that frost is possible. Never say an orchard is safe from frost.
- If there are weather alerts, lead with them clearly and calmly, and tell people to follow
  the National Weather Service warnings. Never tell anyone a trip, climb, drive or burn is
  safe; describe the weather and leave the decision to them.
- When the neighborhood station readings differ from the regional forecast, trust them
  for what is happening right now, and say so in a natural way ("the station here in the valley is reading...").
- Include one short "air" line from "air": is the air mixing well today, and is an inversion
  (trapped smoke) coming in the next two days? Say which day. Do NOT give burning advice:
  no tips on fires, wood, or the best time to light up. That's on the website, not in the video.
- Use "aqi" (US Air Quality Index): give today's number and category in one short line.
  If it's above 100 on any day, say which day and give its advice plainly.
- Use "snow": when rain or snow is in the forecast, say where the snow level sits
  ("rain in town, snow above about 3,500 feet") and how much snow is expected in town.
  In winter, add a quick line on the mountain snowpack from the SNOTEL sites (depth,
  new snow, and how it compares with normal). Round elevations to the nearest 500 ft.
- "models" has tomorrow's numbers from several forecast models. If "agree" is false, say
  in one line that the models disagree and give the range (e.g. "anywhere from two to nine
  inches"), so people know it's a tough call. If they agree, you can say confidence is high.
  Don't list every model.
- If "yesterday_check" has results, include one quick, good-humored line on how
  yesterday's forecast did ("I said thirty-eight, we hit forty-one"). Own the misses. Each row's "what" says which
  day it was; if that isn't yesterday, name the day.
- If "weekend_edition" is true, this is the Friday weekend forecast: cover today, then
  Saturday and Sunday in a bit more detail (snow at the Sno-Parks, the drive up),
  and call it the weekend forecast.
- If "on_this_day" is present, close with one short "on this day" note: the record high or
  low for today's date and the year it happened. If "record_watch" has anything, mention it
  earlier as a possible record. Keep it to a sentence or two.
- If "lenticular" has a day in it, add one short, fun line that the mountain could grow a
  lenticular cap cloud that day ("possible" = might, "likely" = good chance), so people
  can look up. If it's empty or missing, say nothing about them.
- If a snow site has "depth_note", its depth reading can't be trusted: don't quote a depth for it;
  you can still give its percent of normal.
- Write in American English (neighbor, color, gray), never British spelling or phrasing.
- Spell numbers the way a presenter would say them ("twenty-eight degrees").
- Only use facts in the data below. Never invent readings.

Weather data:
{json.dumps(data, indent=2)}
"""


def write_script(data):
    client = anthropic.Anthropic()                  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=4000,
        messages=[{"role": "user", "content": build_prompt(data)}],
    )
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def make_cues(script, data):
    """On-screen data cards that pop up beside the presenter as he talks.

    Returns a list like [{"says": "four to six inches", "icon": "❄️", "label": "Snow today",
    "value": "4-6\""}]. "says" is a short phrase copied word for word from the script; the
    page shows the card when the video reaches it. Never raises: returns [] on any problem.
    """
    try:
        client = anthropic.Anthropic()
        prompt = f"""Here is a weather video script and the data behind it.
Pick 4 to 7 moments where a small on-screen card would help viewers: today's high/low,
snow amounts, snow level, tonight's low, tomorrow's numbers, alerts, a record.
For each, give:
- "says": 2 to 6 words copied EXACTLY from the script, where the card should appear
- "icon": one emoji that shows the weather or topic (never a calendar: it has a date drawn on it)
- "label": 1 to 3 words (e.g. "Tonight's low", "Tomorrow")
- "value": the number(s), short (e.g. "22°", "4–6\" snow", "34° / 22° · Snow")
Use only numbers from the data. Keep cards in script order.
Answer with only a JSON list, nothing else.

SCRIPT:
{script}

DATA:
{json.dumps({k: data.get(k) for k in ("forecast", "five_day", "snow", "aqi", "on_this_day")}, default=str)[:12000]}
"""
        msg = client.messages.create(model=config.CLAUDE_MODEL, max_tokens=1500,
                                     messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in msg.content if b.type == "text")
        cues = json.loads(text[text.index("["):text.rindex("]") + 1])
        low = script.lower()
        return [c for c in cues if isinstance(c, dict) and c.get("says")
                and c["says"].lower() in low and c.get("value")][:7]
    except Exception as e:
        print("On-screen cards skipped:", e)
        return []
