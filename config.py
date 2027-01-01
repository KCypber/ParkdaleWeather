"""Settings for Parkdale Weather. Edit these to taste."""

SITE_NAME = "Parkdale Weather"
SITE_URL = "https://parkdaleweather.com"
FORECAST_NAME = "Daily Forecast"      # what the spoken forecast is called
# Shown on the terms of use page.
OPERATOR_NAME = "a Columbia Gorge resident"
CONTACT_EMAIL = "hello@parkdaleweather.com"
ROAD_CAMERAS = True             # ODOT's two cameras (roads.py)
TERMS_UPDATED = "December 21, 2026"
TOWN = "Parkdale"
REGION = "Hood River County, Oregon"
LAT, LON = 45.5170, -121.5960          # Parkdale, OR
TOWN_ELEVATION_FT = 1740

# Weather.gov asks every caller to identify itself with a contact address.
USER_AGENT = "ParkdaleWeather (parkdaleweather.com)"

# Neighbors' backyard stations on Weather Underground (station IDs from
# wunderground.com, e.g. "KORMOUNT14"). Leave empty until you have permission.
WU_STATION_IDS: list[str] = []

# Inversion / air-mixing outlook.
# Ventilation index = mixing height (ft) x transport wind (mph). These cut-offs are
# starting values; tune them once you've seen how they match real days in the valley.
VENT_GOOD = 60000          # e.g. smoke can rise 3,000 ft and a 20 mph breeze carries it off
VENT_FAIR = 25000
DAYLIGHT_HOURS = (9, 15)   # hours checked for the burning window (9am to 4pm)
# Optional live inversion check: one station low in the valley, one up the slope.
VALLEY_STATION = ""        # Weather Underground ID, e.g. "KORMOUNT14"
HILLSIDE_STATION = ""

# SNOTEL snow sites on the north and east sides of Mount Hood ("ID:STATE:SNTL"):
# Greenpoint (3,320 ft), Red Hill (4,410 ft) and Mt Hood Test Site (5,380 ft).
# Fifteenmile (5,970 ft, east side) only started in 2022, so it has no "percent of normal" yet.
SNOTEL_STATIONS = ["504:OR:SNTL", "712:OR:SNTL", "651:OR:SNTL", "1314:OR:SNTL"]
# Snow depth at Timberline Lodge, from NOAA's daily collection of snow reports.
TIMBERLINE_ID = "TIM59_MADIS"

# Snow-level picture: the illustration, its traced outline, and the elevations at its top
# and bottom edges.
MOUNTAIN_PHOTO = "hood.jpg"           # served from docs/; copied from assets/ each run
MOUNTAIN_OUTLINE = "assets/hood.json"   # traced outline of the mountain in that picture
MOUNTAIN_TRUE_SCALE = True   # every 1,000 ft the same height. False stretches the lower slopes.
PHOTO_TOP_FT = 13696      # elevation at the top edge of the picture (summit lines up with 11,239 ft)
PHOTO_BOTTOM_FT = 1200    # elevation at the bottom edge

# Months when the yard and slash pile burning tip is hidden (snow on the ground).
NO_PILE_BURNING_MONTHS = (12, 1, 2)

# Forecast models compared and scored each day (models.py).
MODEL_LOG_DAYS = 400            # keep a bit over a year so seasons can be compared

# PurpleAir: measured air quality from neighborhood sensors (needs PURPLEAIR_API_KEY).
PURPLEAIR_RADIUS_KM = 15        # only sensors within this distance of town
PURPLEAIR_MAX_SENSORS = 3       # use the nearest few and take the middle reading

# Satellite picture: NOAA's GOES-West, Pacific Northwest view, GeoColor (true color by day,
# infrared clouds at night). Free, public domain, updates every few minutes.
SATELLITE_IMAGE = "https://cdn.star.nesdis.noaa.gov/GOES18/ABI/SECTOR/pnw/GEOCOLOR/1200x1200.jpg"
# Zoomed satellite loop (satellite.py). Box and town position are in pixels of
# NOAA's 1200x1200 Pacific Northwest picture.
SAT_CROP = (218, 171, 458, 411)        # x0, y0, x1, y1, centered on Parkdale
SAT_TOWN_XY = (338, 291)               # checked against the Hood River County outline
SAT_BAND = "13"                        # infrared band 13: clouds day and night ("GEOCOLOR" = true color)
SAT_FRAMES = 18                        # frames in the loop
SAT_FRAME_STEP = 2                     # take every 2nd frame (frames come every 5 min)
SAT_FRAME_MS = 180                     # how long each frame shows
SAT_OUT_PX = 720                       # size of the saved loop
# Daily NASA picture of Mount Hood (nasa.py): south, west, north, east
SPACE_BOX = (45.12, -122.10, 45.74, -121.22)
SUMMIT_LATLON = (45.3736, -121.6958)
SATELLITE_LOOP_PAGE = ("https://www.star.nesdis.noaa.gov/GOES/sector_band.php"
                       "?sat=G18&sector=pnw&band=GEOCOLOR&length=12")

