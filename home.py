import re
"""The visual home page. Built to be glanced at, not read:
  1. Hero: big temperature, an icon, one line, and the forecast video
  2. Mount Hood with today's snow level drawn on it
  3. Burn and air: three days, color-coded
  4. How'd we do?: three quick ticks
  5. Today vs the record books: one bar
  6. Everything else (tables, full text) folded away under "More detail"
"""

from datetime import date
from html import escape as esc

import config
import mountain
import roads
import terms

CSS = terms.NOTICE_CSS + """
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,sans-serif;margin:0;background:#eef2f5;color:#1c2833}
.wrap{max-width:860px;margin:0 auto;padding:0 12px 30px}
.hero{background:linear-gradient(160deg,#1b2f45,#2e5e7e);color:#fff;padding:18px 18px 22px;
      border-radius:0 0 22px 22px;margin:0 -12px 14px}
.brand{display:flex;justify-content:space-between;align-items:baseline;opacity:.9}
.brand b{font-size:1.05rem;letter-spacing:.04em} .brand a{color:#aed6f1;text-decoration:none;font-weight:600}
.now{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
.panel{background:#ffffff1f;border:1px solid #ffffff26;border-radius:16px;padding:12px 14px;
 display:flex;flex-direction:column;gap:6px;min-width:0}
.plbl{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;opacity:.8}
.plbl span{font-weight:500;text-transform:none;letter-spacing:0;margin-left:4px}
.pbig{font-size:52px;font-weight:800;line-height:1}
.pbig small{font-size:26px;font-weight:600;opacity:.7;margin-left:2px}
.prow{display:flex;align-items:center;gap:8px;font-size:.95rem;font-weight:600}
.picon{font-size:24px;line-height:1}
.icon{font-size:72px;line-height:1}
.temp{font-size:72px;font-weight:800;line-height:1}
.temp small{font-size:28px;font-weight:600;opacity:.75}
.plow{font-size:.95rem;margin:6px 0 2px} .plow b{font-size:1.3rem;margin-left:4px}
.cond{font-size:1.25rem;font-weight:600;margin-top:6px}
.vbox{position:relative;border-radius:14px;overflow:hidden;background:#000}
.vbox video{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.cues{position:absolute;left:4%;top:8%;width:36%;display:flex;flex-direction:column;gap:10px;pointer-events:none}
.cue{display:flex;align-items:center;gap:12px;background:#0d1b2acc;color:#fff;border-radius:14px;
     padding:10px 14px;-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;transform:translateX(-14px);
     transition:opacity .5s,transform .5s;max-height:0;padding-block:0;overflow:hidden}
.cue.on{opacity:1;transform:none;max-height:90px;padding-block:10px}
.cue span{font-size:30px} .cue small{display:block;font-size:.75rem;text-transform:uppercase;
     letter-spacing:.06em;opacity:.8} .cue b{font-size:1.35rem}
@media(max-width:700px){
 .vbox video{aspect-ratio:9/16;object-position:72% 50%;max-height:78vh}
 .cues{left:4%;right:4%;top:auto;bottom:70px;width:auto}
 .cue b{font-size:1.15rem}}
a.alertbar{display:flex;justify-content:space-between;align-items:center;gap:10px;
 flex-wrap:wrap;text-decoration:none;color:#fff!important}
a.alertbar .more{font-weight:600;font-size:.85rem;opacity:.9;text-decoration:underline}
.nowx{display:flex;flex-direction:column;gap:4px;font-size:.85rem;font-weight:600;line-height:1.35}
.nowx:empty{display:none} .nowx span{display:flex;flex-wrap:wrap;column-gap:7px}
.nowx i{white-space:nowrap;font-style:normal;font-weight:500;opacity:.8}
.pbadge{display:inline-block;width:1.35em;height:1.35em;border-radius:50%;color:#fff;
 font-size:.8em;text-align:center;line-height:1.35em;margin-right:6px;vertical-align:.1em}
#getapp{position:fixed;left:10px;right:10px;bottom:10px;z-index:50;display:flex;align-items:center;gap:10px;
 background:#1b2f45;color:#fff;border-radius:16px;padding:10px 12px;box-shadow:0 6px 24px #0005}
#getapp[hidden]{display:none} #getapp img{width:42px;height:42px;border-radius:10px}
#getapp div{flex:1} #getapp small{display:block;opacity:.85;font-size:.8rem}
#getapp button{border:0;border-radius:10px;font-weight:700;cursor:pointer}
#getapp-go{background:#f5b041;color:#1b2f45;padding:8px 14px} #getapp-x{background:none;color:#fff;font-size:1rem}
.abox{display:flex;align-items:center;gap:14px;background:#ffffff1f;border:1px solid #ffffff26;
 border-radius:16px;padding:14px}
.aplay{width:58px;height:58px;flex:none;border-radius:50%;border:0;background:#f5b041;color:#1b2f45;
 font-size:24px;cursor:pointer;box-shadow:0 4px 14px #0004}
.ainfo{flex:1;min-width:0} .ainfo small{opacity:.8}
.abar{height:6px;background:#ffffff33;border-radius:3px;margin:8px 0 4px;overflow:hidden;cursor:pointer}
.abar div{height:100%;width:0;background:#f5b041}
/* Audio cards share one fixed spot and fade from one to the next, so nothing on the page moves. */
.acues{position:static;width:auto;margin-top:10px;display:grid}
.acues .cue{grid-area:1/1;min-height:44px;max-height:none;padding-block:10px;transform:none;transition:opacity .4s}
.aread{margin-top:10px} .aread summary{cursor:pointer;color:#fff;font-weight:600}
.aread p{line-height:1.55;opacity:.95}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);margin:0}
html[data-theme="dark"] body{background:#0f1720;color:#e5ecf2}
html[data-theme="dark"] .card{background:#18232f;box-shadow:0 2px 8px #0006}
html[data-theme="dark"] .card h2{color:#9fb3c4}
html[data-theme="dark"] .chip,html[data-theme="dark"] .park,html[data-theme="dark"] .tip,html[data-theme="dark"] .sc,html[data-theme="dark"] .why div{background:#223040;color:#e5ecf2}
html[data-theme="dark"] .note,html[data-theme="dark"] .aqi small,html[data-theme="dark"] .aqdays>small,html[data-theme="dark"] .park small,html[data-theme="dark"] .fdesc,html[data-theme="dark"] .tip small,html[data-theme="dark"] .sc small,html[data-theme="dark"] .legend span,html[data-theme="dark"] .why small{color:#9fb3c4}
html[data-theme="dark"] .aqibig small{color:inherit}
html[data-theme="dark"] .ftemp small{color:#7f93a5}
html[data-theme="dark"] .fday{border-bottom-color:#26333f}
html[data-theme="dark"] .legend b,html[data-theme="dark"] .mk.today{color:#e5ecf2}
html[data-theme="dark"] .tick,html[data-theme="dark"] .mk i{background:#e5ecf2}
html[data-theme="dark"] th{background:#223040}
html[data-theme="dark"] td,html[data-theme="dark"] th{border-color:#26333f}
html[data-theme="dark"] a{color:#7fb8e6}
html[data-theme="dark"] .hero{background:linear-gradient(160deg,#0b1622,#1a3a52)}
html[data-theme="dark"] details{color:#e5ecf2}
@media (prefers-color-scheme:dark){
html:not([data-theme="light"]) body{background:#0f1720;color:#e5ecf2}
html:not([data-theme="light"]) .card{background:#18232f;box-shadow:0 2px 8px #0006}
html:not([data-theme="light"]) .card h2{color:#9fb3c4}
html:not([data-theme="light"]) .chip,html:not([data-theme="light"]) .park,html:not([data-theme="light"]) .tip,html:not([data-theme="light"]) .sc,html:not([data-theme="light"]) .why div{background:#223040;color:#e5ecf2}
html:not([data-theme="light"]) .note,html:not([data-theme="light"]) .aqi small,html:not([data-theme="light"]) .aqdays>small,html:not([data-theme="light"]) .park small,html:not([data-theme="light"]) .fdesc,html:not([data-theme="light"]) .tip small,html:not([data-theme="light"]) .sc small,html:not([data-theme="light"]) .legend span,html:not([data-theme="light"]) .why small{color:#9fb3c4}
html:not([data-theme="light"]) .aqibig small{color:inherit}
html:not([data-theme="light"]) .ftemp small{color:#7f93a5}
html:not([data-theme="light"]) .fday{border-bottom-color:#26333f}
html:not([data-theme="light"]) .legend b,html:not([data-theme="light"]) .mk.today{color:#e5ecf2}
html:not([data-theme="light"]) .tick,html:not([data-theme="light"]) .mk i{background:#e5ecf2}
html:not([data-theme="light"]) th{background:#223040}
html:not([data-theme="light"]) td,html:not([data-theme="light"]) th{border-color:#26333f}
html:not([data-theme="light"]) a{color:#7fb8e6}
html:not([data-theme="light"]) .hero{background:linear-gradient(160deg,#0b1622,#1a3a52)}
html:not([data-theme="light"]) details{color:#e5ecf2}
}
.themebtn{background:none;border:1px solid #ffffff55;color:#fff;border-radius:999px;padding:2px 10px;margin-left:10px;cursor:pointer;font-size:.85rem}
.hl{font-size:.8rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;opacity:.8}
.nowtemp{margin-left:auto;text-align:center;background:#ffffff26;border-radius:16px;padding:10px 16px;
         display:flex;flex-direction:column;align-items:center;min-width:96px}
.nowtemp .big{font-size:48px;font-weight:800;line-height:1.05}
.nowtemp .lbl{font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;opacity:.85}
.day{opacity:.8}
.alertbar{background:#c0392b;border-radius:12px;padding:10px 14px;margin-top:10px;font-weight:700}
video{width:100%;border-radius:14px;margin-top:14px;background:#000;display:block}
.cast{font-size:.8rem;text-transform:uppercase;letter-spacing:.12em;opacity:.7;margin-top:14px}
.card{background:#fff;border-radius:18px;padding:14px;margin:14px 0;box-shadow:0 2px 6px #0001}
.card h2{margin:0 0 10px;font-size:1rem;text-transform:uppercase;letter-spacing:.08em;color:#5d6d7e}
.mtn{width:100%;display:block;border-radius:14px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.chip{background:#eef2f5;border-radius:999px;padding:6px 12px;font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.tile{border-radius:14px;padding:12px 8px;text-align:center;color:#fff}
.tile .big{font-size:40px;line-height:1.1} .tile b{display:block;font-size:1rem;margin-top:4px}
.tile small{display:block;opacity:.9;font-size:.8rem;margin-top:2px}
.good{background:#27ae60} .fair{background:#e67e22} .poor{background:#c0392b} .unknown{background:#95a5a6}
.aqi{display:flex;gap:14px;align-items:center}
.aqibig{border-radius:16px;padding:10px 16px;text-align:center;min-width:96px}
.aqibig small{display:block;font-weight:700;font-size:.75rem;text-transform:uppercase;opacity:.9}
.aqibig b{font-size:44px;line-height:1}
.aqiname{font-size:1.3rem;font-weight:800} .aqi small{color:#5d6d7e} .aqi .aqibig small{color:inherit}
.aqdays{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:10px}
.aqdays>small{color:#5d6d7e;margin-right:4px}
.aqd{border-radius:999px;padding:4px 10px;font-weight:600;font-size:.85rem}
.aqd b{margin-left:6px}
.sat{width:100%;display:block;border-radius:14px;background:#1b2f45;aspect-ratio:1/1;object-fit:cover}
.parks{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px}
.park{background:#eef2f5;border-radius:12px;padding:8px 10px}
.park b{display:block} .park small{display:block;color:#5d6d7e} .park span{font-weight:600}
.five{display:grid} @media (max-width:350px){.five .fday{grid-template-columns:46px 32px minmax(0,1fr) auto;gap:6px} .five .ficon{font-size:24px} .five .ftemp{font-size:1.15rem}}
.fday{display:grid;grid-template-columns:62px 44px 1fr auto;align-items:center;gap:8px;
      padding:9px 2px;border-bottom:1px solid #eef2f5}
.fday:last-child{border-bottom:0}
.fname{font-size:1rem} .ficon{font-size:30px;text-align:center}
.fdesc{font-size:.85rem;color:#5d6d7e;line-height:1.3}
.fpop,.fsnow{display:inline-block;margin-right:8px;font-weight:600;color:#2471a3}
.ftemp{font-size:1.35rem;font-weight:800;text-align:right;white-space:nowrap}
.ftemp small{font-size:1rem;font-weight:600;color:#85929e;margin-left:6px}
.tips{display:grid;gap:8px}
.tip{display:flex;gap:10px;align-items:center;background:#eef2f5;border-radius:14px;padding:10px 12px}
.tip span{font-size:28px} .tip b{display:block} .tip small{color:#5d6d7e}
.score{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.sc{border-radius:14px;padding:10px;background:#eef2f5;text-align:center}
.sc .v{font-size:28px} .sc b{display:block} .sc small{color:#5d6d7e}
.bar{position:relative;height:16px;border-radius:8px;margin:34px 6px 12px;
     background:linear-gradient(90deg,#2471a3,#85c1e9,#f9e79f,#f5b041,#c0392b)}
.mk{position:absolute;top:-30px;transform:translateX(-50%);text-align:center;font-weight:700;
    font-size:.85rem;white-space:nowrap}
.tick{position:absolute;top:-4px;width:3px;height:24px;background:#1c2833;opacity:.5;transform:translateX(-50%)}
.legend{display:flex;justify-content:space-between;gap:8px;margin:0 2px 6px}
.legend span{text-align:center;font-size:.8rem;color:#5d6d7e}
.legend span:first-child{text-align:left} .legend span:last-child{text-align:right}
.legend b{display:block;font-size:1.3rem;color:#1c2833} .legend small{display:block} .mk i{display:block;width:3px;height:22px;background:#1c2833;margin:2px auto 0}
.mk.below i{margin:0 auto 2px}
.mk.today{color:#1c2833} .mk.today i{width:6px;border-radius:3px}
details{margin:14px 0} summary{cursor:pointer;font-weight:700;color:#2e86c1;padding:8px 0}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:6px;border-bottom:1px solid #e5e8e8;text-align:left} th{background:#f4f6f8}
.note{color:#5d6d7e;font-size:.8rem}
.why{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.why div{background:#eef2f5;border-radius:14px;padding:12px;text-align:center}
.why .big{font-size:34px} .why b{display:block;margin:4px 0} .why small{color:#5d6d7e}
@media(max-width:520px){.why{grid-template-columns:1fr}.why div{display:grid;grid-template-columns:44px 1fr;
 text-align:left;align-items:center;column-gap:8px}.why .big{grid-row:span 2;font-size:30px}.why b{margin:0}}
@media(max-width:520px){.pbig{font-size:42px}.pbig small{font-size:22px}.nowx{font-size:.78rem}.prow{font-size:.85rem}
 .icon,.temp{font-size:54px}.tile .big{font-size:30px}}
.castext{background:#ffffff14;border-radius:14px;padding:12px 14px;margin-top:8px;line-height:1.55;
         max-height:320px;overflow:auto}

/* Collage layout on wide screens: one big window top-left, smaller ones around it. */
@media(min-width:1000px){
 .wrap.collage{max-width:1320px;padding:18px;display:grid;gap:16px;
   grid-template-columns:repeat(4,1fr);align-items:stretch;
   grid-template-areas:
     "hero hero hero five"
     "road road road five"
     "mtn  mtn  sat  score"
     "mtn  mtn  sat  models"
     "rec  rec  why  why"
     "air  air  air  air"
     "burn burn note note"
     "more more more more"}
 .w-hero{grid-area:hero} .w-road{grid-area:road} .w-air{grid-area:air} .w-mtn{grid-area:mtn} .w-sat{grid-area:sat}
 .w-score{grid-area:score} .w-rec{grid-area:rec} .w-why{grid-area:why} .w-note{grid-area:note}
 .w-more{grid-area:more} .w-models{grid-area:models} .w-five{grid-area:five}
 .w-burn{grid-area:burn}
 .collage .w-five .fday{padding:12px 4px}
 .collage.nosat{grid-template-areas:
     "hero hero hero five" "road road road five" "mtn mtn mtn score" "mtn mtn mtn models" "rec rec why why"
     "air air air air" "burn burn note note" "more more more more"}
 .collage.nosat .w-sat{display:none}
 .collage video{aspect-ratio:16/9;object-fit:cover}
 .collage .castext{max-height:none;font-size:1.05rem}
 .collage>section{display:flex;flex-direction:column;min-width:0}
 .collage>section>.card,.collage>section>.hero,.collage>section>.safety{margin:0;flex:1}
 .collage .hero{border-radius:22px;padding:26px 28px}
 .collage .pbig{font-size:68px} .collage .pbig small{font-size:32px}
 .collage .panel{padding:16px 18px} .collage .nowx,.collage .prow{font-size:1rem}
 .collage .why{grid-template-columns:repeat(3,1fr)}
 .collage .w-hero .hero{display:flex;flex-direction:column}
 .collage .tiles{grid-template-columns:repeat(3,1fr)}
 .collage .w-sat .card{flex:1}
 .collage .w-score .score{grid-template-columns:1fr}
 .collage .w-more details{margin:0}
}
"""


