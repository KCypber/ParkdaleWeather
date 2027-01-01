"""Terms of use and the short safety notice shown on every page.

This is a plain-language starting point, not legal advice. Have a lawyer look it over
before relying on it, especially if the site ever takes money or ads.
"""

from html import escape as esc

import config

NWS_LINK = (f"https://forecast.weather.gov/MapClick.php?lat={config.LAT}&lon={config.LON}")


THEME_JS = ('<script>try{var t=localStorage.getItem("theme");'
            'if(t)document.documentElement.dataset.theme=t}catch(e){}</script>')


def counter():
    """GoatCounter: counts visits without cookies or personal data. Added to every page.
    Also applies the visitor's light/dark choice."""
    code = getattr(config, "GOATCOUNTER_CODE", "")
    if not code:
        return THEME_JS
    return (f'<script data-goatcounter="https://{code}.goatcounter.com/count" '
            'async src="//gc.zgo.at/count.js"></script>' + THEME_JS)


def notice():
    """The short notice that sits at the bottom of every page, always visible."""
    return f"""<div class="safety">
<b>⚠️ Estimates only, not an official forecast.</b> Weather can change fast, especially on
{esc(config.MOUNTAIN_NAME)}. Before heading out or making safety decisions, check the
<a href="{NWS_LINK}">National Weather Service</a> and its warnings.
In an emergency, call 911. <a href="terms.html">Terms of use</a>
<p class="contact">Questions, corrections or a snow report? <a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a></p></div>""" + counter()


NOTICE_CSS = """.contact{margin:10px 0 0;font-weight:600;overflow-wrap:anywhere}
html[data-theme="dark"] body{background:#0f1720;color:#e5ecf2}
html[data-theme="dark"] main,html[data-theme="dark"] .al,html[data-theme="dark"] .none{background:#18232f;box-shadow:none}
html[data-theme="dark"] .tile{background:#223040}
html[data-theme="dark"] .tile small,html[data-theme="dark"] small,html[data-theme="dark"] .src,html[data-theme="dark"] .upd,html[data-theme="dark"] .lead{color:#9fb3c4}
html[data-theme="dark"] .short{background:#2b2418;border-color:#6b5532;color:#f0e2c8}
html[data-theme="dark"] a{color:#7fb8e6}
html[data-theme="dark"] .safety{background:#2b2418;border-color:#6b5532;color:#f0e2c8}
html[data-theme="dark"] .safety a{color:#f5b041}
html[data-theme="dark"] header{background:#0b1622}
html[data-theme="dark"] table,html[data-theme="dark"] td,html[data-theme="dark"] th{border-color:#26333f}
html[data-theme="dark"] th{background:#223040}
html[data-theme="dark"] .card{background:#18232f}
@media (prefers-color-scheme:dark){
html:not([data-theme="light"]) body{background:#0f1720;color:#e5ecf2}
html:not([data-theme="light"]) main,html:not([data-theme="light"]) .al,html:not([data-theme="light"]) .none{background:#18232f;box-shadow:none}
html:not([data-theme="light"]) .tile{background:#223040}
html:not([data-theme="light"]) .tile small,html:not([data-theme="light"]) small,html:not([data-theme="light"]) .src,html:not([data-theme="light"]) .upd,html:not([data-theme="light"]) .lead{color:#9fb3c4}
html:not([data-theme="light"]) .short{background:#2b2418;border-color:#6b5532;color:#f0e2c8}
html:not([data-theme="light"]) a{color:#7fb8e6}
html:not([data-theme="light"]) .safety{background:#2b2418;border-color:#6b5532;color:#f0e2c8}
html:not([data-theme="light"]) .safety a{color:#f5b041}
html:not([data-theme="light"]) header{background:#0b1622}
html:not([data-theme="light"]) table,html:not([data-theme="light"]) td,html:not([data-theme="light"]) th{border-color:#26333f}
html:not([data-theme="light"]) th{background:#223040}
html:not([data-theme="light"]) .card{background:#18232f}
}

.safety{background:#fef5e7;border:1px solid #f5cba7;border-radius:14px;padding:12px 14px;
        margin:14px 0;font-size:.85rem;line-height:1.45;color:#6e2c00}
.safety a{color:#a04000;font-weight:700}
"""


