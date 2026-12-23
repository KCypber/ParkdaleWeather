"""Claude turns the raw weather data into a presenter's script."""

import json
from datetime import date

import anthropic

import config
import showtime


def big_day(data):
    """True when there's extra content worth a longer forecast."""
    fc = data.get("forecast", {})
    snow = (data.get("snow") or {}).get("forecast") or []
    aq = data.get("aqi") or {}
    return bool(fc.get("alerts")
                or (data.get("on_this_day") or {}).get("record_watch")
                or any((f.get("town_snow_in") or 0) >= 6 for f in snow)
                or any(d.get("worst_aqi", 0) > 100 for d in aq.get("days", [])))


def build_prompt(data, today=None, form="classic", ground=None, past=None):
    today = today or date.today()
    seconds = config.SCRIPT_SECONDS_BIG_DAY if big_day(data) else config.SCRIPT_SECONDS
    words = int(seconds * 2.5)                     # ~150 spoken words a minute
    joke = ("No humor today: there is an active alert."
            if form == "storm" else
            "One light touch of humor in the whole script, two at the very most, and none at all if nothing fits.")
    miss = showtime.miss_line(data, past)
    return f"""You write the daily spoken forecast for {config.TOWN}, {config.REGION}.
Date: {today:%A, %B %-d, %Y}.
{("Presenter's name: " + config.PRESENTER_NAME + ".") if config.PRESENTER_NAME else "The presenter has no name: never introduce them by name or say who is speaking."}

THE VOICE
{config.PRESENTER_STYLE}
Write it the way a very seasoned local TV meteorologist would tell it:
- Find the story. Every day has one main thing. Decide what it is, build around it, and let
  the small stuff go. A good forecaster edits; a beginner reads out the whole data sheet.
- Say why, in plain words, when the data shows it: cold air pooling on the valley floor,
  a clear sky letting the heat out, an inversion lid, the snow level dropping.
- Say how sure we are. Firm when the models agree, honest when they don't.
- Turn numbers into what people will notice: the driveway, the woodpile, the windshield, the road.
  Two or three numbers in a row is plenty before a breath.
- Talk like a person: short sentences, contractions, varied rhythm. Smooth handoffs between
  parts, not a list of facts. No jargon, no hype, no cliches ("bundle up", "buckle up", "winter wonderland").

Here is the kind of rhythm to aim for. It's a made-up spring day: borrow the ease, never the words or facts.
  "Well, the frost got us. Twenty-nine at sunrise, and the grass crunched. It won't last. By lunch
  we're in the mid fifties with hardly a cloud, and that's the best afternoon of the week, so if
  something's been waiting on dry ground, today's your day. Tomorrow the clouds roll in, and by
  supper it's raining. Not a lot. Enough to settle the dust."
Notice: numbers are few and rounded, sentences connect, and every fact leads somewhere.

HUMOR
{joke}
Dry, local and a little self-aware: owning a missed forecast, stubborn fog, a thermometer that
won't budge, the snow shovel getting more use than planned. Never puns. Never about crashes, injuries, smoke,
power outages, or people who are struggling. Never mention Mother Nature, Old Man Winter, or
any religious or supernatural figure. Don't claim a personal life or history ("I've lived here
for years", "my truck").

TODAY'S FORMAT
{showtime.FORMATS[form]}
Follow this order, but never say the format's name or announce the sections (the weekend edition may be named).

WHAT TO COVER
- At most {words} words, about {seconds} seconds. Shorter is fine; never pad. Spoken aloud: no
  headings, stage directions or emoji. Put a blank line between parts.
- ON THE GROUND comes first in importance: what it's like right here in town. Use "on_the_ground":
  the temperature with its clock time, how cold it got this morning, the snow depth in town, what fell yesterday.
  If the depth is an estimate, say "about".
- Today, tonight and tomorrow always get their high or low, sky, and any rain or snow. Then the
  next couple of days in a sentence or two (use "five_day").
- Temperatures: use the ones in "periods" and "five_day". If a period has "nws_temp", its "temp" is
  our own number, blended from many models and tuned to this valley. Ignore "nws_temp", and don't
  quote another model's high or low for those days. "models" is only for how sure to sound.
- From March through June, orchards are budding and blooming: if tonight's or tomorrow night's
  low is 36 or colder, say plainly that frost is possible. Never say an orchard is safe from frost.
- Alerts: lead with them clearly and calmly, and tell people to follow the National Weather
  Service warnings. Never tell anyone a trip, climb, drive or burn is safe; describe the weather
  and leave the decision to them.
- The current temperature ALWAYS comes with the time in "measured_at", because people listen later in the
  day: "right now, at four thirty-one, it's seventeen degrees". Never say "right now" without the time.
- Readings from the station here beat the regional forecast for what's happening right now.
- Snow or rain coming: how much in town, and where the snow level sits, to the nearest 500 feet.
- "models": if "agree" is false, say it's a tough call and give the range. If they agree, say so briefly
  or not at all. Never list models.
- "yesterday_check": one quick line on how yesterday's forecast did, using its rows. Say it the way a
  person owns up ("I called for three inches. We got nearly nine. That one's on me."), in fresh words.
{miss}
  Each row's "what" names the day; if it isn't yesterday, name the day. If there are no rows, skip it.

EXTRAS: pick the one or two that matter most today and leave the rest for the website
- Mountain snowpack (the SNOTEL sites in "snow"): one line, when there's new snow up there, on
  Fridays, or when the mountain is the story. If a site has "depth_note", don't quote its depth.
- Air: an inversion today or in the next two days, or poor mixing. No burning advice of any kind.
- "aqi": always include it if any day is above 100, with the day and its advice. If the air is
  good, a few words or nothing.
- "on_this_day": a record high or low and its year, if it's fun next to today's weather. If
  "record_watch" has anything, that always goes in, early.
- "lenticular": if it has a day in it, a short line that the mountain could grow a cap cloud
  ("possible" = might, "likely" = good chance). If it's empty, say nothing.

ACCURACY
- Only use facts in the data below. Never invent readings, times, road conditions or events.
- A number must keep its own day and place. Snow that already fell is not snow that's coming.
- Round for the ear: 8.8 inches is "nearly nine", 3.3 is "about three". Never say "point".
  Skip small wiggles, like an afternoon a few degrees below the high or a low that creeps up overnight.
- Don't compare days unless both numbers are in the data.
- American English spelling and phrasing. Spell numbers the way they're spoken ("twenty-eight degrees").

DON'T REPEAT YOURSELF
These are the last few scripts. Don't reuse their opening line, jokes or turns of phrase (the
name of the show and the sign-off stay the same):
{json.dumps((past or [])[:4], indent=1, ensure_ascii=False)}

ON THE GROUND:
{json.dumps(ground or {}, indent=1)}

WEATHER DATA:
{json.dumps(data, indent=1, default=str)}

Answer with only the script."""