def _icon(text):
    t = text.lower()
    for words, icon in ((("thunder",), "⛈️"), (("snow", "flurr"), "❄️"), (("rain", "shower", "drizzle"), "🌧️"),
                        (("fog",), "🌫️"), (("cloudy", "overcast"), "☁️"), (("partly", "mostly sunny"), "⛅"),
                        (("sunny", "clear"), "☀️")):
        if any(w in t for w in words):
            return icon
    return "🌤️"


def _latest_video(items, day):
    """Today's video, or the most recent one from the last few days (videos run
    Monday, Wednesday and Friday). HeyGen keeps each video link for about a week."""
    for i in items:
        d = date.fromisoformat(i["date"])
        if i.get("video_url") and 0 <= (day - d).days <= 4:
            if d == day:
                label = "Today's weekend forecast" if d.weekday() == 4 else "Today's forecast"
            else:
                label = (f"{d:%A}'s weekend forecast" if d.weekday() == 4
                         else f"{d:%A}'s forecast")
            return i, label
    return None, None


def _words(text):
    """Lower-case words with punctuation stripped, so 'degrees.' matches 'degrees'."""
    return re.findall(r"[a-z0-9'’-]+", text.lower())


def _card_icon(c):
    """The card's icon. Calendar emoji have a real date drawn on them (July 17), so those are
    swapped for the weather on the card."""
    icon = c.get("icon", "")
    if not any(x in icon for x in "📅📆🗓"):
        return icon
    text = f'{c.get("label", "")} {c.get("value", "")}'.lower()
    for word, pic in (("record", "🏆"), ("snow", "❄️"), ("rain", "🌧️"), ("shower", "🌧️"), ("fog", "🌫️"),
                      ("partly", "⛅"), ("cloud", "☁️"), ("sun", "☀️"), ("clear", "☀️")):
        if word in text:
            return pic
    return "🌡️"


