"""Before the repository becomes public: does any version in its history contain player names, or private details?

    uv run python scripts/analysis/history_names.py          # printed: counts and places, names masked; in full: data/analysis/history_names.tsv (local only)

Known names: every player in our local data (parquet, PGN, Chess.com's JSON, the flagged games of the 0x64RT set). Searched: every version of every file in every branch,
every commit message and the text of the pull requests. Only reads. Also looked for: addresses, keys, links to games and profiles, paths of this computer.
A name that is not in our data is only found by the last search: two capitalised words in a line about cheating, to be read by a person.
A name that is also an English word, or shorter than five letters, cannot be told from text: counted apart. Pictures are only listed.
"""
import collections
import gzip
import io
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import polars as pl
import zstandard

TAG = re.compile(r'^\[(?:White|Black) "([^"]+)"', re.M)
COLUMNS = ("player", "white", "black", "username", "id", "name")
PATTERNS = {
    "e-mail address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}\b",
    "key or token": r"\b(?:lip_|hf_|ghp_|gho_|github_pat_|sk-ant-|sk-|AKIA|xox[bp]-)[A-Za-z0-9_-]{12,}|BEGIN [A-Z ]*PRIVATE KEY",
    "profile link": r"(?:chess\.com/(?:member|players?)|pub/player|lichess\.org/@|lichess\.org/api/user)/[\w-]+",
    "game link": r"lichess\.org/(?!training|analysis|about|source|insights|patron|streamer|forum|learn|study)[A-Za-z0-9]{8}(?:[A-Za-z0-9]{4})?(?![\w/-])|chess\.com/(?:game/live|live/game|game)/\d+",
    "path of this computer": r"/Users/\w+",
}


SERIOUS = re.compile(r"cheat|closed|banned|\bban\b|marked|fair.?play|accus|suspen|suspicious|violat|flagged|dates", re.I)
PAIR = re.compile(r"(?=\b([A-Z][a-z'-]+[A-Za-z'-]*(?: [A-Z]\.)? [A-Z][a-z'-]+[A-Za-z'-]*))")


def git(*a, **k):
    return subprocess.run(["git", *a], capture_output=True, check=True, **k).stdout


def users(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "username" and isinstance(v, str):
                yield v
            else:
                yield from users(v)
    elif isinstance(x, list):
        for v in x:
            yield from users(v)


def names_of(p):
    try:
        if p.suffix == ".parquet":
            cols = [c for c, t in pl.read_parquet_schema(p).items() if c.lower() in COLUMNS and t == pl.String]
            return {v for c in cols for v in pl.read_parquet(p, columns=[c])[c].drop_nulls().unique()}
        if p.name.endswith(".json.gz"):
            return set(users(json.loads(gzip.open(p).read())))
        if p.suffix == ".pgn":
            return set(TAG.findall(p.read_text(errors="replace")))
        if p.name.endswith(".pgn.zst"):
            found, rest = set(), io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(p.open("rb")), errors="replace")
            while block := rest.readlines(50_000_000):
                found.update(TAG.findall("".join(block)))
            return found
    except Exception as e:  # say it, do not hide it
        print("NOT READ:", p.suffix, type(e).__name__)
    return set()


def mask(s):
    return s[:2] + "*" * (len(s) - 2)