def _ask(prompt, tokens=4000, model=None):
    client = anthropic.Anthropic()                  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(model=model or config.CLAUDE_MODEL, max_tokens=tokens,
                                 messages=[{"role": "user", "content": prompt}])
    print(f"Tokens: {msg.model} {msg.usage.input_tokens} in, {msg.usage.output_tokens} out")
    return "".join(b.text for b in msg.content if b.type == "text").strip()


def find_mistakes(script, data, ground):
    """A second, separate read of the script against the data. Returns a list of plain-English
    problems; empty when it's clean or the check itself couldn't run."""
    try:
        text = _ask(f"""You are fact-checking a spoken weather forecast before it's recorded.
Check every number, day, time, place and claim in SCRIPT against DATA. Report only real
mistakes: a wrong number, a number given to the wrong day or place, something not in the data
stated as fact, snow that already fell described as coming (or the reverse), or a promise that
something is safe. Ordinary rounding, "about", friendly remarks and plain explanations of
the weather are fine. In "five_day" a day's low is that coming night's low.
Answer with only a JSON list of short strings, one per mistake, each saying what's wrong and
the right value. Answer [] if there are none.

SCRIPT:
{script}

ON THE GROUND:
{json.dumps(ground or {{}}, indent=1)}

DATA:
{json.dumps(data, indent=1, default=str)}""", 2000)
        found = json.loads(text[text.index("["):text.rindex("]") + 1])
        return [str(x) for x in found][:10]
    except Exception as e:
        print("Fact check skipped:", e)
        return []


def write_script(data, today=None, form="classic", ground=None, past=None):
    writer = getattr(config, "SCRIPT_MODEL", None)
    script = _ask(build_prompt(data, today, form, ground, past), model=writer)
    problems = find_mistakes(script, data, ground) + [
        f'Never say "{x}".' for x in showtime.banned(script)]
    if problems:
        print("Fixed before recording:", *problems, sep="\n  - ")
        try:
            better = _ask(build_prompt(data, today, form, ground, past) + f"""

You already wrote this draft:
{script}

An editor found these problems. Fix each one that the data confirms, change as little else as you can,
and answer with only the corrected script:
""" + "\n".join("- " + p for p in problems), model=writer)
            script = better or script
        except Exception as e:
            print("Rewrite skipped:", e)
    return showtime.strip_banned(script) if showtime.banned(script) else script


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