def _cards(item):
    words = _words(item.get("script", ""))
    cards = ""
    for c in item.get("cues") or []:
        says = _words(c["says"])
        at = next((i for i in range(len(words)) if words[i:i + len(says)] == says), None)
        if at is None or not words or "right now" in str(c.get("label", "")).lower():
            continue                      # the live temperature is already at the top of the page
        cards += (f'<div class="cue" data-at="{at / len(words):.4f}"><span>{esc(_card_icon(c))}</span>'
                  f'<div><small>{esc(c.get("label", ""))}</small><b>{esc(c["value"])}</b></div></div>')
    return cards


def _audio_box(item):
    """Audio-only forecast: a play button, the data cards as they're mentioned, and the script."""
    script = esc(item.get("script", "")).replace("\n", "<br>")
    return f"""<div class="cast">Today's forecast · listen</div>
<div class="abox">
 <button class="aplay" id="aplay" aria-label="Play today's forecast">▶</button>
 <div class="ainfo"><b>Today's forecast in about a minute</b>
  <div class="abar"><div id="aprog"></div></div><small id="atime">Tap play</small></div>
 <audio id="cast" preload="metadata" src="forecast.mp3?d={esc(item["date"])}"></audio>
</div>
<div class="cues acues">{_cards(item)}</div>
<details class="aread"><summary>Read along</summary><p>{script}</p></details>"""


