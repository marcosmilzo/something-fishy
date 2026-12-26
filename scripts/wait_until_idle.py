"""Wait until it is late and nobody has touched the Mac for a while, then stop: the signal to start a long search.

    caffeinate -i uv run python scripts/wait_until_idle.py --after 21 --idle 60

Late = from --after until 5 in the morning. Also needs: plugged in, and no engine search of ours still running.
Reads only the time since the last key press or mouse movement, not what was typed. Checks every minute.
--check prints the current state once and stops.
"""

import argparse
import re
import subprocess
import time
from datetime import datetime


def output(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=False).stdout


def state(after: int, idle: int) -> dict[str, bool]:
    quiet = int(re.search(r'"HIDIdleTime" = (\d+)', output("ioreg", "-c", "IOHIDSystem", "-r", "-d", "1"))[1]) / 60e9
    hour = datetime.now().hour
    return {"late": hour >= after or hour < 5, f"untouched for {idle} minutes": quiet >= idle, "plugged in": "AC Power" in output("pmset", "-g", "batt"),
            "no search running": "deep_values_pass.py" not in output("ps", "-axo", "command")}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--after", type=int, default=21, help="hour of the day")
    ap.add_argument("--idle", type=int, default=60, help="minutes")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        print(state(a.after, a.idle))
    else:
        while not all(state(a.after, a.idle).values()):
            time.sleep(60)
        print(f"{datetime.now():%Y-%m-%d %H:%M}: late, untouched for {a.idle} minutes, plugged in, no search running")
