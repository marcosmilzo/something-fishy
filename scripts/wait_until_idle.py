"""Wait for a good moment to start a long search in the evening, then stop and say which of two cases it is.

    caffeinate -i uv run python scripts/wait_until_idle.py --after 19 --idle 60 --other 10

FREE    nobody has touched the Mac for --idle minutes and no video is playing: the search can start
IN USE  someone has been using the Mac for --other minutes in a row, but not Claude (or is watching a video): ask first
Both only from --after o'clock until 5 in the morning, plugged in, and with no engine search of ours running.
Reads only: time since the last key press or mouse movement, the name of the app in front, and whether an app keeps the screen on
(as video players do). Nothing about what is typed or shown. Checks every minute. --check prints the current state once.
"""

import argparse
import re
import subprocess
import time
from datetime import datetime


def output(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=False).stdout


def state(after: int) -> dict:
    hour, front = datetime.now().hour, re.search(r'="([^"]*)"', output("lsappinfo", "info", "-only", "name", output("lsappinfo", "front").strip()))
    return {"allowed": (hour >= after or hour < 5) and "AC Power" in output("pmset", "-g", "batt") and "deep_values_pass.py" not in output("ps", "-axo", "command"),
            "untouched": int(re.search(r'"HIDIdleTime" = (\d+)', output("ioreg", "-c", "IOHIDSystem", "-r", "-d", "1"))[1]) / 60e9,
            "video": bool(re.search(r"PreventUserIdleDisplaySleep\s+1", output("pmset", "-g", "assertions"))), "claude": bool(front) and front[1] == "Claude"}


def verdict(s: dict, idle: float, other: int, minutes_elsewhere: int) -> str | None:
    if s["allowed"] and s["untouched"] >= idle and not s["video"]:
        return "FREE"
    return "IN USE" if s["allowed"] and minutes_elsewhere >= other else None


def elsewhere(s: dict) -> bool:
    """Is someone using the Mac, but not Claude?"""
    return s["video"] or (s["untouched"] < 5 and not s["claude"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--after", type=int, default=19, help="hour of the day")
    ap.add_argument("--idle", type=float, default=60, help="minutes untouched")
    ap.add_argument("--other", type=int, default=10, help="minutes in a row in other apps")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        print(state(a.after))
        raise SystemExit
    count = 0
    while True:
        now = state(a.after)
        count = count + 1 if now["allowed"] and elsewhere(now) else 0
        if answer := verdict(now, a.idle, a.other, count):
            print(f"{answer} at {datetime.now():%Y-%m-%d %H:%M}: {now}")
            break
        time.sleep(60)
