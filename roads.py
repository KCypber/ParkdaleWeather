"""Two state highway cameras near Parkdale: "Camera image provided by ODOT TripCheck".

ODOT's TripCheck FAQ lets businesses, organizations and private citizens use its images and data, and asks
for credit. Both cameras are in TripCheck's own camera list. The pictures load straight from their server,
whole, with their own labels showing, and one that fails to load is simply hidden."""
import config

CAMS = "https://tripcheck.com/RoadCams/cams/"
CAMERAS = [("Highway 35 at Parkdale", "ODOT maintenance yard", CAMS + "ORE35%20at%20Parkdale%20Maint%20SB_pid4121.jpg"),
           ("I-84 at Hood River", "Exit 64", CAMS + "Hood%20River%20Exit%2064a_pid1863.JPG")]
TRAVEL_URL = "https://tripcheck.com/"

CSS = """
.rc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px} .rc a{color:inherit;text-decoration:none;display:block;min-width:0}
.rc img{width:100%;height:auto;display:block;background:#d3dee7} .rc b{display:block;font-size:.88rem;margin-top:6px;line-height:1.25} .rc small{font-size:.74rem;opacity:.75}
"""
# A fresh copy each time the page is opened or looked at again, at most every 3 minutes.
JS = """<script>(function(){var last=0;function go(){var n=Date.now();if(document.hidden||n-last<180000)return;last=n;
document.querySelectorAll(".rc img").forEach(function(i){i.src=i.dataset.src+"?t="+Math.floor(n/180000);});}
document.querySelectorAll(".rc img").forEach(function(i){i.onerror=function(){i.parentNode.style.display="none";};i.onload=function(){i.parentNode.style.display="";};});
go();setInterval(go,60000);document.addEventListener("visibilitychange",go);})();</script>"""


def card():
    if not getattr(config, "ROAD_CAMERAS", False):
        return ""
    pics = "".join(f'<a href="{u}" target="_blank" rel="noopener"><img data-src="{u}" alt="Current view of {n}, {w}">'
                   f'<b>{n}</b><small>{w}</small></a>' for n, w, u in CAMERAS)
    return (f'<div class="card"><h2>Road cameras</h2><div class="rc">{pics}</div>'
            f'<p class="note">Camera image provided by ODOT TripCheck. Check the time on the picture; it can be old or missing. '
            f'Roads higher up can be much worse. <a href="{TRAVEL_URL}" target="_blank" rel="noopener">See TripCheck</a> for chain '
            f'rules and closures before you drive.</p></div>{JS}')
