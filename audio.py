"""Audio-only forecast: reads the script aloud with Google Cloud Text-to-Speech.

Uses GOOGLE_WEATHER_API_KEY (the same Google Cloud project), so the Text-to-Speech API has to
be switched on in that project. The free tier covers a daily forecast many times over.
Writes docs/forecast.mp3. Not stored in git: both deploy jobs carry it forward.
"""
import base64
import os

import requests

import config

URL = "https://texttospeech.googleapis.com/v1/text:synthesize"


def make_audio(script, out_path):
    """Try the presenter's own HeyGen voice first, then Google as a backup."""
    if getattr(config, "TTS_PROVIDER", "heygen") == "heygen":
        try:
            return heygen_audio(script, out_path)
        except Exception as e:
            print(f"HeyGen voice failed ({e}); trying Google.")
    return google_audio(script, out_path)


def heygen_audio(script, out_path):
    """HeyGen text-to-speech with the same voice the video presenter used."""
    import shutil
    import subprocess
    import tempfile
    key = os.environ.get("HEYGEN_API_KEY")
    if not key:
        raise RuntimeError("no HeyGen key")
    r = requests.post("https://api.heygen.com/v3/voices/speech", timeout=180,
                      headers={"x-api-key": key},
                      json={"text": script, "voice_id": config.HEYGEN_VOICE_ID})
    if r.status_code >= 400:
        raise RuntimeError(f"HeyGen {r.status_code}: {' '.join(r.text.split())[:600]}")
    js = r.json()
    d = js.get("data", js)
    url = d.get("audio_url") or d.get("url")
    if not url:
        raise RuntimeError(f"no audio link in reply: {str(js)[:300]}")
    print(f"HeyGen voice: {d.get('duration')} s")
    raw = requests.get(url, timeout=120)
    raw.raise_for_status()
    ext = os.path.splitext(url.split("?")[0])[1] or ".wav"
    if ext.lower() == ".mp3":
        open(out_path, "wb").write(raw.content)
        return out_path
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
        f.write(raw.content)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg needed to convert the audio")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f.name, "-ac", "1",
                    "-b:a", "64k", out_path], check=True)
    return out_path


def google_audio(script, out_path):
    key = os.environ.get("GOOGLE_TTS_API_KEY") or os.environ.get("GOOGLE_WEATHER_API_KEY")
    if not key:
        raise RuntimeError("no Google API key")
    r = requests.post(URL, params={"key": key}, timeout=90, json={
        "input": {"text": script},
        "voice": {"languageCode": "en-US", "name": config.TTS_VOICE},
        "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 24000,
                        **({"speakingRate": config.TTS_RATE} if config.TTS_RATE != 1.0 else {})}})
    if r.status_code >= 400:
        raise RuntimeError(f"Text-to-Speech {r.status_code}: {" ".join(r.text.split())[:900]}")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(r.json()["audioContent"]))
    return out_path