def _video_box(item):
    """The video, with data cards that pop up as the presenter mentions each number.
    Each card's time comes from where its phrase sits in the script."""
    return (f'<div class="vbox"><video id="cast" controls playsinline preload="metadata" '
            f'src="{esc(item["video_url"])}"></video><div class="cues">{_cards(item)}</div></div>')


def _hero(data, day, video_file, script="", items=None):
    periods = data["forecast"]["periods"]
    p = periods[0]
    if p.get("is_daytime"):          # morning: today's high, then tonight's low
        hi_lo_label = "Today's high"
        low = next((q["temp"] for q in periods if q.get("is_daytime") is False), None)
    else:                            # built in the evening: today's high has passed
        hi_lo_label = "Tonight's low"
        low = None
    short = p.get("short") or (p.get("detail") or "").split(".")[0]
    alerts = ('<div id="alertbars">' + "".join(
        f'<a class="alertbar" href="alerts.html">⚠ {esc(a["event"])}'
        f'<span class="more">Read the full warning →</span></a>'
        for a in data["forecast"]["alerts"]) + '</div>')
    vitem, vlabel = _latest_video(items or [], day)
    vurl = vitem["video_url"] if vitem else None
    today_item = next((i for i in items or [] if i["date"] == day.isoformat()), None)
    has_audio = bool(today_item and today_item.get("audio"))
    video = (_audio_box(today_item) if has_audio else
             f'<div class="cast">{esc(vlabel)}</div>' + _video_box(vitem)
             if vurl else
             (f'<div class="cast">Today\'s forecast</div><div class="castext">'
              f'{esc(script).replace(chr(10), "<br>")}</div>' if script else ""))
    low_html = f'<div class="plow">Tonight\'s low <b>{low}°</b></div>' if low is not None else ""
    now_t = data["forecast"].get("temp_now")
    now_t = data["forecast"].get("temp_now")
    now_t = "–" if now_t is None else now_t
    return f"""<div class="hero">
 <div class="brand"><b>{esc(config.SITE_NAME.upper())}</b><span><a href="about.html">About</a><button class="themebtn" id="themebtn" aria-label="Light or dark mode">◐ Auto</button></span></div>
 <h1 class="vh">Parkdale, Oregon weather forecast</h1>
 <div class="day">{day:%A, %B %-d} · {esc(config.TOWN)}</div>
 <div class="now">
  <div class="panel">
   <div class="plbl">{hi_lo_label}</div>
   <div class="pbig">{p["temp"]}°</div>
   <div class="prow"><span class="picon">{_icon(short + ' ' + p.get('detail', ''))}</span>{esc(short)}</div>{low_html}
   <div class="nowx" id="snowsoon"></div>
  </div>
  <div class="panel" id="nowbox">
   <div class="plbl">Right now <span id="nowtime"></span></div>
   <div class="pbig" id="nowtemp">{now_t}°</div>
   <div class="nowx" id="nowx"></div>
  </div>
 </div>
 {alerts}{video}
</div>"""


def _mountain(data):
    sn = data.get("snow") or {}
    if not (sn.get("forecast") or sn.get("snotel")):
        return ""
    chips = ""
    for f in sn.get("forecast", []):
        if f["town_snow_in"]:
            chips += f'<span class="chip">❄️ {f["day"]} in town: {f["town_snow_in"]:.0f}"</span>'
    for s in sn.get("snotel", []):
        bits = []
        if s.get("snow_depth_in") is not None:
            bits.append(f'{s["snow_depth_in"]:.0f}" deep')
        if s.get("new_snow_24h_in"):
            bits.append(f'+{s["new_snow_24h_in"]:.0f}" new')
        if s.get("depth_note"):
            bits.append(s["depth_note"])
        if s.get("pct_of_normal") is not None:
            bits.append(f'{s["pct_of_normal"]}% of normal')
        if bits:
            chips += f'<span class="chip">🏔️ {esc(s["name"])}: {" · ".join(bits)}</span>'
    return (f'<div class="card"><h2>Snow on the mountain</h2>{mountain.svg(data)}'
            f'<div class="chips">{chips}</div>{_sno_parks(sn)}</div>')


def _sno_parks(sn):
    parks = getattr(config, "SNO_PARKS", [])
    today = next((f for f in sn.get("forecast", []) if f["day"] == "Today"), None)
    if not parks or not today:
        return ""
    lo, hi = today["lowest_ft"], today["highest_ft"]
    cells = ""
    for n, (name, elev, _) in enumerate(parks, 1):
        col = config.PARK_COLORS[(n - 1) % len(config.PARK_COLORS)]
        if elev >= hi:
            what = "❄️ Snow"
        elif elev < lo - 300:
            what = "🌧️ Rain"
        else:
            what = "🌨️ Mix"
        depth = (sn.get("park_depth_in") or {}).get(name)
        depth_html = f'<small>~{depth}" on the ground</small>' if depth is not None else ""
        cells += (f'<div class="park" style="border-left:6px solid {col}"><b><span class="pbadge" '
                  f'style="background:{col}">{n}</span>{esc(name)}</b><small>{elev:,} ft</small>'
                  f'{depth_html}<span>{what}</span></div>')
    est = (' Snow on the ground is estimated from the depth in town and the mountain snow '
           'sites, by elevation, so treat it as a rough guide.' if sn.get("park_depth_in") else "")
    return (f'<h2 style="margin-top:14px">Sno-Parks · if it\'s falling today</h2>'
            f'<div class="parks">{cells}</div>'
            f'<p class="note">{est} 🅿️ {esc(config.SNO_PARK_PERMIT)} '
            f'<a href="{esc(config.SNO_PARK_INFO_URL)}">Permits and park updates →</a></p>')


