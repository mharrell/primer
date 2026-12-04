"""Optional: build effect lines from your own copy of the FFRK Community Database (stdlib only).

    python tools/build_effects.py "path/to/FFRK Community Database.xlsx"

Primer translates ability, soul break and relic descriptions itself. The community database adds
short summaries with numbers ("BLK, Fire: One single attack (1.50)"); with this file built, Primer
shows those instead where it has one. They are the community's work, so they are not part of this
repository: each user builds them locally from the spreadsheet (download it as .xlsx from the
community's Google Sheet). Writes volumes/effects.json, which git ignores.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEETS = ["Characters", "Abilities", "Soul Breaks", "Relics", "Other", "Hero Abilities", "Burst", "Brave", "Synchro"]
JP = re.compile(r"[぀-ヿ㐀-鿿]")


def sheet_index(z, name):
    names = re.findall(r'<sheet [^>]*name="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8"))
    return names.index(name) + 1


def shared_strings(z):
    try:
        data = z.read("xl/sharedStrings.xml")
    except KeyError:
        return []
    return ["".join(t.text or "" for t in si.iter(NS + "t")) for si in ET.fromstring(data).iter(NS + "si")]


def col_index(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def rows(z, idx, ss):
    with z.open(f"xl/worksheets/sheet{idx}.xml") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != NS + "row":
                continue
            vals = {}
            for c in el.iter(NS + "c"):
                v, t = c.find(NS + "v"), c.get("t")
                if t == "inlineStr":
                    is_ = c.find(NS + "is")
                    val = "".join(x.text or "" for x in is_.iter(NS + "t")) if is_ is not None else ""
                elif v is None:
                    continue
                else:
                    val = ss[int(v.text)] if t == "s" else v.text
                vals[col_index(c.get("r"))] = val
            el.clear()
            if vals:
                yield [vals.get(i, "") for i in range(max(vals) + 1)]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    z = zipfile.ZipFile(sys.argv[1])
    ss = shared_strings(z)
    effects = {}
    for sheet in SHEETS:
        try:
            it = rows(z, sheet_index(z, sheet), ss)
        except ValueError:
            continue
        head = next(it)
        for r in it:
            d = dict(zip(head, r))
            jp, fx = str(d.get("Name (JP)") or "").strip(), str(d.get("Effects") or "").strip()
            if not (jp and fx and JP.search(jp)) or jp in effects:
                continue
            # "BLK, Fire: ..." - school and element, which the effects text leaves out
            tags = [t for t in (str(d.get("Type") or "").strip(), str(d.get("Element") or "").strip())
                    if t and t not in ("-", "None", "?")]
            # the player character is named after the account: Primer fills in {player}
            effects[jp] = re.sub(r"\bTyro\b", "{player}", (", ".join(tags) + ": " if tags else "") + fx)
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "volumes", "effects.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"kind": "effect", "entries": effects}, f, ensure_ascii=False)
    print(f"{len(effects)} effect lines -> {out} (restart the proxy, or it picks them up on the next request)")


if __name__ == "__main__":
    main()
