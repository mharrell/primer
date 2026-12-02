"""Primer: a mitmproxy addon that replaces Japanese text in the game server's responses.

    mitmdump -s proxy/primer.py --set primer_volumes=<dir>

Only responses are changed, and only text: numbers are never touched (the client sends its stats
back for the server to compare; see docs/FEASIBILITY.md). Requests pass through unchanged.

A volume is a JSON file in the volumes directory: {"kind": "<kind>", "entries": {"<id>": "<English>"}}.
Kinds so far:
  dungeon   dungeon names by dungeon id   (/dff/world/dungeons: dungeons[].name)
  phrase    exact Japanese string -> English, applied to every string value in every API response
            (whole values only: never keys, never partial matches, never numbers)
  ui        interface strings: exact Japanese text -> English, applied to the shell page's
            text-master table (the client's interface string table)
"""
from __future__ import annotations

import json
import os
import re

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
        # the API only: static files (layouts, scripts, art) carry content hashes (docs/FEASIBILITY.md)
        if not path.startswith("/dff/") or path.startswith("/dff/static/"):
            return
        ctype = flow.response.headers.get("content-type") or ""
        if self.volumes_mtime() > getattr(self, "loaded_at", 0):  # volumes edited: pick them up
            self.reload()
        if "html" in ctype:
            self.shell(flow, path)
            return
        if "json" not in ctype:
            return
        try:
            j = json.loads(flow.response.get_text())
        except (ValueError, TypeError):
            return
        n = 0
        # dungeon names by id (the dungeon list)
        if path == "/dff/world/dungeons":
            names = self.tables.get("dungeon", {})
            for d in j.get("dungeons") or []:
                en = names.get(str(d.get("id")))
                if en and isinstance(d.get("name"), str):
                    d["name"] = en
                    n += 1
        # exact phrases anywhere: any string value that is exactly a known Japanese name
        n += self.phrases(j)
        if n:
            flow.response.set_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
            self.stats[path] = self.stats.get(path, 0) + n
            ctx.log.info(f"[primer] {path}: {n} strings")

    # The shell page carries the interface string table: <script id="text-master">{id: text}</script>.
    # Each value is replaced by the "ui" volume (Japanese text -> English), else by a phrase.
    TEXT_MASTER = re.compile(r'(<script[^>]*id="text-master"[^>]*>)(.*?)(</script>)', re.S)

    def shell(self, flow, path):
        html = flow.response.get_text()
        m = self.TEXT_MASTER.search(html or "")
        if not m:
            return
        try:
            table = json.loads(m.group(2))
        except ValueError:
            return
        ui = self.tables.get("ui") or {}
        ph = self.tables.get("phrase") or {}
        n = 0
        for k, v in table.items():
            if isinstance(v, str):
                en = ui.get(v) or ph.get(v.strip())
                if en:
                    table[k] = en
                    n += 1
        if n:
            body = json.dumps(table, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
            flow.response.set_text(html[: m.start(2)] + body + html[m.end(2):])
            ctx.log.info(f"[primer] {path}: {n} interface strings")

    def phrases(self, root) -> int:
        table = self.tables.get("phrase") or {}
        if not table:
            return 0
        count = 0
        stack = [root]
        while stack:
            o = stack.pop()
            items = o.items() if isinstance(o, dict) else enumerate(o)
            for k, v in list(items):
                if isinstance(v, str):
                    en = table.get(v.strip()) if v else None
                    if en:
                        o[k] = en
                        count += 1
                elif isinstance(v, (dict, list)):
                    stack.append(v)
        return count


addons = [Primer()]