def _satellite():
    if not getattr(config, "SATELLITE_IMAGE", ""):
        return ""
    still = esc(config.SATELLITE_IMAGE)
    loop = esc(config.SATELLITE_LOOP_PAGE)
    return f"""<div class="card"><h2>From space · last 3 hours</h2>
<a href="{loop}"><img class="sat" id="sat" src="sat-loop.webp" loading="lazy"
 alt="Satellite loop of the last few hours over Mount Hood and the Columbia River Gorge"></a>
<div id="nasa" hidden style="margin-top:12px"><img class="sat" id="nasaimg" loading="lazy"
 style="aspect-ratio:auto" alt="Latest clear-day NASA satellite picture of Mount Hood and Parkdale">
<p class="note" id="nasanote">Sharper picture from NASA on the last clear day. You can see the
snow line on Mount Hood.</p></div>
<p class="note">Infrared satellite, updated about every hour. Orange dot is Parkdale.
Bright, colorful clouds are storms. <a href="{loop}">Wider view →</a></p>
<script>
// The NASA picture only shows when it was clear enough to see the ground.
fetch("space-snow.json?"+Date.now()).then(r=>r.json()).then(function(j){{
 if(!j.clear)return; var n=document.getElementById("nasa"),im=document.getElementById("nasaimg");
 im.onload=function(){{n.hidden=false;}}; im.src="space-snow.jpg?"+Date.now();
 var d=new Date(j.date+"T12:00");
 document.getElementById("nasanote").textContent="Sharper picture from NASA on the last clear day ("+
  d.toLocaleDateString([],{{weekday:"long",month:"short",day:"numeric"}})+"). You can see the snow line on Mount Hood.";
}}).catch(function(){{}});
</script>
<script>(function(){{var i=document.getElementById('sat');if(!i)return;var t=Date.now();
i.src='sat-loop.webp?t='+t;i.onerror=function(){{
 if(!i.dataset.f){{i.dataset.f=1;i.src='{still}?t='+t;return;}}
 i.closest('.card').style.display='none';var c=document.querySelector('.collage');
 if(c)c.classList.add('nosat');}};}})();</script>
</div>"""


AIR = {"good": ("💨", "Smoke clears", ""), "fair": ("🌥️", "Smoke lingers", ""),
       "poor": ("🌫️", "Inversion", "Smoke stays put"), "unknown": ("❔", "No data", "")}

# Burning suggestions for today, by how well the air is mixing.
# Most homes here heat with wood, so this is about burning smarter, not "don't burn".
BURN_TIPS = {
    "good": [("🔥", "Woodstoves", "Air's mixing well. Smoke should rise and clear."),
             ("🍂", "Yard and slash piles", "Good day for it, if burning is allowed. Check restrictions first.")],
    "fair": [("🔥", "Woodstoves", "Smoke may linger. Burn small, hot fires with dry wood."),
             ("🍂", "Yard and slash piles", "Better to wait for a clearer day.")],
    "poor": [("🔥", "Woodstoves", "Smoke will sit in the valley. Burn dry wood hot, and try not "
                                  "to damp it down to smolder overnight."),
             ("🍂", "Yard and slash piles", "Hold off until the inversion breaks.")],
}


def _aqi(q):
    if not q:
        return ""
    n = q["now"]
    days = "".join(f'<span class="aqd" style="background:{d["color"]};color:{d["text"]}">'
                   f'{esc(d["day"])}<b>{d["worst_aqi"]}</b></span>' for d in q["days"])
    return f"""<div class="aqi">
 <div class="aqibig" style="background:{n["color"]};color:{n["text"]}"><small>{"Measured" if q.get("measured") else "AQI now"}</small><b>{n["aqi"]}</b></div>
 <div><div class="aqiname">{esc(n["name"])}</div><small>{esc(n["advice"])}</small></div></div>
<div class="aqdays"><small>Worst hour each day</small>{days}</div>"""


def _air(data):
    air = data.get("air") or {}
    q = data.get("aqi")
    if not air.get("outlook") and not q:
        return ""
    tiles = ""
    for d in air.get("outlook", []):
        r = d["rating"] or "unknown"
        icon, word, sub = AIR[r]
        window = f'<small>Best {d["best_window"]}</small>' if d.get("best_window") else f"<small>{sub}</small>"
        tiles += (f'<div class="tile {r}"><div class="big">{icon}</div><b>{esc(d["day"])}</b>'
                  f'<small>{word}</small>{window}</div>')
    live = air.get("live")
    live_html = (f'<p class="chip" style="margin-top:10px">🌫️ {esc(live["note"])}</p>'
                 if live and live["inversion_now"] else "")
    today = air["outlook"][0].get("rating") if air.get("outlook") else None
    tips = ""
    winter = date.today().month in config.NO_PILE_BURNING_MONTHS
    for icon, who, text in BURN_TIPS.get(today, []):
        if winter and who.startswith("Yard"):
            continue          # nobody burns piles with snow on the ground
        tips += f'<div class="tip"><span>{icon}</span><div><b>{who}</b><small>{esc(text)}</small></div></div>'
    window = air["outlook"][0].get("best_window") if air.get("outlook") else None
    if window and today != "poor":
        tips += (f'<div class="tip"><span>⏰</span><div><b>Best time to light up</b>'
                 f'<small>{esc(window)}, when the air mixes most.</small></div></div>')
    smoke = (f'<h2 style="margin-top:14px">Will smoke clear?</h2><div class="tiles">{tiles}</div>'
             if tiles else "")
    src = ("" if not q else
           f'<p class="note">AQI {esc(q["source"])}.</p>' if q.get("measured") else
           f'<p class="note">AQI: {esc(q["source"])}. For measured readings, see '
           '<a href="https://www.airnow.gov">AirNow</a>.</p>')
    return f'<div class="card"><h2>Air quality</h2>{_aqi(q)}{src}{smoke}{live_html}</div>'


def _burn(data):
    air = data.get("air") or {}
    if not air.get("outlook"):
        return ""
    today = air["outlook"][0].get("rating")
    tips = ""
    winter = date.today().month in config.NO_PILE_BURNING_MONTHS
    for icon, who, text in BURN_TIPS.get(today, []):
        if winter and who.startswith("Yard"):
            continue          # nobody burns piles with snow on the ground
        tips += f'<div class="tip"><span>{icon}</span><div><b>{who}</b><small>{esc(text)}</small></div></div>'
    window = air["outlook"][0].get("best_window")
    if window and today != "poor":
        tips += (f'<div class="tip"><span>⏰</span><div><b>Best time to light up</b>'
                 f'<small>{esc(window)}, when the air mixes most.</small></div></div>')
    if not tips:
        return ""
    return (f'<div class="card"><h2>Burning today</h2><div class="tips">{tips}</div>'
            '<p class="note">Outdoor burning needs a permit year-round in Hood River County. '
            'Always check current restrictions with your fire district.</p></div>')


def _wet(text):
    """The rain or snow part of the night's words: "Mostly Cloudy then Rain Likely" -> "rain"."""
    t = (text or "").lower()
    rain, snow = any(w in t for w in ("rain", "shower", "drizzle")), any(w in t for w in ("snow", "flurr"))
    return "rain or snow" if rain and snow else "snow" if snow else "rain" if rain else ""


