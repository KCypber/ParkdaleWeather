"""Head to head on past springs: the weather service's own Parkdale zone forecast (issued early
that morning, for the coming night) against our corrected European AI model. Publishes nothing."""
import sys, os, re, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from datetime import date, timedelta
sys.argv = [sys.argv[0]]
import net; net.WAITS = (20, 60, 120, 240); net.install()
import requests, config, agrimet, valley
P = lambda *a: print("NW", *a); UA = {"User-Agent": config.USER_AGENT}
src = open(os.path.join(ROOT, "tools", "frost_test.py")).read()
exec(src[src.index("def measured("):src.index("MODELS = ")]); LAT, LON = 45.54444, -121.61667
exec(src[src.index("def past("):src.index("def score(")])
TENS = {"lower": 1.5, "mid": 5, "middle": 5, "upper": 8}
def low_of(t):
    t = " ".join(t.split())
    m = re.search(r"[Ll]ows?\b[^.]*", t)
    if not m: return None
    s = m.group(0)
    if (r := re.search(r"(\d+) to (\d+)", s)): return (int(r[1]) + int(r[2])) / 2
    if (r := re.search(r"(lower|mid|middle|upper) (\d0)s? to (lower|mid|middle|upper) (\d0)s", s)): return (int(r[2]) + TENS[r[1]] + int(r[4]) + TENS[r[3]]) / 2
    if (r := re.search(r"(lower|mid|middle|upper) to (lower|mid|middle|upper) (\d0)s", s)): return int(r[3]) + (TENS[r[1]] + TENS[r[2]]) / 2
    if (r := re.search(r"(lower|mid|middle|upper) (\d0)s", s)): return int(r[2]) + TENS[r[1]]
    if (r := re.search(r"(?:around|near) (?:zero|(\d+))", s)) and r[1]: return int(r[1])
    if (r := re.search(r"in the (\d0)s", s)): return int(r[1]) + 5
    return None
def nws(day):
    """(low, says frost or freeze) for the night after `day`, from the last issuance before 7am."""
    r = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py", headers=UA, timeout=90, params={"pil": "ZFPPQR", "sdate": f"{day}T08:00Z", "edate": f"{day}T14:00Z", "limit": 4, "fmt": "text"})
    for z in re.findall(r"\n([^\n]*Upper Hood River Valley-.*?)\n\$\$", r.text, re.S):
        m = re.search(r"\n\.TONIGHT\.\.\.(.*?)(?=\n\.[A-Z])", z, re.S)
        if m:
            head = z[:z.find("\n.TODAY")] if "\n.TODAY" in z else ""
            return low_of(m[1]), bool(re.search(r"frost|freez(?!ing (?:rain|level|fog))", m[1], re.I)) or bool(re.search(r"(FREEZE|FROST)", head)), " ".join(m[1].split())
    return None
mean = lambda x: sum(x) / len(x); T = []
SPRINGS = [("spring 2026", date(2026, 3, 15), date(2026, 5, 31)), ("spring 2025", date(2025, 3, 15), date(2025, 5, 31))]
COLD = [("last winter", date(2025, 11, 15), date(2026, 2, 28)), ("this fall", date(2026, 10, 1), date(2026, 12, 20))]
SEASONS = COLD if os.environ.get("SEASON") == "winter" else SPRINGS
for name, first, b in SEASONS:
    a = first - timedelta(days=34); obs = measured(a, b); F = {}
    for m in ("ecmwf_aifs025_single", "ncep_nbm_conus", "gfs_global"):
        x = past(m, a, b, 1); F[m] = x
        F[m + " fixed"] = {d: x[d] - h for d in x if d in obs and (h := valley.habit(x, obs, d)) is not None}
    bad = 0
    for d in sorted(obs):
        if d < first: continue
        try: n = nws(d - timedelta(days=1))
        except Exception as e: n = None
        time.sleep(.4)
        if not n or n[0] is None:
            bad += 1
            if bad <= 3: P("unread", d, n and n[2][:200])
            continue
        T.append({"season": name, "d": d, "obs": obs[d], "nws": n[0], "words": n[1], **{k: v.get(d) for k, v in F.items()}})
    P(name, "nights read", sum(t["season"] == name for t in T), "unread", bad, "no model", sum(t["season"] == name and t["ecmwf_aifs025_single fixed"] is None for t in T))
KEYS = ["nws", "ecmwf_aifs025_single fixed", "ncep_nbm_conus", "ncep_nbm_conus fixed", "gfs_global fixed", "ecmwf_aifs025_single"]
for t in T:
    t["both"] = None if t["ecmwf_aifs025_single fixed"] is None else (t["nws"] + t["ecmwf_aifs025_single fixed"]) / 2
KEYS.append("both")
for grp, sel in ([(n[0], lambda t, n=n: t["season"] == n[0]) for n in SEASONS] + [("both", lambda t: True), ("coldest quarter", lambda t: t["obs"] <= sorted(x["obs"] for x in T)[len(T) // 4])]):
    U = [t for t in T if sel(t) and all(t[k] is not None for k in KEYS)]
    P("-----", grp, "nights", len(U), "frosts", sum(t["obs"] <= 32 for t in U))
    if not U: continue
    for k in KEYS:
        e = [t[k] - t["obs"] for t in U]
        o = []
        for cut in (32, 34, 36):
            o.append(f"flag<={cut}: caught {sum(t[k] <= cut and t['obs'] <= 32 for t in U)} false {sum(t[k] <= cut and t['obs'] > 32 for t in U)}")
        P(f"{k:28s} off {mean([abs(x) for x in e]):.2f} bias {mean(e):+.1f} | " + " | ".join(o))
    P(f"{'nws says frost/freeze':28s} caught {sum(t['words'] and t['obs'] <= 32 for t in U)} false {sum(t['words'] and t['obs'] > 32 for t in U)}")
    w = sum(abs(t["ecmwf_aifs025_single fixed"] - t["obs"]) < abs(t["nws"] - t["obs"]) for t in U); P("ours closer on", w, "of", len(U))
for t in T:
    if SEASONS is SPRINGS and t["obs"] <= 32: P("frost", t["d"], "got", round(t["obs"], 1), "nws", t["nws"], "words", t["words"], "ours", t["ecmwf_aifs025_single fixed"] and round(t["ecmwf_aifs025_single fixed"], 1))
