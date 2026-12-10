"""Package the Japanese text Primer has noted while you played, to send back for translation.

    python tools/share_text.py          # only text not shared before
    python tools/share_text.py --all    # everything still untranslated
    python tools/share_text.py --no-open

While it runs, Primer notes every piece of text it couldn't translate yet in local/seen/text.jsonl.
Some of it (story scenes, first clears, tutorials) only ever shows once, so this is the only way to
get it translated. This script:
  1. drops what the current translations already cover (run Update.bat first for the fewest),
  2. drops anything holding your account name, and anything already shared,
  3. writes local/share/primer-text-<date>.txt and shows you what's in it,
  4. opens that folder and a new GitHub issue: drag the file into the issue and submit.

The file holds only game text and where it appeared (no account ids, names or tokens). Read it first
if you like: it is plain text, one line per string.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.parse
import webbrowser

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN = os.path.join(REPO, "local", "seen", "text.jsonl")
SHARED = os.path.join(REPO, "local", "seen", "shared.txt")
OUT_DIR = os.path.join(REPO, "local", "share")
ISSUES = "https://github.com/mharrell/primer/issues/new"


def load_primer():
    """The proxy's own translator, with the current volumes (so what's covered now is dropped)."""
    spec = importlib.util.spec_from_file_location("primer_proxy", os.path.join(REPO, "proxy", "primer.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    p = m.Primer()
    p.tables, p.patterns, p._fallback_cache = {}, [], {}
    for f in sorted(glob.glob(os.path.join(REPO, "volumes", "*.json"))):
        try:
            v = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if v.get("kind") == "pattern":
            p.patterns += [(re.compile(rx, re.S), o) for rx, o in v["entries"]]
        elif "kind" in v:
            p.tables.setdefault(v["kind"], {}).update({str(k): s for k, s in v["entries"].items()})
    return p, m


def account_names() -> list[str]:
    d = os.path.expanduser("~/.mitmproxy")
    names = set()
    for fn in ("primer_player.txt", "primer_players_seen.txt"):
        try:
            names.update(n.strip() for n in open(os.path.join(d, fn), encoding="utf-8").read().splitlines() if n.strip())
        except OSError:
            pass
    return sorted(names, key=len, reverse=True)


def digest(r) -> str:
    return hashlib.sha1((r["ep"] + "\0" + r["ja"]).encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Package untranslated text to send back.")
    ap.add_argument("--all", action="store_true", help="include text shared before")
    ap.add_argument("--no-open", action="store_true", help="don't open the folder or the browser")
    a = ap.parse_args()

    if not os.path.exists(SEEN):
        print("Nothing noted yet: play with Primer running, then run this again.")
        return 0
    rows = []
    for line in open(SEEN, encoding="utf-8"):
        try:
            r = json.loads(line)
            if isinstance(r.get("ep"), str) and isinstance(r.get("ja"), str):
                rows.append(r)
        except ValueError:
            pass

    shared = set()
    if not a.all and os.path.exists(SHARED):
        shared = set(open(SHARED, encoding="utf-8").read().split())
    names = account_names()
    try:
        p, mod = load_primer()
        placeholder = mod.PLAYER
        default = mod.PLAYER_DEFAULT
    except Exception as e:  # mitmproxy missing (not run from the Primer environment): keep everything
        print(f"(couldn't load the current translations, so nothing is dropped as covered: {e})")
        p, placeholder, default = None, "{player}", "Tyro"

    keep, covered, private = [], 0, 0
    for r in rows:
        s = r["ja"]
        for n in names:
            if n != default:
                s = s.replace(n, placeholder)
        if s != r["ja"]:
            r = dict(r, ja=s)
        if any(n != default and n in json.dumps(r, ensure_ascii=False) for n in names):
            private += 1
            continue
        if not a.all and digest(r) in shared:
            continue
        keep.append(r)
    if p and keep:
        box = {"x": [r["ja"] for r in keep]}
        p.phrases(box)
        before = len(keep)
        keep = [r for r, en in zip(keep, box["x"]) if p.still_japanese(en)]
        covered = before - len(keep)

    if not keep:
        print(f"Nothing new to share ({len(rows)} noted; {covered} now translated). Thanks!")
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"primer-text-{datetime.datetime.now():%Y%m%d-%H%M}.txt")
    with open(out, "w", encoding="utf-8") as f:
        for r in keep:
            f.write(json.dumps({k: r[k] for k in ("ep", "key", "ja", "v", "seen") if k in r}, ensure_ascii=False) + "\n")
    with open(SHARED, "a", encoding="utf-8") as f:
        f.write("".join(digest(r) + "\n" for r in keep))

    eps = sorted({r["ep"] for r in keep})
    notes = [f"{covered} more are translated already"] if covered else []
    notes += [f"{private} left out because they contain your account name"] if private else []
    print(f"{len(keep)} untranslated strings from {len(eps)} screens" + (f" ({'; '.join(notes)})" if notes else ""))
    print(f"  {out}\n")
    for r in keep[:8]:
        t = r["ja"].replace("\n", " ")
        print("  " + (t[:70] + "..." if len(t) > 70 else t))
    if len(keep) > 8:
        print(f"  ... and {len(keep) - 8} more")
    print("\nTo send it: drag that file into the GitHub issue that just opened, then press Submit.\n"
          "(No GitHub account? Send the file to the Primer maintainer any other way.)")
    if not a.no_open:
        title = f"New text: {len(keep)} strings (Primer {rows[-1].get('v', '?')})"
        body = ("Text Primer couldn't translate yet, noted while playing.\n\n"
                "<!-- Drag the primer-text-....txt file that opened in Explorer into this box. -->\n\n"
                f"Screens: {', '.join(eps[:15])}{' ...' if len(eps) > 15 else ''}\n")
        webbrowser.open(ISSUES + "?" + urllib.parse.urlencode({"title": title, "body": body, "labels": "new text"}))
        if sys.platform == "win32":
            subprocess.run(["explorer", "/select,", out])
    return 0


if __name__ == "__main__":
    sys.exit(main())
