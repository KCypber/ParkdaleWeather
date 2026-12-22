"""alerts.html: the full text of any active weather service warnings for Parkdale.

The page shows the copy saved at build time, then asks the weather service for the latest
in the browser, so a warning issued or canceled during the day shows up right away.
"""
from html import escape as esc

import config
import terms

NWS = f"https://forecast.weather.gov/MapClick.php?lat={config.LAT}&lon={config.LON}"


def _card(a):
    paras = lambda t: "".join(f"<p>{esc(x.strip())}</p>" for x in t.replace("\n\n", "\x00")
                              .replace("\n", " ").split("\x00") if x.strip())
    instr = (f'<h3>What to do</h3>{paras(a["instruction"])}' if a.get("instruction") else "")
    return (f'<article class="al"><h2>⚠ {esc(a["event"])}</h2>'
            f'<p class="hd">{esc(a.get("headline") or "")}</p>'
            f'{paras(a.get("description") or "")}{instr}'
            f'<p class="src">Issued by {esc(a.get("sender") or "the National Weather Service")}. '
            f'Areas: {esc(a.get("areas") or "")}</p></article>')


def page(alerts):
    saved = "".join(_card(a) for a in alerts) or f'<p class="none">No active warnings for {esc(config.TOWN)} right now.</p>'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Parkdale, Oregon Weather Warnings</title>
<meta name="description" content="Current National Weather Service warnings, watches and advisories for Parkdale, Oregon, the upper Hood River Valley and Mount Hood.">
<link rel="canonical" href="https://parkdaleweather.com/alerts.html">
<link rel="manifest" href="manifest.webmanifest"><meta name="theme-color" content="#2c4a6b">
<style>
 body{{font-family:system-ui,sans-serif;max-width:760px;margin:0 auto;padding:1rem 1rem 3rem;
      color:#1c2833;line-height:1.6;background:#eef2f5}}
 a{{color:#2e86c1}} h1{{margin:.3rem 0 1rem}}
 .al{{background:#fff;border-radius:18px;padding:1.1rem 1.3rem;box-shadow:0 2px 6px #0001;
     border-top:8px solid #c0392b;margin-bottom:1rem}}
 .al h2{{margin:.1rem 0;color:#a93226}} .al h3{{font-size:1rem;margin:1rem 0 .2rem}}
 .hd{{font-weight:700}} .src{{font-size:.85rem;color:#5d6d7e}} .none{{background:#fff;border-radius:18px;padding:1rem 1.3rem}}
 .upd{{font-size:.85rem;color:#5d6d7e}}
{terms.NOTICE_CSS}
</style></head><body>
<p><a href="index.html">← Back to today's forecast</a></p>
<h1>Weather warnings</h1>
<p class="upd" id="upd">Saved with this morning's forecast.</p>
<div id="list">{saved}</div>
<p class="upd">Straight from the National Weather Service. For the official page, see
<a href="{NWS}">weather.gov</a>.</p>
{terms.notice()}
<script>
function esc(t){{return (t||"").replace(/[&<>"]/g,function(c){{return {{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c];}});}}
function paras(t){{return (t||"").split(/\\n\\s*\\n/).map(function(x){{x=x.replace(/\\n/g," ").trim();return x?"<p>"+esc(x)+"</p>":"";}}).join("");}}
fetch("https://api.weather.gov/alerts/active?point={config.LAT},{config.LON}").then(r=>r.json()).then(function(j){{
 var f=j.features||[];
 document.getElementById("list").innerHTML=f.length?f.map(function(a){{var p=a.properties;
  return '<article class="al"><h2>⚠ '+esc(p.event)+'</h2><p class="hd">'+esc(p.headline)+'</p>'+paras(p.description)+
   (p.instruction?'<h3>What to do</h3>'+paras(p.instruction):"")+
   '<p class="src">Issued by '+esc(p.senderName)+'. Areas: '+esc(p.areaDesc)+'</p></article>';}}).join("")
  :'<p class="none">No active warnings for {esc(config.TOWN)} right now.</p>';
 document.getElementById("upd").textContent="Up to date as of "+new Date().toLocaleTimeString([],{{hour:"numeric",minute:"2-digit"}})+".";
}}).catch(function(){{}});
</script>
</body></html>"""
