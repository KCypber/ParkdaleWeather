"""The About page: what Parkdale Weather is, why it exists, and how it works."""
from html import escape as esc

import config
import terms


def page():
    name, town = esc(config.SITE_NAME), esc(config.TOWN)
    op = esc(config.OPERATOR_NAME)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>About · {name}</title>
<link rel="canonical" href="https://parkdaleweather.com/about.html">
<meta name="description" content="About {name}: local forecasts, snow on Mount Hood and air quality for {town}, Oregon and the upper Hood River Valley.">
<style>
 body{{font-family:system-ui,sans-serif;max-width:820px;margin:0 auto;padding:1rem 1rem 3rem;
      color:#1c2833;line-height:1.6;background:#eef2f5}}
 main{{background:#fff;border-radius:18px;padding:1.4rem 1.6rem;box-shadow:0 2px 6px #0001}}
 h1{{margin:.2rem 0 .4rem;font-size:2rem}} h2{{font-size:1.2rem;margin:2rem 0 .4rem}}
 a{{color:#2e86c1}} .lead{{font-size:1.15rem;color:#34495e}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:.8rem}}
 .tile{{background:#f4f8fb;border-radius:14px;padding:14px 16px}}
 .tile .big{{font-size:30px}} .tile b{{display:block;margin:.2rem 0}}
 .tile small{{color:#5d6d7e;font-size:.9rem;line-height:1.45;display:block}}
 .steps{{counter-reset:s;list-style:none;padding:0}}
 .steps li{{counter-increment:s;position:relative;padding:.2rem 0 .6rem 2.6rem}}
 .steps li:before{{content:counter(s);position:absolute;left:0;top:.15rem;width:1.9rem;height:1.9rem;
   border-radius:50%;background:#2e86c1;color:#fff;font-weight:700;text-align:center;line-height:1.9rem}}
 .src li{{margin:.2rem 0}} small{{color:#5d6d7e}}
{terms.NOTICE_CSS}
</style></head><body>
<p><a href="index.html">← Back to today's forecast</a></p>
<main>
<h1>About {name}</h1>
<p class="lead">Local weather for {town} and the upper Hood River Valley, below Mount Hood.</p>

<h2>Why it exists</h2>
<p>{town} sits at about {config.TOWN_ELEVATION_FT:,} feet, right under an 11,000-foot volcano. Weather here
doesn't behave like the weather down in Hood River. Cold air settles into the orchards on clear
nights. It can be raining at the river and snowing at the house. Most apps give the whole valley
one forecast and miss those differences.</p>
<p>We wanted one page that answers the questions people here actually ask. Will it snow at my
place or just up the mountain? How cold will it get tonight? Is there snow at the Sno-Parks?
Will the smoke clear?</p>

<h2>What you'll find here</h2>
<div class="grid">
 <div class="tile"><div class="big">🎧</div><b>Daily forecast, out loud</b><small>A short spoken
 forecast every morning, with the text to read along.</small></div>
 <div class="tile"><div class="big">🌤️</div><b>Next 5 days</b><small>Highs, lows, sky and
 the chance of rain or snow at a glance.</small></div>
 <div class="tile"><div class="big">🏔️</div><b>Snow on Mount Hood</b><small>Where the snow line
 sits today and tomorrow, readings from the mountain snow sensors, and estimated depth at the
 Sno-Parks up Highway 35.</small></div>
 <div class="tile"><div class="big">🛰️</div><b>Satellite loop</b><small>An infrared loop that
 shows storms heading our way, day and night.</small></div>
 <div class="tile"><div class="big">🌫️</div><b>Air quality</b><small>Measured by sensors in the
 valley, plus whether smoke is likely to clear.</small></div>
 <div class="tile"><div class="big">✅</div><b>How'd we do?</b><small>Each day we check
 yesterday's forecast against the Parkdale weather station, and post the result even when we
 miss.</small></div>
</div>

<h2>How it works</h2>
<ol class="steps">
 <li>Every morning, we gather the forecast from six major forecast models.</li>
 <li>We compare them. When they agree, you can trust the forecast more. When they don't, we tell
 you so and give you the range.</li>
 <li>We add local readings: the Parkdale weather station, snow sensors on the mountain, and air
 quality sensors in the valley.</li>
 <li>Every forecast is checked against what actually happened. We learn which models get the
 valley right, and adjust our prediction models accordingly.</li>
 <li>AI writes the daily script from all of that and reads it aloud. A person built the system
 and keeps an eye on it, but the daily forecast itself is automated.</li>
</ol>

<h2>Who's behind it</h2>
<p>{name} is an independent local project run by {op}. It isn't connected to the National Weather
Service or any government agency. Questions, ideas or a correction? Write to
<a href="mailto:{esc(config.CONTACT_EMAIL)}">{esc(config.CONTACT_EMAIL)}</a>.</p>

<h2>Please use it wisely</h2>
<p>This site gives estimates, and estimates can be wrong. Don't use it as your only guide for frost
protection, travel or the backcountry. Always check the official sources linked at the bottom of
every page. See the <a href="terms.html">terms of use</a> for the details.</p>

<h2>Where the data comes from</h2>
<ul class="src">
 <li>Forecasts and alerts: <a href="https://www.weather.gov/pqr/">National Weather Service</a></li>
 <li>Forecast models: <a href="https://open-meteo.com">Open-Meteo</a> (ECMWF, GFS, HRRR, NBM, GEM, ICON, UK Met Office) and Google Weather</li>
 <li>Parkdale weather station: <a href="https://www.usbr.gov/pn/agrimet/">AgriMet</a>, Bureau of Reclamation</li>
 <li>Mountain snow sensors: <a href="https://www.nrcs.usda.gov/wps/portal/wcc/home/">USDA SNOTEL</a>, and <a href="https://www.nohrsc.noaa.gov/">NOAA</a> for Timberline Lodge</li>
 <li>Weather records: <a href="https://www.ncei.noaa.gov">NOAA NCEI</a> volunteer stations in Parkdale, 1912 to 2013, then AgriMet</li>
 <li>Air quality: <a href="https://www2.purpleair.com">PurpleAir</a> sensors (EPA-corrected) and Copernicus CAMS</li>
 <li>Satellite: <a href="https://www.star.nesdis.noaa.gov/GOES/">NOAA GOES-West</a> and <a href="https://worldview.earthdata.nasa.gov">NASA</a></li>
</ul>
</main>
{terms.notice()}
</body></html>"""
