"""HeyGen reads the script on camera and hands back an MP4 (HeyGen API v3)."""

import os
import time

import requests

import config

API = "https://api.heygen.com"


def _headers():
    return {"x-api-key": os.environ["HEYGEN_API_KEY"],
            "Content-Type": "application/json"}


def _data(r):
    j = r.json()
    return j.get("data", j)


def pick_look(data, day):
    """Let the weather choose the set:
    storm, snow or rain, or a cold day -> by the fire or in the cabin kitchen
    smoky inversion day -> cabin kitchen (indoors)
    warm, dry and settled -> up in the mountains
    anything else -> the porch
    Within a set, alternate by date so it doesn't repeat every time."""
    looks = getattr(config, "HEYGEN_LOOKS", None)
    if not looks:
        return config.HEYGEN_AVATAR_ID
    p = data["forecast"]["periods"][0]
    text = (p.get("detail") or "").lower()
    wet = (p.get("rain_chance") or 0) >= 50 or any(w in text for w in ("snow", "rain", "storm"))
    alerts = bool(data["forecast"].get("alerts"))
    hi = p.get("temp") or 40
    air = ((data.get("air") or {}).get("outlook") or [{}])[0].get("rating")
    if alerts or wet or hi < 35:
        pool = looks["fireside"] + looks["kitchen"]
    elif air == "poor":
        pool = looks["kitchen"]
    elif hi >= 60:
        pool = looks["mountain"]
    else:
        pool = looks["porch"]
    return pool[day.toordinal() // 2 % len(pool)]


def make_video(script, out_path, timeout_min=30, engine=None, look=None):
    body = {
        "type": "avatar",
        "avatar_id": look or config.HEYGEN_AVATAR_ID,
        "script": script,
        "voice_id": config.HEYGEN_VOICE_ID,
        "resolution": "720p",
        "aspect_ratio": "16:9",
    }
    engine = engine or config.HEYGEN_ENGINE
    if engine:
        body["engine"] = {"type": engine}
    if config.HEYGEN_BACKGROUND:
        body["background"] = {"type": "color", "value": config.HEYGEN_BACKGROUND}
    r = requests.post(f"{API}/v3/videos", json=body, headers=_headers(), timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"HeyGen refused the video: {r.status_code} {r.text[:500]}")
    video_id = _data(r)["video_id"]
    print(f"HeyGen video started: {video_id}")

    deadline = time.time() + timeout_min * 60
    while time.time() < deadline:
        time.sleep(20)
        s = _data(requests.get(f"{API}/v3/videos/{video_id}", headers=_headers(), timeout=30))
        status = s.get("status")
        if status == "completed":
            if not out_path:          # the page plays HeyGen's link; no need to keep a copy
                return None, s["video_url"]
            with requests.get(s["video_url"], stream=True, timeout=120) as v:
                v.raise_for_status()
                with open(out_path, "wb") as f:
                    for chunk in v.iter_content(1 << 20):
                        f.write(chunk)
            return out_path, s["video_url"]
        if status == "failed":
            raise RuntimeError(f"HeyGen failed: {s.get('failure_code')} {s.get('failure_message')}")
        print(f"  ...{status}")
    raise TimeoutError("HeyGen took too long")
