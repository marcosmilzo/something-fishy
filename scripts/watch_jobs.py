"""Live view of the project's running scripts: which file, how long, what it is for, and its latest output. Changes nothing.

    uv run python scripts/watch_jobs.py        # Ctrl-C closes the view, not the jobs; in Claude Code: /jobs

Output is shown for scripts that write to a file, as Claude Code's background tasks do.
"""

import os
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def running() -> list[tuple[str, str, str, str]]:
    """(process, time running, script, arguments), one line per script: its worker processes are left out."""
    found = {}
    for line in subprocess.run(["ps", "-axo", "pid=,etime=,command="], check=False, capture_output=True, text=True).stdout.splitlines():
        m = re.match(r"\s*(\d+)\s+(\S+)\s+\S*(?:python\S*|Python) (scripts/\S+\.py)(.*)", line)
        if m and "watch_jobs" not in m[3]:
            found[m[3], m[4]] = m[1], m[2]
    return [(pid, t, s, a) for (s, a), (pid, t) in found.items()]


def output(pid: str) -> list[str]:
    """The last lines of the file this process prints to, if it is a file."""
    text = subprocess.run(["lsof", "-a", "-p", pid, "-d", "1", "-Fn"], check=False, capture_output=True, text=True).stdout
    files = [Path(x[1:]) for x in text.splitlines() if x.startswith("n/") and not x.startswith("n/dev/")]
    return files[0].read_text(errors="replace").strip().splitlines()[-10:] if files and files[0].is_file() else []


try:
    while True:
        jobs = running()
        out = [f"PROJECT SCRIPTS RUNNING   {time.strftime('%H:%M:%S')}   computer load {os.getloadavg()[0]:.1f} of {os.cpu_count()} cores", ""]
        for pid, t, script, args in jobs:
            text = (ROOT / script).read_text()
            out += [f"> {script}{args}", f"  running for {t}", f"  {text.split(chr(10))[0].strip(chr(34))}", *[f"    {x[:150]}" for x in output(pid)], ""]
        if not jobs:
            out += ["Nothing is running right now.", ""]
        print("\033[2J\033[H" + "\n".join(out), flush=True)
        time.sleep(3)
except KeyboardInterrupt:
    pass