def _five(data):
    days = data.get("five_day") or []
    if not days:
        return ""
    own = ('<p class="note">Highs and lows for today and tomorrow are our own: a blend of forecast '
           'models, each weighted by how close it has been here. The rest comes from the National '
           'Weather Service.</p>'
           if data["forecast"].get("temps_by") else "")
    rows = ""
    for d in days:
        hi = "–" if d["high"] is None else f'{d["high"]}°'
        lo = "–" if d["low"] is None else f'{d["low"]}°'
        amount = "<1" if d["snow_in"] < 1 else f'{d["snow_in"]:.0f}'
        snow = f'<span class="fsnow">❄️ {amount}"</span>' if d["snow_in"] >= 0.5 else ""
        # "Mostly Sunny then Slight Chance Snow" at 16% deserves the sun, not a snowflake
        look = d["short"].split(" then ")[0] if (d["chance"] or 0) < 30 else d["short"]
        chance = f'<span class="fpop">💧 {d["chance"]}%</span>' if d["chance"] else ""
        night = (f'<br><span class="fpop">🌙 {d["night_chance"]}%</span>{"at night" if not _wet(d.get("night_short")) else ""}{_wet(d.get("night_short"))}'
                 if d.get("night_chance") else "")
        rows += (f'<div class="fday"><b class="fname">{esc(d["label"])}</b>'
                 f'<span class="ficon">{_icon(look)}</span>'
                 f'<span class="fdesc">{esc(d["short"])}<br>{chance}{snow}{night}</span>'
                 f'<span class="ftemp">{hi}<small>{lo}</small></span></div>')
    return f'<div class="card"><h2>Next 5 days</h2><div class="five">{rows}</div>{own}</div>'



def _score(check):
    if not check or check.get("status") != "done" or not check.get("rows"):
        return ""
    cells = ""
    for r in check["rows"]:
        unit = '"' if r.get("unit") == "in" else "°"
        v = {"Nailed it": "✅", "Close": "👍"}.get(r["verdict"], "🙈")
        cells += (f'<div class="sc"><div class="v">{v}</div><b>{esc(r["what"])}</b>'
                  f'<small>Said {r["forecast"]:.0f}{unit} · got {r["actual"]:.0f}{unit}</small></div>')
    return f'<div class="card"><h2>How\'d we do?</h2><div class="score">{cells}</div></div>'


def _records_bar(data):
    otd = data.get("on_this_day")
    if not otd or not otd.get("record_high") or not otd.get("record_low"):
        return ""
    lo, hi = otd["record_low"], otd["record_high"]
    span = (hi["value"] - lo["value"]) or 1
    pos = lambda v: max(0, min(100, (v - lo["value"]) / span * 100))
    today_hi = ((data.get("five_day") or [{}])[0]).get("high")
    marks = ""
    if today_hi is not None:
        marks += (f'<div class="mk today" style="left:{pos(today_hi):.0f}%">today {today_hi}°<i></i></div>')
    if otd.get("typical_high") is not None:
        marks += f'<div class="tick" style="left:{pos(otd["typical_high"]):.0f}%"></div>'
    legend = (f'<div class="legend"><span>🥶 Record low<b>{lo["value"]:.0f}°</b><small>{lo["years"][0]}</small></span>'
              + (f'<span>Normal high<b>{otd["typical_high"]}°</b><small>1991–2020</small></span>'
                 if otd.get("typical_high") is not None else "")
              + f'<span>🔥 Record high<b>{hi["value"]:.0f}°</b><small>{hi["years"][0]}</small></span></div>')
    watch = "".join(f'<p class="chip">🚨 {esc(w)}</p>' for w in otd.get("record_watch", []))
    return (f'<div class="card"><h2>Today vs the record books · {esc(otd["date"])}</h2>'
            f'<div class="bar">{marks}</div>{legend}{watch}'
            f'<p class="note">Temperatures on this date since {otd["records_since"]}. '
            f'<a href="records.html">Every day of the year →</a></p></div>')


def _why():
    return """<div class="card" id="why"><h2>Built for Parkdale</h2><div class="why">
 <div><span class="big">🏔️</span><b>Made for the valley</b>
  <small>Six major forecast models, checked every day against real readings on the ground
  here. We learn which ones get the valley right, and adjust our prediction models accordingly.</small></div>
 <div><span class="big">🔥</span><b>What locals need</b>
  <small>Burn days and inversions, the snow line on Mount Hood, Sno-Park conditions.</small></div>
 <div><span class="big">✅</span><b>We show our work</b>
  <small>Yesterday's forecast next to what actually happened, every day.</small></div>
</div></div>"""


def _models(m):
    if not m or len(m.get("tomorrow", [])) < 2:
        return ""
    sp = m["spread"]
    if m["agree"]:
        head = '<span class="chip">✅ Models agree on tomorrow</span>'
    else:
        bits = []
        if sp.get("snow_in") and sp["snow_in"][1] - sp["snow_in"][0] > 2:
            bits.append(f'snow {sp["snow_in"][0]:.0f}–{sp["snow_in"][1]:.0f}"')
        if sp.get("high") and sp["high"][1] - sp["high"][0] > 4:
            bits.append(f'highs {sp["high"][0]}–{sp["high"][1]}°')
        head = f'<span class="chip">🤔 Models disagree: {esc(", ".join(bits))}</span>'
    board = {b["model"]: b for b in m.get("leaderboard", [])}
    rows = ""
    for t in m["tomorrow"]:
        b = board.get(t["model"])
        miss = f'±{b["temp_miss"]}°' if b else "–"
        hi = "–" if t["high"] is None else f'{t["high"]}°'
        lo = "–" if t["low"] is None else f'{t["low"]}°'
        sn = "–" if t["snow_in"] is None else f'{t["snow_in"]:.0f}"'
        rows += (f'<tr><td>{esc(t["model"])}</td><td>{hi} / {lo}</td><td>{sn}</td>'
                 f'<td>{miss}</td></tr>')
    note = ("Each model's day-ahead forecast is checked against what was measured in town. "
            "The last column is its average miss so far; the best one for the valley rises to the top.")
    m["_table"] = (f'<div class="card"><h2>Tomorrow by model</h2>'
                   f'<table><tr><th>Model</th><th>High / low</th><th>Snow</th><th>Avg miss</th></tr>'
                   f'{rows}</table><p class="note">{note}</p></div>')
    best = m.get("leaderboard") or []
    best_html = (f'<p class="note">Closest to reality so far: <b>{esc(best[0]["model"])}</b>.</p>'
                 if best else "")
    return f"""<div class="card"><h2>Forecast confidence</h2>{head}
<p class="note">Six forecast models compared for tomorrow.</p>{best_html}
<p class="note"><a href="#more" class="openmore">See all six side by side →</a></p></div>"""