if __name__ == "__main__":
    files = [p for p in Path("data").rglob("*") if p.is_file() and (p.suffix in (".parquet", ".pgn") or p.name.endswith((".json.gz", ".pgn.zst")))]
    known = collections.defaultdict(set)
    with ThreadPoolExecutor(6) as pool:
        for p, found in zip(files, pool.map(names_of, files), strict=True):
            for n in found:
                known[n.strip()].add("/".join(p.parts[1:3]))
    real = {}                                                                     # tournament players: "Surname, First"
    for n in known:
        if ", " in n:
            last, first = n.split(", ", 1)
            if len(last) > 2 and len(first.split()[0] if first.split() else "") > 2:
                real[(first.split()[0].lower(), last.lower())] = n
    words = {w.strip().lower() for w in Path("/usr/share/dict/words").open()}
    account = {n.lower(): n for n in known if re.fullmatch(r"[\w-]{3,}", n)}
    clear = {k for k in account if len(k) >= 5 and k not in words and k.rstrip("s") not in words}
    print(f"known: {len(account)} account names ({len(clear)} unmistakable), {len(real)} tournament players, from {len(files)} files")

    head = set(git("ls-tree", "-r", "--format=%(objectname)", "HEAD", text=True).split())
    first = {}                                                                     # file version -> commit that brought it, path
    commit = ""
    for line in git("log", "--all", "--reverse", "--format=C %h %as", "--raw", "--no-abbrev", "--no-renames", "-m", text=True).splitlines():
        if line.startswith("C "):
            commit = line[2:]
        elif line.startswith(":"):
            meta, path = line.split("\t", 1)
            first.setdefault(meta.split()[3], (commit, path))
    first.pop("0" * 40, None)
    texts = {}
    raw = git("cat-file", "--batch", input="\n".join(first).encode())
    i = 0
    while i < len(raw):
        j = raw.index(b"\n", i)
        sha, _, size = raw[i:j].decode().split()
        texts[sha] = raw[j + 1 : j + 1 + int(size)]
        i = j + 2 + int(size)
    places = [(*first[s], s in head, t) for s, t in texts.items()]
    for block in git("log", "--all", "--format=%h %as%x00%B%x01", text=True).split("\x01"):
        if "\x00" in block:
            c, body = block.strip().split("\x00", 1)
            places.append((c, "(commit message)", True, body.encode()))
    pulls = subprocess.run(["gh", "pr", "list", "--state", "all", "--json", "number,title,body,comments,reviews"], capture_output=True, text=True)
    issues = subprocess.run(["gh", "issue", "list", "--state", "all", "--json", "number,title,body,comments"], capture_output=True, text=True)
    places += [("GitHub", w, True, r.stdout.encode()) for w, r in (("(pull requests)", pulls), ("(issues)", issues))]
    print(f"searched: {len(texts)} versions of files, {len(places) - len(texts) - 2} commit messages; pull requests {'read' if pulls.returncode == 0 else 'NOT READ'}, issues {'read' if issues.returncode == 0 else 'NOT READ'}")

    hits, pictures = collections.defaultdict(list), set()
    for c, path, now, blob in places:
        if b"\x00" in blob[:8000]:
            pictures.add((path, now))
            continue
        t = blob.decode(errors="replace")
        for w in set(re.findall(r"[\w-]{3,}", t)) | set(re.findall(r"[A-Za-z0-9]{3,}", t)):
            k = w.lower()
            if k in account:
                hits["account name" if k in clear else "account name or just a word", k].append((c, path, now))
        for a, b in set(re.findall(r"(?=\b([A-Z][\w'-]+),? ([A-Z][\w'-]+))", t)):
            for pair in ((a.lower(), b.lower()), (b.lower(), a.lower())):
                if pair in real:
                    hits["tournament player", real[pair]].append((c, path, now))
        if path.endswith((".md", ".txt", ".json", ".py", ".html", ".js")) or path.startswith("("):
            for line in t.splitlines():                                            # names that are not in our data: two capitalised words in a line about cheating
                if len(line) < 20000 and SERIOUS.search(line):
                    for m in set(PAIR.findall(line)):
                        hits["two capitalised words, serious line", m].append((c, path, now))
        for kind, rx in PATTERNS.items():
            for m in set(re.findall(rx, t)):
                hits[kind, m].append((c, path, now))
    with open("data/analysis/history_names.tsv", "w") as f:
        for (kind, n), where in sorted(hits.items()):
            paths = sorted({p for _, p, _ in where})
            f.write("\t".join([kind, n, "now" if any(x[2] for x in where) else "only old", where[0][0], str(len(where)), " ".join(paths), " ".join(sorted(known.get(account.get(n, n), set())))]) + "\n")
    for kind in sorted({k for k, _ in hits}):
        group = {n: w for (k, n), w in hits.items() if k == kind}
        old = sum(not any(x[2] for x in w) for w in group.values())
        print(f"\n{kind}: {len(group)} different, {old} of them only in old versions")
        if "word" not in kind:
            for path, k in collections.Counter(p for w in group.values() for p in {x[1] for x in w}).most_common(12):
                print(f"   {k:4d}  {path}")
    print(f"\npictures and other files that are not text: {len({p for p, _ in pictures})}, {len({p for p, n in pictures if n})} of them there now")
