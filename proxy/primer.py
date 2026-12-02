"""Primer: a mitmproxy addon that replaces Japanese text in the game server's responses.

    mitmdump -s proxy/primer.py --set primer_volumes=<dir>

Only responses are changed, and only text: numbers are never touched (the client sends its stats
back for the server to compare; see docs/FEASIBILITY.md). Requests pass through unchanged.

A volume is a JSON file in the volumes directory: {"kind": "<kind>", "entries": {"<id>": "<English>"}}.
Kinds so far:
  dungeon   dungeon names by dungeon id   (/dff/world/dungeons: dungeons[].name)
"""
from __future__ import annotations

import json
import os

from mitmproxy import ctx, http

HOST = "dff.sp.mbga.jp"


class Primer:
    def __init__(self):
        self.tables: dict[str, dict[str, str]] = {}
        self.stats: dict[str, int] = {}

    def load(self, loader):
        loader.add_option("primer_volumes", str, "", "directory of translation volumes")

    def configure(self, updated):
        if "primer_volumes" in updated:
            self.reload()

    def volumes_mtime(self) -> float:
        d = ctx.options.primer_volumes
        try:
            return max([os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d)] + [os.path.getmtime(d)])
        except (OSError, ValueError):
            return 0.0

    def reload(self):
        self.tables = {}
        self.loaded_at = self.volumes_mtime()
        d = ctx.options.primer_volumes
        if not d or not os.path.isdir(d):
            ctx.log.warn(f"[primer] no volumes directory: {d!r}")
            return
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            try:
                v = json.load(open(os.path.join(d, fn), encoding="utf-8"))
                self.tables.setdefault(v["kind"], {}).update({str(k): s for k, s in v["entries"].items()})
            except (OSError, ValueError, KeyError) as e:
                ctx.log.warn(f"[primer] skipped {fn}: {e}")
        ctx.log.info(f"[primer] volumes: {', '.join(f'{k} {len(t)}' for k, t in self.tables.items())}")

    def response(self, flow: http.HTTPFlow):
        if flow.request.pretty_host != HOST or not flow.response:
            return
        path = flow.request.path.split("?")[0]
        if path != "/dff/world/dungeons":
            return
        if self.volumes_mtime() > getattr(self, "loaded_at", 0):  # volumes edited: pick them up
            self.reload()
        try:
            j = json.loads(flow.response.get_text())
        except (ValueError, TypeError):
            return
        n = 0
        names = self.tables.get("dungeon", {})
        for d in j.get("dungeons") or []:
            en = names.get(str(d.get("id")))
            if en and isinstance(d.get("name"), str):
                d["name"] = en
                n += 1
        if n:
            flow.response.set_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
            self.stats[path] = self.stats.get(path, 0) + n
            ctx.log.info(f"[primer] {path}: {n} names")


addons = [Primer()]