def _detail(data, items, all_time_html, snotel_table):
    script = esc(items[0]["script"]).replace("\n", "<br>") if items else ""
    periods = "".join(f'<tr><td><b>{esc(p["name"])}</b></td><td>{esc(p["detail"])}</td></tr>'
                      for p in data["forecast"]["periods"])
    past = "".join(f'<tr><td>{date.fromisoformat(i["date"]):%a %b %-d}</td>'
                   f'<td>{esc(i["headline"])}</td></tr>'
                   for i in items[1:config.SHOW_RECENT + 1])
    return f"""<details id="more"><summary>More detail</summary>
<div class="card"><h2>Today's forecast, written out</h2><p>{script}</p></div>
<div class="card"><h2>Forecast</h2><table>{periods}</table></div>
{(data.get("models") or {}).get("_table", "")}{snotel_table}{all_time_html}
{'<div class="card"><h2>Recent days</h2><table>' + past + '</table></div>' if past else ''}
<p class="note">Forecasts: National Weather Service and neighborhood stations. Snow: USDA SNOTEL and NOAA. Satellite: NOAA GOES-West.
Records: NOAA, {esc(config.RECORDS_STATION_NAME)}. The presenter is AI-generated.</p>
</details>"""


def render(data, day, items, video_file, all_time_html="", snotel_table=""):
    script = items[0]["script"] if items else ""
    # Order here is the phone order (stacked); the collage on wide screens is set in CSS.
    windows = [("hero", _hero(data, day, video_file, script, items)), ("five", _five(data)), ("road", roads.card()),
               ("mtn", _mountain(data)), ("sat", _satellite()),
               ("score", _score(data.get("yesterday_check"))), ("models", _models(data.get("models"))),
               ("rec", _records_bar(data)), ("air", _air(data)),
               ("why", _why()), ("burn", _burn(data)), ("note", terms.notice()),
               ("more", _detail(data, items, all_time_html, snotel_table))]
    body = "".join(f'<section class="w-{name}">{html}</section>' for name, html in windows if html)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Parkdale, Oregon weather (97041): today's forecast, the next 5 days, live temperature, frost and snow levels on Mount Hood, Sno-Parks and air quality for the upper Hood River Valley.">
