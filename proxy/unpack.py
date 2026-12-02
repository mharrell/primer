"""Unpack Dean Edwards "p,a,c,k,e,r" packed JavaScript into its plain source.

The game's template bundles are packed: every word listed in the dictionary is replaced by a short
base-62 code. Text cannot be rewritten inside the packed form (a new English word such as "to" may
equal a code and be "unpacked" into something else), so Primer unpacks, rewrites, and serves the
plain source, which the client evaluates the same way.
"""
from __future__ import annotations

import re

HEAD = "eval(function(p,a,c,k,e,r)"
TAIL = re.compile(r"\}\('(?P<p>.*)',(?P<a>\d+),(?P<c>\d+),'(?P<k>.*)'\.split\('\|'\),0,\{\}\)\)\s*;?\s*$", re.S)
DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def is_packed(src: str) -> bool:
    return src.lstrip().startswith(HEAD)


def _code(c: int, a: int) -> str:
    # e(c) of the packer: base a, digits 0-9 a-z then chr(c+29) for 36..61
    out = ""
    while True:
        out = DIGITS[c % a] + out
        c //= a
        if c == 0:
            return out


def _unescape(s: str) -> str:
    # the payload is a single-quoted JS string literal
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "r": "\r", "t": "\t"}.get(m.group(1), m.group(1)), s)


def unpack(src: str) -> str | None:
    m = TAIL.search(src)
    if not m or not is_packed(src):
        return None
    p = _unescape(m.group("p"))
    a, c = int(m.group("a")), int(m.group("c"))
    k = _unescape(m.group("k")).split("|")
    table = {_code(i, a): (k[i] if i < len(k) and k[i] else _code(i, a)) for i in range(c)}
    # ASCII word characters, as JavaScript's \w (Japanese next to a code must not join the word)
    return re.sub(r"\b\w+\b", lambda w: table.get(w.group(0), w.group(0)), p, flags=re.ASCII)
