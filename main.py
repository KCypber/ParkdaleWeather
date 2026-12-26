"""Daily run: weather -> script -> video -> web page.

  python main.py              full run (needs ANTHROPIC_API_KEY and HEYGEN_API_KEY)
  python main.py --no-video   weather + script only, free apart from the script
"""

import argparse
import sys
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import config
import records
import scorecard
import models
import webpage
import weather
import showtime
from script_writer import write_script, make_cues


def ground(data, items, today):
    """What it's like in town this morning, for the script."""
    morning_low = None
    try:
        import agrimet
        morning_low = min(r["temp"] for r in agrimet.recent(14)
                          if r["temp"] is not None and r["time"].date() == today)
        morning_low = round(morning_low)
    except Exception as e:
        print(f"This morning's low unavailable ({e}).")
    return showtime.on_the_ground(data, items, today, morning_low)


def main():
    # Print each line straight away, so error messages show up in the right place in the log.
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--force-video", action="store_true", help="make a video even on a non-video day")
    ap.add_argument("--new-audio", action="store_true",
                    help="write a fresh script and audio even if today's audio already exists")
    args = ap.parse_args()

    import net
    net.install()
    today = datetime.now(ZoneInfo("America/Los_Angeles")).date()

    data = weather.gather(today)
    print("Weather gathered.")

    recs = records.load()
    data["on_this_day"] = records.on_this_day(recs, today, data["forecast"])

    items = webpage.load_items()
    data["yesterday_check"] = scorecard.check(items, today)
    # Score the first forecast of the day, not a later rebuild that has already seen the weather.
    predicted = next((i["predicted"] for i in items
                      if i["date"] == today.isoformat() and i.get("predicted")),
                     None) or scorecard.prediction(data, today)
    try:
        data["models"] = models.run(data, today, items)
    except Exception as e:
        print(f"Model comparison skipped ({e}).")

    try:
        import lenticular
        data["lenticular"] = lenticular.outlook(today)
        print("Lenticular clouds:", data["lenticular"] or "not likely")
    except Exception as e:
        print(f"Lenticular check skipped ({e}).")

    if today.weekday() == 4:
        data["weekend_edition"] = True
    done = next((i for i in items if i["date"] == today.isoformat() and i.get("audio")), None)
    reuse = done and not args.new_audio and not args.force_video
    if reuse:
        # Today's forecast is already recorded: keep it (and its script) so a page rebuild
        # doesn't pay for new audio or leave the read-along out of step with the recording.
        script = done["script"]
        data["cues"] = done.get("cues") or []
        print("Keeping today's recorded forecast.")
    else:
        form = showtime.pick(data, today)
        print("Format:", form)
        script = write_script(data, today, form, ground(data, items, today),
                              showtime.recent_scripts(items, today))
    print("\n--- SCRIPT ---\n" + script + "\n--------------\n")

    video_file = video_url = None
    video_day = today.weekday() in config.VIDEO_DAYS or args.force_video
    if video_day and not args.no_video:
        from video import make_video, pick_look
        os.makedirs(config.SITE_DIR, exist_ok=True)
        video_file = f"forecast-{today.isoformat()}.mp4"
        try:
            look = pick_look(data, today)
            print(f"Presenter look: {look}")
            _, video_url = make_video(script, None, look=look)
            data["cues"] = make_cues(script, data)
            print(f"Video saved: {video_file}")
        except Exception as e:
            # Never let a video problem take the whole site down: publish the written one.
            print(f"Video skipped ({e}). Publishing the written forecast instead.")
            video_file = None

    audio_file = None
    if reuse:
        audio_file = done["audio"]
    elif not video_url and getattr(config, "AUDIO_DAILY", False):
        from audio import make_audio
        try:
            os.makedirs(config.SITE_DIR, exist_ok=True)
            make_audio(script, os.path.join(config.SITE_DIR, "forecast.mp3"))
            audio_file = "forecast.mp3"
            data["cues"] = make_cues(script, data)
            print("Audio forecast saved.")
        except Exception as e:
            print(f"Audio skipped ({e}). Publishing the written forecast instead.")

    webpage.add_forecast(today, script, video_file, data, recs, items, predicted,
                         video_url=video_url, audio_file=audio_file)
    print("Web page updated.")
    try:
        import ledger
        ledger.update(webpage.load_items(), models.load_log()["runs"], today)
    except Exception as e:
        print(f"CHECK: the permanent record wasn't updated ({e}).")


if __name__ == "__main__":
    main()