def page():
    name, town = esc(config.SITE_NAME), esc(config.TOWN)
    op = esc(config.OPERATOR_NAME)
    contact = esc(config.CONTACT_EMAIL)
    updated = esc(config.TERMS_UPDATED)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Terms of use · {name}</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:760px;margin:0 auto;padding:1rem 1rem 3rem;
      color:#1c2833;line-height:1.6;background:#eef2f5}}
 main{{background:#fff;border-radius:18px;padding:1.2rem 1.4rem;box-shadow:0 2px 6px #0001}}
 h1{{margin:.2rem 0}} h2{{font-size:1.05rem;margin-top:1.6rem}} a{{color:#2e86c1}}
 .short{{background:#fef5e7;border:1px solid #f5cba7;border-radius:12px;padding:.8rem 1rem}}
 small{{color:#5d6d7e}}
</style></head><body>
<p><a href="index.html">← Back to {name}</a></p>
<main>
<h1>Terms of use</h1>
<small>Last updated {updated}</small>

<div class="short"><b>The short version:</b> {name} is an independent local project that makes
<b>estimates</b> about the weather in and around {town}. It can be wrong, late, or missing.
Don't rely on it for decisions that affect your safety, your property or anyone else's.
Always check the official <a href="{NWS_LINK}">National Weather Service forecast</a> and
warnings. In an emergency, call 911.</div>

<h2>1. What this site is</h2>
<p>{name} is an independent local website run by {op}. It combines publicly
available weather data with automated software to produce local forecasts, outlooks,
graphics and audio for {town} and the surrounding area. By using the site you agree to
these terms. If you don't agree, please don't use it.</p>

<h2>2. Forecasts are estimates, not guarantees</h2>
<p>Everything on this site, including forecasts, snow levels, the air and burning outlook,
records, scorecards, graphics and audio, is an estimate. Weather is hard to predict,
especially in mountain terrain, and conditions can differ a lot over short distances and
change quickly. Data sources can be delayed, incomplete or wrong, and our software can make
mistakes. We make no promise that anything here is accurate, complete, current or available.</p>

<h2>3. Not an official source. Not for safety decisions</h2>
<p>This site is not affiliated with or endorsed by the National Weather Service, NOAA, the
USDA, or any government agency. It does not issue official forecasts, watches or warnings.
Do not use it as your only source of information for travel, climbing, hiking, skiing,
backcountry or avalanche terrain, flying (including drones), burning, farming, construction
or any other activity where weather affects safety or property.</p>
<p>Before you act, check official sources, including:</p>
<ul>
 <li>National Weather Service forecast and warnings: <a href="{NWS_LINK}">weather.gov</a></li>
 <li>Avalanche conditions: <a href="https://nwac.us">Northwest Avalanche Center</a></li>
 <li>Road conditions: <a href="https://tripcheck.com">ODOT TripCheck</a></li>
 <li>Burn restrictions: your local fire district and
     <a href="https://beforeyouburn.net">Before You Burn</a>. Hood River County requires a burn permit year-round</li>
</ul>

<h2>4. The voice is AI-generated</h2>
<p>The daily forecast is read by an AI-generated voice, not a real person or a
meteorologist. Scripts are written automatically by AI software from weather data and may
contain errors. Nothing it says is professional advice.</p>

<h2>5. Community and data sources</h2>
<p>We use data from the National Weather Service, NOAA, the USDA Natural Resources
Conservation Service (SNOTEL), the Bureau of Reclamation (AgriMet), PurpleAir, and, where permitted, privately owned weather stations. Each
source has its own terms. We don't control those sources and aren't responsible for their
accuracy or availability.</p>

<h2>6. Provided "as is"</h2>
<p>The site is provided "as is" and "as available", without warranties of any kind, express
or implied, including warranties of accuracy, reliability, fitness for a particular purpose
and non-infringement.</p>

<h2>7. Limitation of liability</h2>
<p>To the fullest extent allowed by law, {op} and anyone involved in running this site are
not liable for any loss, injury, damage or cost of any kind arising from your use of, or
reliance on, the site or its content, including decisions made based on any forecast or
outlook. You use the site at your own risk.</p>

<h2>8. Privacy</h2>
<p>The site has no accounts, and we don't collect personal data. It never asks for your camera,
microphone or location. We count visits with GoatCounter, which doesn't use cookies. Some pictures and live
readings load straight from outside services, such as NOAA, the National Weather Service, Open-Meteo
and ODOT TripCheck. Like most websites, they and our hosting provider may keep standard server logs, such as
IP addresses.</p>

<h2>9. Changes</h2>
<p>We may change the site or these terms at any time. Continuing to use the site means you
accept the current terms.</p>

<h2>10. Law and contact</h2>
<p>These terms are governed by the laws of the State of Washington. Questions or corrections:
<a href="mailto:{contact}">{contact}</a>.</p>
</main>{counter()}
</body></html>"""
