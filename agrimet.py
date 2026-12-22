"""Parkdale's own weather station: AgriMet PARO, run by the Bureau of Reclamation for
growers in the valley. Public data, no key. Every 15 minutes: temperature, humidity, wind,
gusts and rain; and daily highs and lows back to 1989.

Used for "Right now", for scoring forecasts, and to bring the record book up to date.
"""
import functools
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import requests

import config

TZ = ZoneInfo("America/Los_Angeles")
BASE = "https://www.usbr.gov/pn-bin/"
SOURCE = "the Parkdale AgriMet station"


def _num(v, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if lo <= x <= hi else None          # missing readings are blank or 998877


def _csv(url):
    r = requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=90)
    r.raise_for_status()
    rows = [line.split(",") for line in r.text.strip().splitlines()]
    if not rows or not rows[0][0].startswith("DateTime"):
        raise ValueError(f"unexpected reply from AgriMet: {r.text[:80]!r}")
    head = [h.strip().split("_")[-1].lower() for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if len(r) == len(head)]


CODES = "&".join(f"pcode={c}" for c in ("OB", "TU", "WS", "WG", "WD"))


def _rows(hours):
    base = f"{BASE}instant.pl?station={config.AGRIMET_STATION}&format=csv"
    if hours <= 400:
        return _csv(f"{base}&back={hours}&{CODES}")
    day, rows = date.today() - timedelta(days=hours // 24), []     # long spans, a month at a time
    while day <= date.today():
        end = min(day + timedelta(days=29), date.today())
        rows += _csv(f"{base}&year={day.year}&month={day.month}&day={day.day}"
                     f"&year={end.year}&month={end.month}&day={end.day}&{CODES}")
        day = end + timedelta(days=1)
    return rows


@functools.lru_cache(maxsize=None)
def recent(hours):
    """15-minute readings, oldest first. Lone spikes in temperature are dropped."""
    out = []
    for r in _rows(hours):
        try:
            t = datetime.strptime(r["datetime"].strip(), "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        except ValueError:
            continue
        out.append({"time": t, "temp": _num(r.get("ob"), -35, 118), "humidity": _num(r.get("tu"), 0, 105),
                    "wind": _num(r.get("ws"), 0, 150), "gust": _num(r.get("wg"), 0, 200),
                    "dir": _num(r.get("wd"), 0, 360)})
    temps = [r for r in out if r["temp"] is not None]
    for a, b, c in zip(temps, temps[1:], temps[2:]):
        if c["time"] - a["time"] <= timedelta(minutes=90) and \
                abs(b["temp"] - a["temp"]) > 10 and abs(b["temp"] - c["temp"]) > 10:
            b["temp"] = None
    return out


def latest(max_age_min=100):
    """Newest reading with a temperature, or None if the station has gone quiet."""
    now = datetime.now(TZ)
    for r in reversed(recent(6)):
        if r["temp"] is not None:
            return r if timedelta(0) <= now - r["time"] + timedelta(minutes=10) and \
                now - r["time"] <= timedelta(minutes=max_age_min) else None
    return None


def _by_day(hours):
    days = {}
    for r in recent(hours):
        if r["temp"] is not None:
            days.setdefault(r["time"].date(), []).append(r)
    return days


def _high_low(rows):
    """High for the day and low from midnight to 9:59am, each only if its hours were covered."""
    hrs = {r["time"].hour for r in rows}
    early = [r["temp"] for r in rows if r["time"].hour <= 9]
    return (max(r["temp"] for r in rows) if len(hrs) >= 18 and len(hrs & {12, 13, 14, 15, 16}) >= 4 else None,
            min(early) if len(hrs & set(range(10))) >= 9 else None)


def morning_lows(days=95):
    """{date: low} from midnight to 10am, unrounded."""
    out = {d: _high_low(rows)[1] for d, rows in _by_day(days * 24).items()}
    return {d: v for d, v in out.items() if v is not None}


def day_actual(day):
    rows = _by_day(16 * 24).get(day)
    if not rows:
        return None
    hi, lo = _high_low(rows)
    if hi is None and lo is None:
        return None
    return {"high": None if hi is None else round(hi), "low": None if lo is None else round(lo),
            "precip_in": None, "snow_in": None, "source": SOURCE}


def history(start):
    """Daily highs, lows and rain since `start`, in the same shape as NOAA's records."""
    end = date.today() - timedelta(days=1)
    rows = _csv(f"{BASE}daily.pl?station={config.AGRIMET_STATION}&format=csv"
                f"&year={start.year}&month={start.month}&day={start.day}"
                f"&year={end.year}&month={end.month}&day={end.day}&pcode=MX&pcode=MN&pcode=PP")
    out = []
    for r in rows:
        hi, lo = _num(r.get("mx"), -30, 115), _num(r.get("mn"), -35, 90)
        if hi is not None and lo is not None and (lo > hi or hi - lo > 70):
            hi = lo = None
        out.append({"DATE": r["datetime"].strip()[:10], "TMAX": hi, "TMIN": lo,
                    "PRCP": _num(r.get("pp"), 0, 8), "SNOW": None})
    return out
