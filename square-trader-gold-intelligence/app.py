import os
import json
import argparse
import logging
import datetime as dt
from pathlib import Path
from sources import collect_all
from analysis_engine import analyze_story, format_analysis
from whatsapp import send_whatsapp

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("square-trader")

STATE_FILE = Path(os.getenv("STATE_FILE", "data/state.json"))
MAX_STORIES = int(os.getenv("MAX_STORIES_PER_RUN", "12"))

def load_state():
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"seen": [], "last_daily_report_date": ""}

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Keep bounded state history.
    state["seen"] = state.get("seen", [])[-3000:]
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")

def run(daily=False):
    state = load_state()
    stories = collect_all()
    seen = set(state.get("seen", []))
    fresh = [s for s in stories if s["id"] not in seen]
    log.info("Collected %d stories; %d new.", len(stories), len(fresh))

    results = []
    for story in fresh[:MAX_STORIES]:
        result = analyze_story(story)
        result["_story_id"] = story["id"]
        results.append(result)
        state.setdefault("seen", []).append(story["id"])

    # Send alerts only for medium/high/critical items; fallback uses medium,
    # so it is still clearly marked low-confidence and single-source.
    if not daily:
        for result in results:
            if result.get("significance") in ("high", "critical", "medium"):
                send_whatsapp(format_analysis(result))

    if daily:
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        if not results:
            report = "SQUARE TRADER | DAILY GOLD INTELLIGENCE\n\nNo new matching headlines were collected in this run. This does not mean there were no market-moving developments.\n\nReview official economic calendars and live market data."
        else:
            chunks = [format_analysis(r) for r in results[:8]]
            report = "SQUARE TRADER | DAILY GOLD INTELLIGENCE\n\n" + "\n\n--------------------\n\n".join(chunks)
        send_whatsapp(report[:4000])
        state["last_daily_report_date"] = today

    save_state(state)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--daily", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    run(daily=args.daily)
