# Parkdale Weather

Local weather for Parkdale, Oregon and the upper Hood River Valley. Built every morning by GitHub
Actions and served from GitHub Pages.

- `config.py` holds every setting: place, stations, Sno-Parks, voice.
- `.github/workflows/daily-forecast.yml` builds the forecast at 4:40am Pacific (5:40 in summer).
- `.github/workflows/satellite.yml` refreshes the satellite loop and current conditions.

Secrets needed: `ANTHROPIC_API_KEY`, `HEYGEN_API_KEY`, `PURPLEAIR_API_KEY`, `GOOGLE_WEATHER_API_KEY`.