# Sno-Parks on the Parkdale side: (name, elevation in ft, x position on the mountain picture).
# Elevations from the Mt. Hood National Forest's Sno-Park list.
SNO_PARKS = [
    ("Little John", 3300, 650),
    ("Pocket Creek", 3800, 612),
    ("Cooper Spur", 4000, 300),
    ("Teacup Lake", 4250, 645),
    ("Hood River Meadows", 4500, 682),
]
PARK_COLORS = ["#e67e22", "#8e44ad", "#16a085", "#c0392b", "#2471a3"]   # one per Sno-Park, in order
SNO_PARK_INFO_URL = "https://www.oregon.gov/odot/DMV/pages/vehicle/sno_park_permits.aspx"
SNO_PARK_PERMIT = "An Oregon Sno-Park permit is required November 1 to April 30."

# Historical records: NOAA's three volunteer stations in Parkdale, one after the other
# (1912-1969, 1969-1981, 1981-2013), then the AgriMet station from 2013 on.
RECORDS_STATION_ID = "USC00356464,USC00356468,USC00356466"
RECORDS_STATION_NAME = "Parkdale volunteer stations to 2013, then the AgriMet station"

# Presenter personality. This is what makes it feel like a real local show.
PRESENTER_NAME = ""          # leave empty for no name; set one later, e.g. "Chester"
PRESENTER_STYLE = (
    "Warm, calm and quick-witted, like a forecaster the whole valley has listened to for years. Knows "
    "Parkdale: Mount Hood, the upper valley, the orchards, Highway 35. "
    "Say 'Here's your Parkdale forecast for' and the day in the first two or three sentences, though "
    "it doesn't have to be the very first line. Signs off with: "
    "'That's the weather from the upper valley. Have a good one, neighbors.'"
)
SCRIPT_SECONDS = 60                     # normal cap for the spoken script
SCRIPT_SECONDS_BIG_DAY = 90             # allowed when there's something worth the extra time:
                                        # weather alerts, a possible record, 6"+ of snow in town,
                                        # or unhealthy air (AQI over 100)

# Claude writes the script.
CLAUDE_MODEL = "claude-sonnet-5-5"
SCRIPT_MODEL = "claude-opus-5-6"       # writes the spoken forecast; CLAUDE_MODEL does the fact check and cards

# HeyGen presenter. Pick a stock avatar and voice in HeyGen and paste their IDs.
HEYGEN_AVATAR_ID = "f5a6876ca495497bb565aef133c8cb4f"   # Chester, porch look (group ff954e3f...)
HEYGEN_VOICE_ID = "8807de164201496482502ea08a26fd9c"
HEYGEN_BACKGROUND = ""                  # empty keeps the avatar's own scene (Chester's porch)
# The weather picks Chester's look for each video (see video.pick_look). Only the wide
# (16:9) looks are used; the city apartment and the tall portrait shots are left out.
HEYGEN_LOOKS = {
    "porch":    ["f5a6876ca495497bb565aef133c8cb4f"],                 # porch with firewood
    "fireside": ["b8515cc1efb54267ad566f2b4b9ea575"],                 # living room, stone fireplace
    "kitchen":  ["dcfaaf1197bc40a394bfef4f1f77256a",                  # cabin kitchen, skillets
                 "a5da1bf14ca44dda978b6c22a5ddb7df"],                 # cabin kitchen, stove
    "mountain": ["21b0705bfd024eb3a4d205b55c419436"],                 # camping up in the mountains
}
HEYGEN_ENGINE = "avatar_iii"   # cheaper engine; "" = HeyGen default (Avatar IV)
# Video days (Monday = 0). Friday's covers the weekend. Other days get the spoken forecast.
VIDEO_DAYS = ()                # no HeyGen video for now (was Mon, Wed, Fri: (0, 2, 4))
AUDIO_DAILY = True
TTS_PROVIDER = "heygen"        # "heygen" = the presenter's own voice; "google" = Google Text-to-Speech
TTS_VOICE = "en-US-Chirp3-HD-Achird"  # Google Chirp 3 HD voice "Achird"; any Google voice name works here
TTS_RATE = 1.0

# Where the finished site goes (served by GitHub Pages from /docs).
SITE_DIR = "docs"
KEEP_DAYS = 60                          # how long to keep past forecasts and scores
SHOW_RECENT = 7                         # past forecasts shown on the home page

# Visitor counts: the name picked at goatcounter.com (e.g. "parkdaleweather").
# Leave empty to switch counting off.
GOATCOUNTER_CODE = "parkdaleweather"

# Parkdale's own station: AgriMet PARO (agrimet.py). The weather service carries it hourly too.
AGRIMET_STATION = "PARO"
TOWN_STATION = "PARO"

# Use our own highs and lows (blend.py). False goes back to the weather service's everywhere.
VALLEY_CORRECTION = True
STATION_LATLON = (45.5444, -121.6167)     # the AgriMet station

# Name and height shown on the picture.
MOUNTAIN_NAME, SUMMIT_FT = "Mount Hood", 11239

# Our own highs and lows (blend.py): where they're checked, and what they're called in the log.
OUR_NAME = "Parkdale Weather (ours)"
BLEND_LATLON = STATION_LATLON
BLEND_STATION = "agrimet"