<link rel="canonical" href="{config.SITE_URL}/">
<meta property="og:type" content="website"><meta property="og:site_name" content="{config.SITE_NAME}">
<meta property="og:title" content="Parkdale, Oregon Weather Forecast">
<meta property="og:description" content="Local forecast, snow on Mount Hood, Sno-Parks and air quality for Parkdale and the upper Hood River Valley.">
<meta property="og:url" content="{config.SITE_URL}/">
<meta property="og:image" content="{config.SITE_URL}/hood.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"{config.SITE_NAME}","alternateName":["Parkdale Oregon Weather","Mount Hood Parkdale Weather"],"url":"{config.SITE_URL}/","description":"Local weather forecast for Parkdale, Oregon, below Mount Hood.","about":{{"@type":"Place","name":"Parkdale, Oregon","address":{{"@type":"PostalAddress","addressLocality":"Mount Hood Parkdale","addressRegion":"OR","postalCode":"97041","addressCountry":"US"}}}}}}</script>
<link rel="manifest" href="manifest.webmanifest">
<script>try{{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script><meta name="theme-color" content="#2c4a6b">
<link rel="apple-touch-icon" href="icon-180.png"><meta name="apple-mobile-web-app-title" content="Parkdale">
<title>Parkdale, Oregon Weather Forecast · Mount Hood and Upper Hood River Valley</title><style>{CSS}{roads.CSS}</style></head>
<body><div class="wrap collage">{body}</div><div id="getapp" hidden><img src="icon-192.png" alt=""><div><b>Get the Parkdale Weather app</b>
<small id="getapp-how">Add it to your home screen.</small></div>
<button id="getapp-go">Add</button><button id="getapp-x" aria-label="Close">✕</button></div>
<script>
(function(){{
 if("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
 var b=document.getElementById("getapp"), go=document.getElementById("getapp-go"), ev=null;
 var installed=window.matchMedia("(display-mode: standalone)").matches||navigator.standalone;
 var seen=false; try{{seen=localStorage.getItem("getapp-x")}}catch(e){{}}
 if(installed||seen||!/Mobi|Android|iPhone|iPad/i.test(navigator.userAgent))return;
 var ios=/iPhone|iPad|iPod/i.test(navigator.userAgent);
 function show(){{b.hidden=false;}}
 if(ios){{document.getElementById("getapp-how").textContent="Tap the Share button, then \u201cAdd to Home Screen\u201d.";go.hidden=true;setTimeout(show,4000);}}
 window.addEventListener("beforeinstallprompt",function(e){{e.preventDefault();ev=e;setTimeout(show,4000);}});
 go.onclick=function(){{if(ev){{ev.prompt();ev.userChoice.then(function(){{b.hidden=true;}});}}}};
 document.getElementById("getapp-x").onclick=function(){{b.hidden=true;try{{localStorage.setItem("getapp-x","1")}}catch(e){{}}}};
}})();
</script><script>
(function(){{var v=document.getElementById("cast");if(!v)return;
 var cs=[].slice.call(document.querySelectorAll(".cue"));
 function tick(){{if(!v.duration)return;var f=v.currentTime/v.duration,shown=[];
  cs.forEach(function(c){{var a=+c.dataset.at;if(f>=a-0.01&&f<a+0.22)shown.push(c);}});
  shown=shown.slice(-2);cs.forEach(function(c){{c.classList.toggle("on",shown.indexOf(c)>=0);}});}}
 // Audio: one card at a time, and it stays up until the next one is mentioned.
 if(v.tagName==="AUDIO"){{tick=function(){{var f=v.duration?v.currentTime/v.duration:0,k=0;
  cs.forEach(function(c,i){{if(f>=+c.dataset.at-0.01)k=i;}});
  cs.forEach(function(c,i){{c.classList.toggle("on",i===k);}});}};tick();}}
 v.addEventListener("timeupdate",tick);v.addEventListener("seeked",tick);}})();
</script><script>
// Temperature: the Parkdale station, saved hourly (rank 3), then its weather service feed (rank 2), then the model (rank 1).
var tempRank=0,lastNow=null,baro=null;
function showTemp(t,when,rank){{
 if(rank<tempRank)return; tempRank=rank;
 document.getElementById("nowtemp").textContent=t+"°";
 document.getElementById("nowtime").textContent="· "+new Date(when).toLocaleTimeString([],{{hour:"numeric",minute:"2-digit"}});
}}
function showNow(d){{
 const age=(Date.now()-new Date(d.time))/60000; if(!(age<120))return;
 lastNow=d; showTemp(d.temp,d.temp_time||d.time,1);
 var x="",b=d;
 if(baro)d=Object.assign({{}},d,{{wind:baro.wind,gust:baro.gust,wind_from:baro.wind_from}});
 if(d.wind!=null){{x+='<span>💨 '+(d.wind<3?"Calm":d.wind_from+" "+d.wind+" mph")+
   (d.gust>=d.wind+8?'<i>gusts '+d.gust+'</i>':"")+'</span>';}}
 if(b.pressure_in){{var a={{rising:"↑",falling:"↓",steady:"→"}}[b.trend]||"";
   x+='<span>⏲️ '+b.pressure_in.toFixed(2)+' in <i>'+a+' '+b.trend+'</i></span>';}}
 document.getElementById("nowx").innerHTML=x;
}}
fetch("now.json?"+Date.now()).then(r=>r.json()).then(function(d){{
 if(!d.station||!(Date.now()-new Date(d.temp_time)<110*60000))throw 0;
 showTemp(d.temp,d.temp_time,3); baro=d; if(lastNow)showNow(lastNow);
}}).catch(function(){{
 fetch("https://api.weather.gov/stations/{config.TOWN_STATION}/observations?limit=8").then(r=>r.json()).then(function(j){{
  var ok=(j.features||[]).map(f=>f.properties).filter(function(p){{var t=p.temperature;
   return t&&t.value!=null&&"VSCG".indexOf(t.qualityControl)>=0&&Date.now()-new Date(p.timestamp)<75*60000;}});
  if(!ok.length)return;
  ok.sort((a,b)=>new Date(b.timestamp)-new Date(a.timestamp));
  showTemp(Math.round(ok[0].temperature.value*9/5+32),ok[0].timestamp,2);
 }}).catch(()=>{{}});
}});
function fromSaved(){{fetch("now.json?"+Date.now()).then(r=>r.json()).then(showNow).catch(()=>{{}});}}
// Fresh reading straight from Open-Meteo when the page opens; the saved copy is the backup.
(function(){{
 var ctl=new AbortController(); setTimeout(function(){{ctl.abort();}},8000);
 fetch("https://api.open-meteo.com/v1/forecast?latitude={config.LAT}&longitude={config.LON}"+
  "&current=temperature_2m,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m"+
  "&hourly=pressure_msl&past_hours=3&forecast_hours=1&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=UTC",
  {{signal:ctl.signal}}).then(r=>r.json()).then(function(j){{
  var c=j.current, hp=j.hourly.pressure_msl.filter(v=>v!=null), ch=hp.length?c.pressure_msl-hp[0]:0;
  showNow({{temp:Math.round(c.temperature_2m),wind:Math.round(c.wind_speed_10m),gust:Math.round(c.wind_gusts_10m),
   wind_from:"N NE E SE S SW W NW".split(" ")[Math.round(c.wind_direction_10m/45)%8],
   pressure_in:c.pressure_msl*0.02953,trend:ch>=1?"rising":ch<=-1?"falling":"steady",
   time:new Date().toISOString()}});
 }}).catch(fromSaved);
}})();
// Warnings change through the day: check the weather service live and update the red bars.
fetch("https://api.weather.gov/alerts/active?point={config.LAT},{config.LON}").then(r=>r.json()).then(function(j){{
 var box=document.getElementById("alertbars"); if(!box)return;
 box.innerHTML=(j.features||[]).map(function(f){{var e=f.properties.event.replace(/[<>&]/g,"");
  return '<a class="alertbar" href="alerts.html">⚠ '+e+'<span class="more">Read the full warning →</span></a>';}}).join("");
}}).catch(()=>{{}});
// "See all six" opens More detail and scrolls to it (also works for a #more link).
function openMore(){{var d=document.getElementById("more");if(d){{d.open=true;d.scrollIntoView({{behavior:"smooth"}});}}}}
document.querySelectorAll(".openmore").forEach(function(a){{a.addEventListener("click",function(e){{e.preventDefault();openMore();history.replaceState(null,"","#more");}});}});
if(location.hash==="#more")openMore();
// Snow coming? Check the 15-minute forecast for the next 3 hours.
fetch("https://api.open-meteo.com/v1/forecast?latitude={config.LAT}&longitude={config.LON}&minutely_15=snowfall&forecast_minutely_15=13&timezone=UTC")
 .then(r=>r.json()).then(function(j){{
  var m=j.minutely_15, now=Date.now(), first=null, total=0;
  for(var i=0;i<m.time.length;i++){{
   var t=new Date(m.time[i]+"Z").getTime(), sn=m.snowfall[i]||0;
   if(t+15*60000<now)continue; total+=sn; if(first===null&&sn>=0.05)first=t;}}
  if(first===null)return;
  var mins=Math.max(0,Math.round((first-now)/60000/15)*15), inch=total/2.54, txt;
  if(mins<=15)txt="Snow likely now";
  else if(mins<60)txt="Snow starting in ~"+mins+" min";
  else txt="Snow starting in ~"+(Math.round(mins/30)/2)+" hr";
  if(inch>=0.5)txt+=' <i>~'+Math.round(inch)+'" by '+new Date(now+3*3600000).toLocaleTimeString([],{{hour:"numeric"}})+'</i>';
  document.getElementById("snowsoon").innerHTML="<span>❄️ "+txt+"</span>";
 }}).catch(()=>{{}});
// Audio forecast: play button, progress bar and time.
(function(){{var a=document.getElementById("cast"),b=document.getElementById("aplay");
 if(!a||!b||a.tagName!=="AUDIO")return;
 var bar=document.getElementById("aprog"),tm=document.getElementById("atime");
 function f(t){{t=Math.round(t||0);return Math.floor(t/60)+":"+("0"+t%60).slice(-2);}}
 b.onclick=function(){{a.paused?a.play():a.pause();}};
 a.onplay=function(){{b.textContent="❚❚";}}; a.onpause=a.onended=function(){{b.textContent="▶";}};
 a.addEventListener("loadedmetadata",function(){{tm.textContent=f(a.duration);}});
 a.addEventListener("timeupdate",function(){{bar.style.width=(a.currentTime/a.duration*100)+"%";
  tm.textContent=f(a.currentTime)+" / "+f(a.duration);}});
 bar.parentNode.onclick=function(e){{var r=this.getBoundingClientRect();a.currentTime=(e.clientX-r.left)/r.width*a.duration;}};
 a.onerror=function(){{var c=document.querySelector(".abox");if(c)c.style.display="none";}};
}})();
// Light / dark / auto (follows the phone's setting).
(function(){{var b=document.getElementById("themebtn");if(!b)return;
 var order=["auto","dark","light"],names={{auto:"◐ Auto",dark:"☾ Dark",light:"☀ Light"}};
 var cur="auto";try{{cur=localStorage.getItem("theme")||"auto"}}catch(e){{}}
 b.textContent=names[cur];
 b.onclick=function(){{cur=order[(order.indexOf(cur)+1)%3];b.textContent=names[cur];
  if(cur==="auto"){{delete document.documentElement.dataset.theme;try{{localStorage.removeItem("theme")}}catch(e){{}}}}
  else{{document.documentElement.dataset.theme=cur;try{{localStorage.setItem("theme",cur)}}catch(e){{}}}}}};
}})();
// Keep it fresh if the page is left open.
setInterval(function(){{location.reload();}},30*60*1000);
</script></body></html>"""
