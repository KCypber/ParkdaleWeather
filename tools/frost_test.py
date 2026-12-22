"""Replays past frost seasons: how well did each forecast, made a day ahead, call the morning
lows measured at Parkdale's AgriMet station? Publishes nothing."""
import sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from datetime import date, timedelta
import net; net.WAITS = (20, 60, 120, 240); net.install()
import time, requests, config, agrimet, valley
P = lambda *a: print("FT", *a)
UA = {"User-Agent": config.USER_AGENT}
g = requests.get("https://api.weather.gov/stations/PARO", headers=UA, timeout=60).json()
LON, LAT = g["geometry"]["coordinates"]; P("station at", LAT, LON, round(g["properties"]["elevation"]["value"] * 3.28), "ft")

def measured(a, b):
    base = f"{agrimet.BASE}instant.pl?station=PARO&format=csv"; rows = []; d = a
    while d <= b:
        e = min(d + timedelta(days=29), b)
        rows += agrimet._csv(f"{base}&year={d.year}&month={d.month}&day={d.day}&year={e.year}&month={e.month}&day={e.day}&pcode=OB"); d = e + timedelta(days=1); time.sleep(5)
    by = {}
    for r in rows:
        v = agrimet._num(r.get("ob"), -35, 118)
        if v is not None and int(r["datetime"][11:13]) <= 9: by.setdefault(date.fromisoformat(r["datetime"][:10]), []).append((int(r["datetime"][11:13]), v))
    return {d: min(v for _, v in x) for d, x in by.items() if len({h for h, _ in x}) >= 9}

MODELS = valley.MODELS + ["gfs_graphcast025", "ecmwf_aifs025_single"]
def past(m, a, b, lead):
    r = requests.get(valley.PAST, timeout=120, params={"latitude": LAT, "longitude": LON, "models": m, "hourly": f"temperature_2m_previous_day{lead}",
        "start_date": a, "end_date": b, "temperature_unit": "fahrenheit", "timezone": "America/Los_Angeles"})
    if r.status_code != 200: raise ValueError(r.text[:120])
    h = r.json()["hourly"]; k = [x for x in h if x != "time"][0]
    return valley.morning_lows(h["time"], h[k])
mean = lambda x: sum(x) / len(x)
def score(name, f, obs, days, cut):
    e = [f[d] - obs[d] for d in days]
    hit = sum(f[d] <= cut and obs[d] <= cut for d in days); miss = sum(f[d] > cut and obs[d] <= cut for d in days); false = sum(f[d] <= cut and obs[d] > cut for d in days)
    return f"{name:28s} off {mean([abs(x) for x in e]):.2f} bias {mean(e):+.1f} | <= {cut}: caught {hit} missed {miss} false {false}"
# is the weather service's own forecast archived?
try:
    r = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py", params={"pil": "ZFPPQR", "sdate": "2026-04-15T09:00Z", "edate": "2026-04-15T13:00Z", "limit": 3, "fmt": "text"}, headers=UA, timeout=90)
    t = r.text; P("zfp", r.status_code, len(t)); i = t.find("Hood River Valley"); [P("Z|", l) for l in t[max(0, i - 400):i + 1500].splitlines()]
except Exception as ex: P("zfp", ex)
ALL = {}
for yr in [int(y) for y in (sys.argv[1:] or ["2026", "2025", "2024"])]:
    a, b = date(yr, 2, 10), date(yr, 5, 31)
    obs = measured(a, b); season = [d for d in sorted(obs) if d >= date(yr, 3, 15)]
    P("=====", yr, "mornings", len(season), "at/below 32:", sum(obs[d] <= 32 for d in season), "at/below 28:", sum(obs[d] <= 28 for d in season), "coldest", min(obs[d] for d in season), "last frost", max((d for d in season if obs[d] <= 32), default=None))
    for lead in (1, 2):
        F = {}
        for m in MODELS:
            try: x = past(m, a, b, lead)
            except Exception as ex: P(yr, lead, m, "no archive", ex); continue
            if sum(d in x for d in season) > 0.8 * len(season): F[m] = x
            else: P(yr, lead, m, "only", sum(d in x for d in season), "days")
        C = {m + " fixed": {d: x[d] - h for d in season if d in x and (h := valley.habit(x, obs, d - timedelta(days=lead - 1))) is not None} for m, x in F.items()}
        F.update(C); base = [m for m in valley.MODELS if m in F]
        days = [d for d in season if all(d in x for x in F.values())]
        F["average of raw"] = {d: mean([F[m][d] for m in base]) for d in days}
        F["average of fixed"] = {d: mean([F[m + " fixed"][d] for m in base]) for d in days}
        P("---", yr, "days ahead", lead, "nights", len(days), "frosts", sum(obs[d] <= 32 for d in days), "hard", sum(obs[d] <= 28 for d in days))
        for m, x in sorted(F.items(), key=lambda kv: mean([abs(kv[1][d] - obs[d]) for d in days])):
            P("  ", score(m, x, obs, days, 32), "|", score("", x, obs, days, 28).split("|")[1])
        for m, x in F.items(): ALL.setdefault((lead, m), []).extend((x[d], obs[d]) for d in days)
for lead in (1, 2):
    P("##### all springs, days ahead", lead)
    for (l, m), v in sorted(ALL.items(), key=lambda kv: mean([abs(a - b) for a, b in kv[1]])):
        if l == lead:
            c = lambda t: (sum(a <= t and b <= t for a, b in v), sum(a > t and b <= t for a, b in v), sum(a <= t and b > t for a, b in v))
            P(f"  {m:28s} n {len(v)} off {mean([abs(a-b) for a,b in v]):.2f} bias {mean([a-b for a,b in v]):+.1f} 32(caught,missed,false) {c(32)} 28 {c(28)}")
