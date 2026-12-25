"""Does Lumbra's Gigabase have the 2016 North American Youth championship (Windsor, 7-11 August 2016) under another name or spelling?

    uv run python scripts/analysis/gigabase_windsor.py        # about 50 seconds
"""

import re
import subprocess
from collections import Counter

DATE = re.compile(rb'^\[Date "2016\.08\.(0[6-9]|1[0-2]|\?\?)"\]', re.MULTILINE)
PLACE = re.compile(rb'^\[(Event|Site) "[^"]*(windsor|NAYCC|north american y|N\.? ?Am\w* youth|NA youth|naycc)[^"]*"\]', re.MULTILINE | re.IGNORECASE)
PEOPLE = re.compile(rb'^\[(White|Black) "[^"]*(nieman|song, ?m|michael song|hans m)[^"]*"\]', re.MULTILINE | re.IGNORECASE)
events, people, rest = Counter(), [], b""
with subprocess.Popen(["tar", "-xOf", "data/raw/LumbrasGigabase_OTB_2015-2019.7z"], stdout=subprocess.PIPE) as p:
    while block := p.stdout.read(1 << 24):
        *whole, rest = re.split(rb"\n(?=\[Event )", rest + block)
        for g in whole:
            if b'"2016.' not in g:
                continue
            head = g.split(b"\n\n")[0]
            tag = {k.decode(): v.decode(errors="replace") for k, v in re.findall(rb'^\[(\w+) "([^"]*)"\]', head, re.MULTILINE)}
            if PLACE.search(head):
                events[tag["Event"], tag.get("Site"), tag["Date"][:7]] += 1
            if DATE.search(head) and PEOPLE.search(head):
                people.append(f"{tag['Date']} {tag['Event']} | {tag.get('Site')} | {tag['White']} - {tag['Black']} {tag['Result']}")
print("2016 events named Windsor or North American Youth:", *events.most_common(30), sep="\n  ")
print("Games of a Niemann or M. Song between 6 and 12 August 2016:", *people, sep="\n  ")
